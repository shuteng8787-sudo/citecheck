"""Deterministic academic reference & DOI verifier against allowlisted public registries.

Strictly allowlists official free public registries ONLY (SSRF-proof):
  - api.crossref.org
  - api.openalex.org
  - eutils.ncbi.nlm.nih.gov
Zero personal email exposed in User-Agent; proxy-to-direct fallback built-in.
"""

from __future__ import annotations

import json
import os
import re
import time
import urllib.error
import urllib.parse
import urllib.request
from typing import Any

USER_AGENT = "CiteCheck-OpenRef/0.1 (+https://github.com/shuteng8787-sudo/citecheck)"
ALLOWED_HOSTS = frozenset({"api.crossref.org", "api.openalex.org", "eutils.ncbi.nlm.nih.gov"})
DISCLAIMER = (
    "Auxiliary reference verification using public Crossref/OpenAlex/PubMed metadata. "
    "Authors remain solely responsible for academic integrity and citation accuracy."
)


def _norm_tokens(text: str) -> set[str]:
    words = re.findall(r"[a-z0-9]{2,}", (text or "").lower())
    stop = {"the", "and", "for", "with", "from", "that", "this", "into", "using", "based", "via"}
    return {w for w in words if w not in stop}


def title_similarity(claimed: str, canonical: str) -> float:
    a = _norm_tokens(claimed)
    b = _norm_tokens(canonical)
    if not a or not b:
        return 0.0
    inter = len(a & b)
    union = len(a | b)
    return round(inter / union, 3)


def _open_json(url: str, timeout: int = 12) -> tuple[int | None, dict[str, Any] | None, str]:
    parsed = urllib.parse.urlparse(url)
    host = (parsed.hostname or "").lower()
    if parsed.scheme != "https" or host not in ALLOWED_HOSTS:
        raise ValueError(f"SSRF guard blocked disallowed host: {host!r}")

    proxy = os.environ.get("HTTPS_PROXY") or os.environ.get("HTTP_PROXY")
    openers: list[urllib.request.OpenerDirector] = []
    if proxy:
        openers.append(urllib.request.build_opener(urllib.request.ProxyHandler({"http": proxy, "https": proxy})))
    openers.append(urllib.request.build_opener(urllib.request.ProxyHandler({})))

    last_err = ""
    for op in openers:
        req = urllib.request.Request(
            url,
            headers={"User-Agent": USER_AGENT, "Accept": "application/json"},
            method="GET",
        )
        try:
            with op.open(req, timeout=timeout) as resp:
                code = getattr(resp, "status", 200)
                data = json.loads(resp.read(400_000).decode("utf-8", errors="replace"))
                return code, data if isinstance(data, dict) else None, ""
        except urllib.error.HTTPError as e:
            return e.code, None, f"HTTP {e.code}"
        except Exception as exc:
            last_err = str(exc)[:120]
    return None, None, last_err


def _extract_crossref_work(msg: dict[str, Any]) -> dict[str, Any]:
    titles = msg.get("title") or []
    title = str(titles[0]) if isinstance(titles, list) and titles else str(titles or "")
    year = None
    for k in ("published-print", "published-online", "issued", "created"):
        dp = (msg.get(k) or {}).get("date-parts")
        if isinstance(dp, list) and dp and isinstance(dp[0], list) and dp[0]:
            try:
                year = int(dp[0][0])
                break
            except Exception:
                pass
    authors = []
    for a in (msg.get("author") or [])[:6]:
        if isinstance(a, dict):
            fam = str(a.get("family") or "").strip()
            if fam:
                authors.append(fam)
    return {
        "registry": "crossref",
        "doi": str(msg.get("DOI") or "").lower(),
        "title": title.strip(),
        "year": year,
        "authors": authors,
        "container": str((msg.get("container-title") or [""])[0]) if isinstance(msg.get("container-title"), list) else "",
    }


def _extract_openalex_work(obj: dict[str, Any]) -> dict[str, Any]:
    doi_raw = str(obj.get("doi") or "")
    doi = re.sub(r"^https?://(?:dx\.)?doi\.org/", "", doi_raw, flags=re.IGNORECASE).lower()
    authors = []
    for auth in (obj.get("authorships") or [])[:6]:
        if isinstance(auth, dict):
            name = str((auth.get("author") or {}).get("display_name") or "").strip()
            if name:
                authors.append(name.split()[-1])
    return {
        "registry": "openalex",
        "doi": doi,
        "title": str(obj.get("title") or obj.get("display_name") or "").strip(),
        "year": obj.get("publication_year"),
        "authors": authors,
        "container": str(((obj.get("primary_location") or {}).get("source") or {}).get("display_name") or ""),
    }


def lookup_doi(doi: str, fetcher: Any = _open_json) -> tuple[dict[str, Any] | None, str]:
    clean = doi.strip()
    if not clean:
        return None, "empty_doi"
    enc = urllib.parse.quote(clean, safe="")
    code, data, err = fetcher(f"https://api.crossref.org/works/{enc}")
    if code == 200 and isinstance(data, dict) and isinstance(data.get("message"), dict):
        return _extract_crossref_work(data["message"]), ""
    if code == 404:
        # Double-check OpenAlex before declaring DOI absent
        oa_url = f"https://api.openalex.org/works/https://doi.org/{enc}"
        oc, od, oerr = fetcher(oa_url)
        if oc == 200 and isinstance(od, dict) and od.get("id"):
            return _extract_openalex_work(od), ""
        if oc == 404:
            return None, "not_found"
        return None, oerr or f"openalex_http_{oc}"
    # Network error on Crossref -> fallback to OpenAlex
    oa_url = f"https://api.openalex.org/works/https://doi.org/{enc}"
    oc, od, oerr = fetcher(oa_url)
    if oc == 200 and isinstance(od, dict) and od.get("id"):
        return _extract_openalex_work(od), ""
    if oc == 404:
        return None, "not_found"
    return None, err or oerr or "network_error"


