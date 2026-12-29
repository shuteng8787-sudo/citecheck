# CiteCheck (08 · #26 · Layer-1 Sandbox)

[![Live Portal](https://img.shields.io/badge/Live%20Portal-CiteCheck-0ea5e9)](https://shuteng8787-sudo.github.io/citecheck/)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

> **Deterministic AI-Hallucinated Citation & Real DOI Verification Primitive**  
> Zero LLM tokens · Zero cash spend · Pure Python 3.14 stdlib · Public Registry Lookup (`Crossref` / `OpenAlex` / `PubMed`)

- **Live Portal & Benchmark**: <https://shuteng8787-sudo.github.io/citecheck/>

## What It Answers

- *Does an LLM-generated DOI actually resolve in Crossref/OpenAlex, or was it fabricated?*
- *Was a real DOI spliced onto a mismatched title or publication year (`title_year_mismatch_suspect`)?*
- *Can an AI coding assistant verify BibTeX and inline references deterministically via CLI or read-only MCP?*

## 30-Second Quickstart (Zero `npm` / `PyPI` Install Required)

```bash
git clone --depth 1 https://github.com/shuteng8787-sudo/citecheck.git && cd citecheck
python citecheck/cli.py --text "10.1038/nature14539" --json
python citecheck/cli.py --file refs.bib --json
```

## What It Does
1. **Parse BibTeX & Reference Lists** (`citecheck/parser.py`): Extracts DOIs, titles, years, and author surnames deterministically.
2. **Verify Against Official Public Registries** (`citecheck/verifier.py`): Resolves DOIs and titles strictly against allowlisted public open-science registries (`api.crossref.org`, `api.openalex.org`, `eutils.ncbi.nlm.nih.gov`), detecting:
   - `verified_doi_match` (authentic work matching title & year)
   - `title_year_mismatch_suspect` (real DOI spliced onto a different/altered title or year)
   - `doi_not_found_hallucination_risk` (fabricated DOI absent from Crossref & OpenAlex)
   - `title_verified_missing_doi` (real paper matched by title with canonical DOI suggested)
   - `unverified_not_found` (no matching public record found)
3. **CLI & Read-Only MCP Primitive**:
   ```bash
   python citecheck/cli.py --doi 10.1038/nature14539
   python citecheck/cli.py --file refs.bib --json
   python citecheck/mcp_server.py
   ```

## Disclaimer
Independent Layer-1 open-data sandbox. Auxiliary reference verification tool powered by public metadata from Crossref, OpenAlex, and NCBI PubMed. Not an official publisher validation service; authors remain solely responsible for academic integrity and citation accuracy. MIT License.
