"""Deterministic BibTeX and plain-text academic citation parser (zero external deps)."""

from __future__ import annotations

import re
from typing import Any

DOI_RE = re.compile(r"\b(10\.\d{4,9}/[^\s,;\"'<>}\]]+)", re.IGNORECASE)
YEAR_RE = re.compile(r"\b(19\d{2}|20[0-3]\d)\b")
BIB_ENTRY_RE = re.compile(r"@([a-zA-Z]+)\s*\{\s*([^,\s]+)\s*,(.*?)\n\s*\}", re.DOTALL)
BIB_FIELD_RE = re.compile(r"([a-zA-Z_][a-zA-Z0-9_-]*)\s*=\s*(?:\{((?:[^{}]|\{[^{}]*\})*)\}|\"([^\"]*)\"|(\d{4}))", re.DOTALL)


def normalize_doi(raw: str) -> str:
    s = (raw or "").strip()
    s = re.sub(r"^https?://(?:dx\.)?doi\.org/", "", s, flags=re.IGNORECASE)
    s = s.rstrip(".,;)]}")
    m = DOI_RE.search(s)
    return m.group(1).rstrip(".,;)]}") if m else ""


def _clean_tex(val: str) -> str:
    s = re.sub(r"[{}]", "", val or "")
    s = re.sub(r"\s+", " ", s).strip()
    return s


def parse_bibtex(text: str) -> list[dict[str, Any]]:
    entries: list[dict[str, Any]] = []
    for m in BIB_ENTRY_RE.finditer(text or ""):
        entry_type = m.group(1).lower()
        cite_key = m.group(2).strip()
        body = m.group(3)
        fields: dict[str, str] = {}
        for fm in BIB_FIELD_RE.finditer(body):
            k = fm.group(1).lower()
            v = fm.group(2) if fm.group(2) is not None else (fm.group(3) if fm.group(3) is not None else (fm.group(4) or ""))
            fields[k] = _clean_tex(v)
        yr_m = YEAR_RE.search(fields.get("year", ""))
        entries.append({
            "cite_key": cite_key,
            "entry_type": entry_type,
            "doi": normalize_doi(fields.get("doi", "") or fields.get("url", "")),
            "title": fields.get("title", ""),
            "author": fields.get("author", ""),
            "year": int(yr_m.group(1)) if yr_m else None,
            "raw": m.group(0)[:300],
        })
    return entries


def parse_plain_references(text: str) -> list[dict[str, Any]]:
    refs: list[dict[str, Any]] = []
    for idx, raw_line in enumerate((text or "").splitlines(), start=1):
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        doi = normalize_doi(line)
        yr_m = YEAR_RE.search(line)
        # Heuristic title extraction: quoted segment or longest sentence segment after year
        quoted = re.search(r'["“]([^"”]{10,240})["”]', line)
        title = quoted.group(1).strip() if quoted else ""
        if not title:
            stripped = DOI_RE.sub("", line)
            stripped = re.sub(r"https?://\S+", "", stripped)
            stripped = re.sub(r"^\s*(?:\[\d+\]|\d+\.)\s*", "", stripped).strip()
            parts = [p.strip() for p in re.split(r"\.\s+", stripped) if len(p.strip()) >= 12]
            if len(parts) >= 2:
                title = parts[1]
            elif parts:
                title = parts[0]
        refs.append({
            "cite_key": f"ref-{idx}",
            "entry_type": "text",
            "doi": doi,
            "title": title[:240],
            "author": "",
            "year": int(yr_m.group(1)) if yr_m else None,
            "raw": line[:300],
        })
    return refs


def parse_references(text: str) -> list[dict[str, Any]]:
    bib = parse_bibtex(text)
    if bib:
        return bib
    return parse_plain_references(text)
