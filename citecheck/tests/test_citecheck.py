"""Offline unit tests for 08-CiteCheck (#26) parser, verifier, SSRF allowlist, and MCP server."""

from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))
import mcp_server  # noqa: E402
import parser as ref_parser  # noqa: E402
import verifier  # noqa: E402


class TestCiteCheck(unittest.TestCase):
    def test_bibtex_and_plain_parser(self) -> None:
        bib = """
@article{lecun2015,
  title={Deep learning},
  author={LeCun, Yann and Bengio, Yoshua and Hinton, Geoffrey},
  journal={Nature},
  year={2015},
  doi={https://doi.org/10.1038/nature14539}
}
"""
        refs = ref_parser.parse_references(bib)
        self.assertEqual(len(refs), 1)
        self.assertEqual(refs[0]["doi"], "10.1038/nature14539")
        self.assertEqual(refs[0]["title"], "Deep learning")
        self.assertEqual(refs[0]["year"], 2015)

        plain = '1. Jumper et al. (2021). "Highly accurate protein structure prediction with AlphaFold." doi:10.1038/s41586-021-03819-2'
        refs2 = ref_parser.parse_references(plain)
        self.assertEqual(len(refs2), 1)
        self.assertEqual(refs2[0]["doi"], "10.1038/s41586-021-03819-2")
        self.assertEqual(refs2[0]["year"], 2021)

    def test_verifier_detects_real_fake_and_tampered_citations(self) -> None:
        def fake_fetcher(url: str):
            if "10.1038%2Fnature14539" in url and "crossref" in url:
                return 200, {
                    "message": {
                        "DOI": "10.1038/nature14539",
                        "title": ["Deep learning"],
                        "published-print": {"date-parts": [[2015, 5, 28]]},
                        "author": [{"family": "LeCun"}],
                        "container-title": ["Nature"],
                    }
                }, ""
            return 404, None, "HTTP 404"

        ok = verifier.verify_reference(
            {"cite_key": "k1", "doi": "10.1038/nature14539", "title": "Deep learning", "year": 2015},
            fetcher=fake_fetcher,
        )
        self.assertEqual(ok["verdict"], "verified_doi_match")

        tampered = verifier.verify_reference(
            {"cite_key": "k2", "doi": "10.1038/nature14539", "title": "Quantum Supply Chains", "year": 2024},
            fetcher=fake_fetcher,
        )
        self.assertEqual(tampered["verdict"], "title_year_mismatch_suspect")

        fake = verifier.verify_reference(
            {"cite_key": "k3", "doi": "10.1038/s41586-025-99991-z", "title": "Hallucinated Study", "year": 2025},
            fetcher=fake_fetcher,
        )
        self.assertEqual(fake["verdict"], "doi_not_found_hallucination_risk")

    def test_ssrf_allowlist_and_zero_personal_email(self) -> None:
        self.assertNotIn("@", verifier.USER_AGENT)
        with self.assertRaises(ValueError):
            verifier._open_json("https://169.254.169.254/latest/meta-data/")
        with self.assertRaises(ValueError):
            verifier._open_json("http://api.crossref.org/works/10.1038/nature14539")

    def test_mcp_offline_tools(self) -> None:
        init = mcp_server.handle_rpc({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}})
        self.assertEqual(init["result"]["serverInfo"]["name"], "citecheck-openref")
        parsed = mcp_server.handle_rpc({
            "jsonrpc": "2.0",
            "id": 2,
            "method": "tools/call",
            "params": {"name": "citecheck_parse_references", "arguments": {"text": "LeCun 2015 10.1038/nature14539"}},
        })
        body = json.loads(parsed["result"]["content"][0]["text"])
        self.assertEqual(body["references"][0]["doi"], "10.1038/nature14539")

    def test_dual_track_live_sample_helper(self) -> None:
        import collector

        def fake_fetcher(url: str):
            if "api.openalex.org/works?" in url:
                return 200, {
                    "results": [
                        {
                            "doi": "https://doi.org/10.1038/nature14539",
                            "title": "Deep learning",
                            "publication_year": 2015,
                            "type": "article",
                        },
                        {
                            "doi": "",
                            "title": "Missing DOI should be skipped",
                            "publication_year": 2026,
                        },
                    ]
                }, ""
            return 404, None, "HTTP 404"

        samples = collector.fetch_recent_open_works(fetcher=fake_fetcher, limit=5, today_cst="2026-12-26")
        self.assertEqual(len(samples), 1)
        self.assertEqual(samples[0]["doi"], "10.1038/nature14539")
        self.assertEqual(samples[0]["year"], 2015)


if __name__ == "__main__":
    unittest.main()
