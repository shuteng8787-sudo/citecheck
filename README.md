# CiteCheck (08 · #26 · Layer-1 Sandbox)

> **Deterministic AI-Hallucinated Citation & Real DOI Verification Primitive**  
> Zero LLM tokens · Zero cash spend · Pure Python 3.14 stdlib · 100% Browser-Local Public Registry Lookup (`Crossref` / `OpenAlex` / `PubMed`)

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
