"""CiteCheck (#26) Nightly Open-Science Reference & Hallucination Benchmark Collector.

Runs 20 curated benchmark citations (14 genuine landmark DOIs + 3 synthetic AI-fabricated DOIs
+ 3 real DOIs with AI-tampered titles/years) against official free Crossref/OpenAlex APIs,
proving live registry availability and deterministic hallucination detection accuracy.
"""

from __future__ import annotations

import json
import re
import sys
import urllib.parse
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

HERE = Path(__file__).resolve().parent
DATA_DIR = HERE / "data"
LATEST_FILE = DATA_DIR / "citecheck_latest.json"
HISTORY_FILE = DATA_DIR / "benchmark_history.json"
SHANGHAI_TZ = timezone(timedelta(hours=8))
MAX_HISTORY_DAYS = 90

sys.path.insert(0, str(HERE))
import verifier  # noqa: E402

BENCHMARK_CASES: list[dict[str, Any]] = [
    # 14 authentic landmark open-science DOIs
    {"cite_key": "lecun2015", "expected": "verified_doi_match", "doi": "10.1038/nature14539", "title": "Deep learning", "year": 2015},
    {"cite_key": "silver2016", "expected": "verified_doi_match", "doi": "10.1038/nature16961", "title": "Mastering the game of Go with deep neural networks and tree search", "year": 2016},
    {"cite_key": "jumper2021", "expected": "verified_doi_match", "doi": "10.1038/s41586-021-03819-2", "title": "Highly accurate protein structure prediction with AlphaFold", "year": 2021},
    {"cite_key": "he2016", "expected": "verified_doi_match", "doi": "10.1109/CVPR.2016.90", "title": "Deep Residual Learning for Image Recognition", "year": 2016},
    {"cite_key": "krizhevsky2017", "expected": "verified_doi_match", "doi": "10.1145/3065386", "title": "ImageNet classification with deep convolutional neural networks", "year": 2017},
    {"cite_key": "hochreiter1997", "expected": "verified_doi_match", "doi": "10.1162/neco.1997.9.8.1735", "title": "Long Short-Term Memory", "year": 1997},
    {"cite_key": "doudna2014", "expected": "verified_doi_match", "doi": "10.1126/science.1258096", "title": "The new frontier of genome engineering with CRISPR-Cas9", "year": 2014},
    {"cite_key": "harris2020", "expected": "verified_doi_match", "doi": "10.1038/s41586-020-2649-2", "title": "Array programming with NumPy", "year": 2020},
    {"cite_key": "virtanen2020", "expected": "verified_doi_match", "doi": "10.1038/s41592-019-0686-2", "title": "SciPy 1.0: fundamental algorithms for scientific computing in Python", "year": 2020},
    {"cite_key": "watson1953", "expected": "verified_doi_match", "doi": "10.1038/171737a0", "title": "Molecular Structure of Nucleic Acids: A Structure for Deoxyribose Nucleic Acid", "year": 1953},
    {"cite_key": "shannon1948", "expected": "verified_doi_match", "doi": "10.1002/j.1538-7305.1948.tb01338.x", "title": "A Mathematical Theory of Communication", "year": 1948},
    {"cite_key": "turing1950", "expected": "verified_doi_match", "doi": "10.1093/mind/LIX.236.433", "title": "Computing Machinery and Intelligence", "year": 1950},
    {"cite_key": "breiman2001", "expected": "verified_doi_match", "doi": "10.1023/A:1010933404324", "title": "Random Forests", "year": 2001},
    {"cite_key": "cortes1995", "expected": "verified_doi_match", "doi": "10.1007/BF00994018", "title": "Support-vector networks", "year": 1995},
    # 3 synthetic AI-hallucinated fake DOIs (must be flagged as doi_not_found_hallucination_risk)
    {"cite_key": "synth_fake_1", "expected": "doi_not_found_hallucination_risk", "doi": "10.1038/s41586-025-99991-z", "title": "Quantum Attention Scaling in Biological Neural Graphs", "year": 2025},
    {"cite_key": "synth_fake_2", "expected": "doi_not_found_hallucination_risk", "doi": "10.1126/science.zzz998877", "title": "Zero-Shot Thermoelectric Superconductivity via Recursive Diffusion", "year": 2024},
    {"cite_key": "synth_fake_3", "expected": "doi_not_found_hallucination_risk", "doi": "10.1145/9999999.9999998", "title": "Autonomous Compiler Proof Synthesis for Non-Deterministic Kernels", "year": 2025},
    # 3 real DOIs with AI-tampered titles or years (must be flagged as title_year_mismatch_suspect)
    {"cite_key": "synth_tamper_1", "expected": "title_year_mismatch_suspect", "doi": "10.1038/nature14539", "title": "Federated Reinforcement Learning for Maritime Supply Chains", "year": 2023},
    {"cite_key": "synth_tamper_2", "expected": "title_year_mismatch_suspect", "doi": "10.1038/s41586-021-03819-2", "title": "Highly accurate protein structure prediction with AlphaFold", "year": 2016},
    {"cite_key": "synth_tamper_3", "expected": "title_year_mismatch_suspect", "doi": "10.1038/171737a0", "title": "Graph Neural Operators for Climate Tipping Points", "year": 2024},
]