def search_by_title(title: str, fetcher: Any = _open_json) -> tuple[dict[str, Any] | None, str]:
    q = (title or "").strip()
    if len(q) < 8:
        return None, "title_too_short"
    params = urllib.parse.urlencode({"search": q[:180], "per-page": 3})
    oc, od, oerr = fetcher(f"https://api.openalex.org/works?{params}")
    best: dict[str, Any] | None = None
    best_sim = 0.0
    if oc == 200 and isinstance(od, dict):
        for item in od.get("results") or []:
            if not isinstance(item, dict):
                continue
            cand = _extract_openalex_work(item)
            sim = title_similarity(q, cand["title"])
            if sim > best_sim:
                best_sim = sim
                best = cand
    if best and best_sim >= 0.55:
        return best, ""

    # Fallback: Crossref bibliographic query
    cparams = urllib.parse.urlencode({"query.title": q[:180], "rows": 3})
    cc, cd, cerr = fetcher(f"https://api.crossref.org/works?{cparams}")
    if cc == 200 and isinstance(cd, dict):
        for item in (cd.get("message") or {}).get("items") or []:
            if not isinstance(item, dict):
                continue
            cand = _extract_crossref_work(item)
            sim = title_similarity(q, cand["title"])
            if sim > best_sim:
                best_sim = sim
                best = cand
    if best and best_sim >= 0.55:
        return best, ""
    if oc is None and cc is None:
        return None, oerr or cerr or "network_error"
    return None, "not_found"


def verify_reference(ref: dict[str, Any], fetcher: Any = _open_json, polite_delay_sec: float = 0.0) -> dict[str, Any]:
    if polite_delay_sec > 0:
        time.sleep(polite_delay_sec)

    doi = str(ref.get("doi") or "").strip()
    claimed_title = str(ref.get("title") or "").strip()
    claimed_year = ref.get("year")

    if doi:
        work, err = lookup_doi(doi, fetcher=fetcher)
        if work:
            sim = title_similarity(claimed_title, work["title"]) if claimed_title else 1.0
            year_ok = (claimed_year is None) or (work["year"] is None) or (abs(int(claimed_year) - int(work["year"])) <= 1)
            if claimed_title and (sim < 0.45 or not year_ok):
                verdict = "title_year_mismatch_suspect"
                reason = f"DOI resolves to '{work['title'][:90]}' ({work['year']}); similarity={sim}, year_ok={year_ok}."
            else:
                verdict = "verified_doi_match"
                reason = f"Exact DOI resolved in {work['registry']} (similarity={sim})."
            return {
                "cite_key": ref.get("cite_key", ""),
                "claimed_doi": doi,
                "claimed_title": claimed_title,
                "claimed_year": claimed_year,
                "verdict": verdict,
                "title_similarity": sim,
                "year_match": year_ok,
                "canonical": work,
                "reason": reason,
            }
        if err == "not_found":
            suggested, _ = search_by_title(claimed_title, fetcher=fetcher) if claimed_title else (None, "")
            return {
                "cite_key": ref.get("cite_key", ""),
                "claimed_doi": doi,
                "claimed_title": claimed_title,
                "claimed_year": claimed_year,
                "verdict": "doi_not_found_hallucination_risk",
                "title_similarity": title_similarity(claimed_title, suggested["title"]) if suggested else 0.0,
                "year_match": False,
                "canonical": suggested,
                "reason": "DOI returned 404 on both Crossref and OpenAlex (high AI-hallucination risk).",
            }
        return {
            "cite_key": ref.get("cite_key", ""),
            "claimed_doi": doi,
            "claimed_title": claimed_title,
            "claimed_year": claimed_year,
            "verdict": "network_unavailable",
            "title_similarity": 0.0,
            "year_match": None,
            "canonical": None,
            "reason": f"Registry unreachable: {err}",
        }

    # No DOI provided -> search by title
    work, err = search_by_title(claimed_title, fetcher=fetcher)
    if work:
        sim = title_similarity(claimed_title, work["title"])
        year_ok = (claimed_year is None) or (work["year"] is None) or (abs(int(claimed_year) - int(work["year"])) <= 1)
        verdict = "title_verified_missing_doi" if year_ok else "title_year_mismatch_suspect"
        return {
            "cite_key": ref.get("cite_key", ""),
            "claimed_doi": "",
            "claimed_title": claimed_title,
            "claimed_year": claimed_year,
            "verdict": verdict,
            "title_similarity": sim,
            "year_match": year_ok,
            "canonical": work,
            "reason": f"Matched canonical work via {work['registry']} (DOI: {work['doi'] or 'n/a'}).",
        }
    return {
        "cite_key": ref.get("cite_key", ""),
        "claimed_doi": "",
        "claimed_title": claimed_title,
        "claimed_year": claimed_year,
        "verdict": "network_unavailable" if err not in ("not_found", "title_too_short") else "unverified_not_found",
        "title_similarity": 0.0,
        "year_match": False,
        "canonical": None,
        "reason": f"No matching record found ({err}).",
    }
