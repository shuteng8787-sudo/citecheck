"""CiteCheck CLI: Verify DOIs, BibTeX files, or raw reference lists deterministically."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import parser as ref_parser  # noqa: E402
import verifier  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser(description="CiteCheck deterministic DOI & hallucination verifier")
    ap.add_argument("--doi", help="Verify a single DOI string")
    ap.add_argument("--file", help="Path to a .bib or plain-text reference file")
    ap.add_argument("--text", help="Inline BibTeX or plain-text references")
    ap.add_argument("--json", action="store_true", help="Output structured JSON")
    args = ap.parse_args()

    refs = []
    if args.doi:
        refs = [{"cite_key": "cli-doi", "doi": ref_parser.normalize_doi(args.doi), "title": "", "year": None}]
    elif args.file:
        refs = ref_parser.parse_references(Path(args.file).read_text(encoding="utf-8", errors="replace"))
    elif args.text:
        refs = ref_parser.parse_references(args.text)
    else:
        ap.print_help()
        return 2

    results = [verifier.verify_reference(r, polite_delay_sec=0.15) for r in refs]
    payload = {
        "count": len(results),
        "verified": sum(1 for r in results if r["verdict"] in ("verified_doi_match", "title_verified_missing_doi")),
        "suspect_or_hallucinated": sum(1 for r in results if r["verdict"] in ("doi_not_found_hallucination_risk", "title_year_mismatch_suspect", "unverified_not_found")),
        "results": results,
        "disclaimer": verifier.DISCLAIMER,
    }
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