def shanghai_date_str(now_dt: datetime | None = None) -> str:
    ref = now_dt or datetime.now(timezone.utc)
    if ref.tzinfo is None:
        ref = ref.replace(tzinfo=timezone.utc)
    return ref.astimezone(SHANGHAI_TZ).strftime("%Y-%m-%d")


def fetch_recent_open_works(
    fetcher: Any = None,
    limit: int = 5,
    today_cst: str | None = None,
) -> list[dict[str, Any]]:
    """Sample recent public OpenAlex English articles/preprints with DOIs for daily live cross-checking."""
    fn = fetcher or verifier._open_json
    cutoff = today_cst or shanghai_date_str()
    params = urllib.parse.urlencode(
        {
            "filter": f"has_doi:true,type:article|preprint,language:en,to_publication_date:{cutoff}",
            "sort": "publication_date:desc",
            "per-page": max(10, limit * 2),
        }
    )
    code, data, _ = fn(f"https://api.openalex.org/works?{params}")
    if code != 200 or not isinstance(data, dict):
        return []

    compact_day = cutoff.replace("-", "")
    samples: list[dict[str, Any]] = []
    seen_dois: set[str] = set()
    for item in data.get("results") or []:
        if not isinstance(item, dict):
            continue
        raw_doi = str(item.get("doi") or "").strip()
        doi = re.sub(r"^https?://(?:dx\.)?doi\.org/", "", raw_doi, flags=re.IGNORECASE).strip().lower()
        title = str(item.get("title") or item.get("display_name") or "").strip()
        year = item.get("publication_year")
        if not doi or not title or doi in seen_dois:
            continue
        seen_dois.add(doi)
        samples.append(
            {
                "cite_key": f"live_{compact_day}_{len(samples) + 1}",
                "doi": doi,
                "title": title,
                "year": year,
                "source_type": str(item.get("type") or "article"),
            }
        )
        if len(samples) >= limit:
            break
    return samples


def run_benchmark(fetcher: Any = None, polite_delay_sec: float = 0.12, live_limit: int = 5) -> dict[str, Any]:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    fn = fetcher or verifier._open_json
    results: list[dict[str, Any]] = []
    for case in BENCHMARK_CASES:
        res = verifier.verify_reference(case, fetcher=fn, polite_delay_sec=polite_delay_sec)
        res["expected"] = case["expected"]
        res["matched_expected"] = res["verdict"] == case["expected"]
        results.append(res)

    verified_refs = sum(1 for r in results if r["verdict"] == "verified_doi_match")
    fake_caught = sum(1 for r in results if r["expected"] == "doi_not_found_hallucination_risk" and r["verdict"] == "doi_not_found_hallucination_risk")
    tamper_caught = sum(1 for r in results if r["expected"] == "title_year_mismatch_suspect" and r["verdict"] == "title_year_mismatch_suspect")
    net_errs = sum(1 for r in results if r["verdict"] == "network_unavailable")
    exact_acc = round(sum(1 for r in results if r["matched_expected"]) / max(1, len(results)) * 100.0, 1)

    now_utc = datetime.now(timezone.utc)
    today_cst = shanghai_date_str(now_utc)
    live_cases = fetch_recent_open_works(fetcher=fn, limit=live_limit, today_cst=today_cst) if live_limit > 0 else []
    live_results: list[dict[str, Any]] = []
    for case in live_cases:
        res = verifier.verify_reference(case, fetcher=fn, polite_delay_sec=polite_delay_sec)
        res["source_type"] = case.get("source_type", "article")
        live_results.append(res)
    live_verified = sum(1 for r in live_results if r["verdict"] == "verified_doi_match")

    summary = {
        "date_cst": today_cst,
        "generated_at": now_utc.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "benchmark_refs": len(results),
        "verified_refs": verified_refs,
        "fake_dois_caught": fake_caught,
        "tampered_caught": tamper_caught,
        "network_errors": net_errs,
        "benchmark_accuracy_pct": exact_acc,
        "live_sampled_refs": len(live_results),
        "live_verified_refs": live_verified,
        "total_refs_checked": len(results) + len(live_results),
        "live_sample_source": "openalex_recent_doi_works",
    }
    payload = {
        "schema_version": "citecheck-v1",
        "generated_at": summary["generated_at"],
        "date_cst": today_cst,
        "summary": summary,
        "disclaimer": verifier.DISCLAIMER,
        "cases": results,
        "live_samples": live_results,
    }
    LATEST_FILE.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")

    history: list[dict[str, Any]] = []
    if HISTORY_FILE.exists():
        try:
            loaded = json.loads(HISTORY_FILE.read_text(encoding="utf-8", errors="replace"))
            if isinstance(loaded, list):
                history = [h for h in loaded if isinstance(h, dict) and h.get("date_cst") != today_cst]
        except Exception:
            history = []
    history.append(summary)
    history = history[-MAX_HISTORY_DAYS:]
    HISTORY_FILE.write_text(json.dumps(history, ensure_ascii=False, indent=2), encoding="utf-8")
    return summary


def main() -> int:
    summary = run_benchmark()
    print(json.dumps(summary, ensure_ascii=False))
    if summary["verified_refs"] <= 0:
        sys.stderr.write("[CiteCheck] Fail-closed: 0 landmark DOIs verified (registry outage or proxy failure).\n")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
