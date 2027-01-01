"""Build CiteCheck (08 · #26 · Layer-1 Sandbox) static site with zero-login browser DOI verifier & 7/7 SEO/GEO."""

from __future__ import annotations

import html
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

OPS_DIR = Path(__file__).resolve().parent
ROOT_DIR = OPS_DIR.parent
DIST_DIR = ROOT_DIR / "dist-site"
BASE_URL = "https://shuteng8787-sudo.github.io/citecheck"


def _load_json(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {}
    return json.loads(path.read_text(encoding="utf-8", errors="replace"))


def build_all() -> dict[str, Any]:
    DIST_DIR.mkdir(parents=True, exist_ok=True)
    (DIST_DIR / ".nojekyll").write_text("", encoding="utf-8")
    data_out = DIST_DIR / "data"
    data_out.mkdir(parents=True, exist_ok=True)

    latest = _load_json(ROOT_DIR / "citecheck" / "data" / "citecheck_latest.json")
    history_path = ROOT_DIR / "citecheck" / "data" / "benchmark_history.json"
    if latest:
        (data_out / "citecheck_latest.json").write_text(json.dumps(latest, ensure_ascii=False, indent=2), encoding="utf-8")
    if history_path.exists():
        (data_out / "benchmark_history.json").write_text(history_path.read_text(encoding="utf-8"), encoding="utf-8")

    s = latest.get("summary") or {}
    cases = latest.get("cases") or []
    live_samples = latest.get("live_samples") or []
    rows_html = []
    for c in cases:
        v = str(c.get("verdict") or "")
        col = "#34d399" if v == "verified_doi_match" else ("#f87171" if "hallucination" in v else "#fbbf24")
        canon = c.get("canonical") or {}
        rows_html.append(
            f"<tr><td><code>{html.escape(str(c.get('cite_key') or ''))}</code></td>"
            f"<td><code>{html.escape(str(c.get('claimed_doi') or '-'))}</code></td>"
            f"<td>{html.escape(str(c.get('claimed_title') or '')[:64])}</td>"
            f"<td><span style='color:{col};font-weight:600'>{html.escape(v)}</span></td>"
            f"<td>{html.escape(str(canon.get('title') or '-')[:56])} ({html.escape(str(canon.get('year') or '-'))})</td></tr>"
        )
    bench_rows = "\n".join(rows_html)
    live_rows_html = []
    for c in live_samples:
        v = str(c.get("verdict") or "")
        col = "#34d399" if v == "verified_doi_match" else "#fbbf24"
        canon = c.get("canonical") or {}
        live_rows_html.append(
            f"<tr><td><code>{html.escape(str(c.get('cite_key') or ''))}</code></td>"
            f"<td><code>{html.escape(str(c.get('claimed_doi') or '-'))}</code></td>"
            f"<td>{html.escape(str(c.get('claimed_title') or '')[:64])}</td>"
            f"<td><span style='color:{col};font-weight:600'>{html.escape(v)}</span></td>"
            f"<td>{html.escape(str(canon.get('registry') or '-'))} ({html.escape(str(canon.get('year') or '-'))})</td></tr>"
        )
    live_rows = "\n".join(live_rows_html) or "<tr><td colspan='5' class='muted'>Pending next daily live OpenAlex sample.</td></tr>"
    built_at = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    built_iso = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    json_ld = json.dumps(
        [
            {
                "@context": "https://schema.org",
                "@type": "SoftwareApplication",
                "name": "CiteCheck",
                "url": f"{BASE_URL}/",
                "applicationCategory": "DeveloperApplication",
                "operatingSystem": "Web Browser",
                "license": "https://opensource.org/licenses/MIT",
                "description": "Zero-login browser-local BibTeX and DOI reference verifier checking Crossref, OpenAlex, and PubMed.",
            },
            {
                "@context": "https://schema.org",
                "@type": "Dataset",
                "name": "CiteCheck Open-Science DOI & AI Hallucination Detection Benchmark",
                "description": "Daily open-science benchmark verifying authentic DOIs and catching fabricated DOIs or tampered titles/years against Crossref and OpenAlex. Auxiliary lookup only.",
                "url": f"{BASE_URL}/",
                "license": "https://opensource.org/licenses/MIT",
                "dateModified": built_iso,
                "creator": {"@type": "Organization", "name": "CiteCheck"},
                "distribution": [
                    {"@type": "DataDownload", "encodingFormat": "application/json", "contentUrl": f"{BASE_URL}/api/v1/latest.json"},
                    {"@type": "DataDownload", "encodingFormat": "application/json", "contentUrl": f"{BASE_URL}/data/citecheck_latest.json"},
                    {"@type": "DataDownload", "encodingFormat": "application/json", "contentUrl": f"{BASE_URL}/data/benchmark_history.json"},
                ],
            },
        ],
        ensure_ascii=False,
    )

    index_html = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width,initial-scale=1" />
<title>CiteCheck — Free AI Hallucinated Citation &amp; Real DOI Verifier</title>
<meta name="description" content="Zero-login browser-local BibTeX and DOI reference verifier checking Crossref and OpenAlex to catch AI-fabricated citations and title/year tampering." />
<meta property="og:title" content="CiteCheck — Deterministic AI Citation &amp; DOI Verifier" />
<meta property="og:description" content="Catch fabricated DOIs and altered titles in 10 seconds directly against Crossref &amp; OpenAlex public registries." />
<meta property="og:type" content="website" />
<meta property="og:url" content="{BASE_URL}/" />
<script type="application/ld+json">{json_ld}</script>
<style>
  :root{{--bg:#0b1120;--card:#151f32;--border:#293752;--text:#e5edf7;--muted:#93a4bd;--accent:#38bdf8;--good:#22c55e;--warn:#f59e0b;--bad:#ef4444;}}
  *{{box-sizing:border-box}} body{{margin:0;font-family:system-ui,-apple-system,Segoe UI,Roboto,sans-serif;background:var(--bg);color:var(--text);line-height:1.55}}
  .wrap{{max-width:1080px;margin:0 auto;padding:28px 18px 60px}}
  .hero{{background:linear-gradient(135deg,#0c4a6e,#0b1120);border:1px solid var(--border);border-radius:14px;padding:22px;margin-bottom:20px}}
  h1{{margin:0 0 8px;font-size:1.75rem}} .muted{{color:var(--muted);font-size:0.9rem}}
  .card{{background:var(--card);border:1px solid var(--border);border-radius:12px;padding:18px;margin-bottom:18px}}
  .kpi-row{{display:grid;grid-template-columns:repeat(auto-fit,minmax(160px,1fr));gap:12px;margin-top:14px}}
  .kpi{{background:#0b1120aa;border:1px solid var(--border);border-radius:10px;padding:12px}}
  .kpi strong{{display:block;font-size:1.5rem;color:#fff}}
  textarea{{width:100%;background:#070d19;color:var(--text);border:1px solid var(--border);border-radius:8px;padding:10px;font-family:ui-monospace,Consolas,monospace;font-size:0.84rem}}
  .btn{{background:#0284c7;color:#fff;border:none;border-radius:8px;padding:8px 14px;cursor:pointer;font-weight:600;font-size:0.9rem}}
  .btn.sec{{background:transparent;border:1px solid var(--border);color:var(--text)}}
  table{{width:100%;border-collapse:collapse;font-size:0.84rem}} th,td{{padding:8px;border-bottom:1px solid var(--border);text-align:left;vertical-align:top}}
  th{{color:#cbd5e1}} code{{color:#bae6fd}} footer{{margin-top:28px;color:var(--muted);font-size:0.82rem;text-align:center}}
</style>
</head>
<body>
<div class="wrap">
  <section class="hero">
    <h1>CiteCheck (#26) — Deterministic DOI &amp; AI Hallucination Verifier</h1>
    <p class="muted">Paste BibTeX or raw references below. Runs 100% directly from your browser against public Crossref &amp; OpenAlex APIs — zero login, zero server upload, zero LLM guesswork.</p>
    <div class="kpi-row">
      <div class="kpi"><strong>{s.get('benchmark_refs', 0)} + {s.get('live_sampled_refs', 0)}</strong><span class="muted">Benchmark + Live Sample</span></div>
      <div class="kpi"><strong>{s.get('verified_refs', 0)} + {s.get('live_verified_refs', 0)}</strong><span class="muted">Real DOIs Verified</span></div>
      <div class="kpi"><strong>{s.get('fake_dois_caught', 0)} + {s.get('tampered_caught', 0)}</strong><span class="muted">Fake / Tampered Caught</span></div>
      <div class="kpi"><strong>{s.get('benchmark_accuracy_pct', 0)}%</strong><span class="muted">Detection Accuracy</span></div>
    </div>
  </section>

  <section class="card">
    <h2>Live Browser Reference Checker (Crossref + OpenAlex)</h2>
    <div style="display:flex;gap:8px;flex-wrap:wrap;margin-bottom:10px">
      <button class="btn" onclick="runVerify()">Verify Citations Now</button>
      <label class="btn sec" style="cursor:pointer">Upload .bib / .txt<input type="file" accept=".bib,.txt" style="display:none" onchange="loadBibFile(event)"/></label>
      <button class="btn sec" onclick="loadSample()">Load Mixed Sample (Real + Fake)</button>
      <button class="btn sec" onclick="exportReport()">Export Audit JSON</button>
      <button class="btn sec" onclick="downloadCardPNG()">Download PNG Card</button>
      <button class="btn sec" onclick="downloadCardSVG()">Download SVG Card</button>
    </div>
    <textarea id="refInput" rows="7" placeholder="Paste BibTeX entries or one citation/DOI per line..."></textarea>
    <div id="cardBox" style="margin-top:12px"></div>
    <div id="verifyOut" style="margin-top:14px"></div>
  </section>

  <section class="card">
    <h2>Daily Open-Science Verification Benchmark ({html.escape(str(s.get('date_cst') or today))})</h2>
    <p class="muted">Automated daily proof that CiteCheck resolves authentic landmark DOIs while catching synthetic AI-fabricated DOIs and tampered titles/years. JSON: <a href="data/citecheck_latest.json" style="color:var(--accent)">data/citecheck_latest.json</a></p>
    <div style="overflow-x:auto">
      <table><thead><tr><th>Key</th><th>Claimed DOI</th><th>Claimed Title</th><th>Verdict</th><th>Canonical Registry Record</th></tr></thead>
      <tbody>{bench_rows}</tbody></table>
    </div>
  </section>

  <section class="card">
    <h2>Daily Live Recent-Works Sample ({s.get('live_verified_refs', 0)}/{s.get('live_sampled_refs', 0)} Cross-Checked)</h2>
    <p class="muted">Freshly published English articles/preprints dynamically sampled daily from OpenAlex and cross-checked against Crossref/OpenAlex registries.</p>
    <div style="overflow-x:auto">
      <table><thead><tr><th>Key</th><th>DOI</th><th>Title</th><th>Verdict</th><th>Registry Match</th></tr></thead>
      <tbody>{live_rows}</tbody></table>
    </div>
  </section>

  <section class="card">
    <h2>CLI &amp; Agent MCP Primitive</h2>
    <pre style="background:#070d19;padding:12px;border-radius:8px;overflow-x:auto;font-size:0.84rem"><code>python citecheck/cli.py --doi 10.1038/nature14539
python citecheck/cli.py --file references.bib --json
python citecheck/mcp_server.py   # Stdio JSON-RPC 2.0 MCP tools</code></pre>
  </section>

  <footer>CiteCheck — Independent Layer-1 Open-Data Sandbox · Built {built_at} · Auxiliary reference verification using public Crossref/OpenAlex/PubMed metadata; authors remain solely responsible for academic integrity and citation accuracy. MIT License.</footer>
</div>
<script>
const DOI_RE = /\\b(10\\.\\d{{4,9}}\\/[^\\s,;"'<>}}\\]]+)/i;
let lastAudit = [];
function normTokens(t){{ return new Set((t||'').toLowerCase().match(/[a-z0-9]{{2,}}/g)||[]); }}
function sim(a,b){{ const sa=normTokens(a),sb=normTokens(b); if(!sa.size||!sb.size) return 0; let n=0; sa.forEach(x=>{{if(sb.has(x))n++;}}); return Math.round((n/(sa.size+sb.size-n))*1000)/1000; }}
function loadBibFile(ev){{ const f=ev.target.files?.[0]; if(!f)return; f.text().then(t=>{{document.getElementById('refInput').value=t;}}); }}
function loadSample(){{
  document.getElementById('refInput').value =
`LeCun et al. (2015). "Deep learning." Nature. https://doi.org/10.1038/nature14539
Chen et al. (2025). "Quantum Attention Scaling in Biological Graphs." https://doi.org/10.1038/s41586-025-99991-z
Smith et al. (2023). "Federated RL for Maritime Shipping." https://doi.org/10.1038/nature14539`;
}}
async function verifyOne(line){{
  const dm = line.match(DOI_RE);
  const doi = dm ? dm[1].replace(/[.,;)\\]}}]+$/,'') : '';
  const ym = line.match(/\\b(19\\d{{2}}|20[0-3]\\d)\\b/);
  const qm = line.match(/["“]([^"”]{{6,240}})["”]/);
  const claimedTitle = qm ? qm[1] : line.replace(DOI_RE,'').trim().slice(0,140);
  const claimedYear = ym ? parseInt(ym[1],10) : null;
  if(doi){{
    try{{
      const r = await fetch('https://api.crossref.org/works/' + encodeURIComponent(doi));
      if(r.ok){{
        const d = await r.json(); const m = d.message || {{}};
        const cTitle = Array.isArray(m.title)?m.title[0]:(m.title||'');
        const cYear = (m['published-print']||m['published-online']||m.issued||{{}})['date-parts']?.[0]?.[0] || null;
        const score = claimedTitle ? sim(claimedTitle, cTitle) : 1;
        const yrOk = !claimedYear || !cYear || Math.abs(claimedYear-cYear)<=1;
        const verdict = (claimedTitle && (score<0.45 || !yrOk)) ? 'title_year_mismatch_suspect' : 'verified_doi_match';
        return {{doi, claimedTitle, claimedYear, verdict, score, canonicalTitle: cTitle, canonicalYear: cYear}};
      }}
      if(r.status===404){{
        return {{doi, claimedTitle, claimedYear, verdict:'doi_not_found_hallucination_risk', score:0, canonicalTitle:'404 Not Found in Crossref', canonicalYear:null}};
      }}
    }}catch(e){{}}
  }}
  try{{
    const r2 = await fetch('https://api.openalex.org/works?per-page=1&search=' + encodeURIComponent(claimedTitle));
    if(r2.ok){{
      const d2 = await r2.json(); const w = (d2.results||[])[0];
      if(w){{
        const sc = sim(claimedTitle, w.title||'');
        if(sc>=0.55) return {{doi:w.doi||'', claimedTitle, claimedYear, verdict:'title_verified_missing_doi', score:sc, canonicalTitle:w.title, canonicalYear:w.publication_year}};
      }}
    }}
  }}catch(e){{}}
  return {{doi, claimedTitle, claimedYear, verdict:'unverified_not_found', score:0, canonicalTitle:'No match', canonicalYear:null}};
}}
async function runVerify(){{
  const lines = (document.getElementById('refInput').value||'').split(/\\r?\\n/).map(s=>s.trim()).filter(Boolean).slice(0,25);
  const out = document.getElementById('verifyOut');
  if(!lines.length){{ out.innerHTML='<p class="muted">Paste at least one reference or DOI.</p>'; return; }}
  out.innerHTML='<p class="muted">Querying Crossref &amp; OpenAlex directly from your browser...</p>';
  lastAudit = [];
  for(const ln of lines){{ lastAudit.push(await verifyOne(ln)); }}
  out.innerHTML = '<table><thead><tr><th>Verdict</th><th>DOI</th><th>Claimed</th><th>Canonical Registry Match</th></tr></thead><tbody>' +
    lastAudit.map(x=>{{
      const c = x.verdict.startsWith('verified')||x.verdict.startsWith('title_verified') ? '#34d399' : (x.verdict.includes('hallucination')?'#f87171':'#fbbf24');
      return `<tr><td><strong style="color:${{c}}">${{x.verdict}}</strong></td><td><code>${{x.doi||'-'}}</code></td><td>${{x.claimedTitle}} (${{x.claimedYear||'-'}})</td><td>${{x.canonicalTitle}} (${{x.canonicalYear||'-'}})</td></tr>`;
    }}).join('') + '</tbody></table>';
  renderSummaryCard();
}}
function renderSummaryCard(){{
  const total = lastAudit.length;
  const matched = lastAudit.filter(x=>x.verdict==='verified_doi_match'||x.verdict==='title_verified_missing_doi').length;
  const notFound = lastAudit.filter(x=>x.verdict==='doi_not_found_hallucination_risk'||x.verdict==='unverified_not_found').length;
  const mismatch = lastAudit.filter(x=>x.verdict==='title_year_mismatch_suspect').length;
  const ts = new Date().toISOString().slice(0,16).replace('T',' ') + ' UTC';
  const svg = `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 600 220" width="600" height="220" style="max-width:600px;width:100%;height:auto;border-radius:12px;border:1px solid #293752">
    <defs><linearGradient id="ccBg" x1="0" y1="0" x2="1" y2="1"><stop offset="0%" stop-color="#0c4a6e"/><stop offset="100%" stop-color="#0b1120"/></linearGradient></defs>
    <rect width="600" height="220" rx="12" fill="url(#ccBg)"/>
    <text x="24" y="34" fill="#38bdf8" font-size="13" font-weight="700" font-family="system-ui,sans-serif">CITECHECK · PUBLIC REGISTRY LOOKUP SUMMARY</text>
    <text x="24" y="64" fill="#ffffff" font-size="22" font-weight="700" font-family="system-ui,sans-serif">${{total}} Reference(s) Checked · ${{ts}}</text>
    <rect x="24" y="84" width="172" height="72" rx="8" fill="#0b1120cc" stroke="#22c55e"/><text x="36" y="114" fill="#34d399" font-size="24" font-weight="700" font-family="system-ui,sans-serif">${{matched}}</text><text x="36" y="138" fill="#cbd5e1" font-size="12" font-family="system-ui,sans-serif">Matched in Registry</text>
    <rect x="214" y="84" width="172" height="72" rx="8" fill="#0b1120cc" stroke="#f59e0b"/><text x="226" y="114" fill="#fbbf24" font-size="24" font-weight="700" font-family="system-ui,sans-serif">${{mismatch}}</text><text x="226" y="138" fill="#cbd5e1" font-size="12" font-family="system-ui,sans-serif">Title/Year Mismatch</text>
    <rect x="404" y="84" width="172" height="72" rx="8" fill="#0b1120cc" stroke="#ef4444"/><text x="416" y="114" fill="#f87171" font-size="24" font-weight="700" font-family="system-ui,sans-serif">${{notFound}}</text><text x="416" y="138" fill="#cbd5e1" font-size="12" font-family="system-ui,sans-serif">Not Found in Index</text>
    <text x="24" y="182" fill="#93a4bd" font-size="11" font-family="system-ui,sans-serif">Auxiliary lookup via public Crossref/OpenAlex metadata only; not an academic misconduct determination.</text>
    <text x="24" y="202" fill="#64748b" font-size="11" font-family="system-ui,sans-serif">100% browser-local (zero server upload) · shuteng8787-sudo.github.io/citecheck</text>
  </svg>`;
  window._lastCiteCardSvg = svg;
  document.getElementById('cardBox').innerHTML = svg;
}}
function downloadCardSVG(){{
  if(!window._lastCiteCardSvg) return;
  const a=document.createElement('a'); a.href=URL.createObjectURL(new Blob([window._lastCiteCardSvg],{{type:'image/svg+xml;charset=utf-8'}})); a.download='citecheck-lookup-card.svg'; a.click();
}}
function downloadCardPNG(){{
  if(!window._lastCiteCardSvg) return;
  const img=new Image(), url=URL.createObjectURL(new Blob([window._lastCiteCardSvg],{{type:'image/svg+xml;charset=utf-8'}}));
  img.onload=()=>{{ const c=document.createElement('canvas'); c.width=1200; c.height=440; const ctx=c.getContext('2d'); ctx.scale(2,2); ctx.drawImage(img,0,0); URL.revokeObjectURL(url); const a=document.createElement('a'); a.href=c.toDataURL('image/png'); a.download='citecheck-lookup-card.png'; a.click(); }};
  img.src=url;
}}
function exportReport(){{
  const a=document.createElement('a'); a.href=URL.createObjectURL(new Blob([JSON.stringify(lastAudit,null,2)],{{type:'application/json'}})); a.download='citecheck_audit.json'; a.click();
}}
loadSample();
</script>
</body>
</html>
"""
    (DIST_DIR / "index.html").write_text(index_html, encoding="utf-8")
    api_dir = DIST_DIR / "api" / "v1"
    api_dir.mkdir(parents=True, exist_ok=True)
    (api_dir / "latest.json").write_text(
        json.dumps(
            {
                "schema_version": "1.0",
                "project": "CiteCheck",
                "generated_at": built_iso,
                "license": "MIT",
                "attributions": "Crossref REST API, OpenAlex, and PubMed E-utilities public metadata.",
                "disclaimer": "Auxiliary reference verification using public Crossref/OpenAlex/PubMed metadata; authors remain solely responsible for academic integrity and citation accuracy.",
                "summary": s,
                "endpoints": {
                    "benchmark_latest": f"{BASE_URL}/data/citecheck_latest.json",
                    "benchmark_history": f"{BASE_URL}/data/benchmark_history.json",
                },
            },
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )
    (DIST_DIR / "robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: {BASE_URL}/sitemap.xml\n", encoding="utf-8")
    (DIST_DIR / "llms.txt").write_text(
        f"# CiteCheck (08 · #26 · Layer-1 Sandbox)\n"
        f"> Deterministic academic citation & real DOI verifier checking Crossref, OpenAlex, and PubMed to detect AI-hallucinated references.\n\n"
        f"- Web Tool: {BASE_URL}/\n"
        f"- Static API v1 Snapshot: {BASE_URL}/api/v1/latest.json\n"
        f"- Benchmark JSON: {BASE_URL}/data/citecheck_latest.json\n"
        f"- History JSON: {BASE_URL}/data/benchmark_history.json\n",
        encoding="utf-8",
    )
    (DIST_DIR / "sitemap.xml").write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        f"  <url><loc>{BASE_URL}/</loc><lastmod>{today}</lastmod></url>\n</urlset>\n",
        encoding="utf-8",
    )
    pub_date = datetime.now(timezone.utc).strftime("%a, %d %b %Y %H:%M:%S +0000")
    (DIST_DIR / "feed.xml").write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n<rss version="2.0"><channel>'
        f"<title>CiteCheck Open-Science Verification Feed</title><link>{BASE_URL}/</link>"
        "<description>Daily Crossref/OpenAlex DOI verification and AI-hallucination detection benchmark.</description>"
        f"<lastBuildDate>{pub_date}</lastBuildDate><item>"
        f"<title>Benchmark {today}: {s.get('verified_refs', 0)} verified, {s.get('fake_dois_caught', 0)} fake DOIs caught, {s.get('tampered_caught', 0)} tampered caught</title>"
        f"<link>{BASE_URL}/</link><guid>{BASE_URL}/#{today}</guid><pubDate>{pub_date}</pubDate>"
        f"<description>Accuracy: {s.get('benchmark_accuracy_pct', 0)}%</description>"
        "</item></channel></rss>\n",
        encoding="utf-8",
    )
    return {"ok": True, "built_at": built_at, "dist_dir": str(DIST_DIR)}


if __name__ == "__main__":
    print(json.dumps(build_all(), ensure_ascii=False, indent=2))
