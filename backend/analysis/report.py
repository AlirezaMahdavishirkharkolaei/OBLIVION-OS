"""Professional HTML and PDF reports from an analysis result.

HTML is self-contained (inline CSS, no external assets). PDF is rendered with
Qt (QTextDocument + QPdfWriter), so no extra dependency is needed.
"""
from __future__ import annotations

import html
from pathlib import Path

SEV_COLOR = {"critical": "#FF394F", "high": "#FF7A3D", "medium": "#FFB347", "low": "#3FA9F5", "info": "#8FB3C4"}


def _e(s) -> str:
    return html.escape(str(s if s is not None else ""))


def render_html(analysis: dict, title: str = "Security Assessment Report", scope: str = "", for_pdf: bool = False) -> str:
    f = analysis.get("findings") or []
    c = analysis.get("counts") or {}
    db = analysis.get("cve_db") or {}
    css = """
    body{font-family:'Rajdhani','Noto Sans','Vazirmatn',sans-serif;color:#0B1219;margin:0;background:#fff}
    .wrap{max-width:980px;margin:0 auto;padding:32px}
    header{background:#05090D;color:#EAF7FC;padding:28px 32px;border-bottom:4px solid #00D9FF}
    header h1{margin:0;font-size:28px;letter-spacing:2px} header .brand{color:#00D9FF;font-weight:700;letter-spacing:6px}
    h2{border-bottom:2px solid #00D9FF;padding-bottom:4px;margin-top:32px}
    table{border-collapse:collapse;width:100%;margin:12px 0} th,td{border:1px solid #d5e3ea;padding:6px 8px;text-align:left;vertical-align:top;font-size:13px}
    th{background:#0B1219;color:#EAF7FC} .sev{color:#fff;font-weight:700;padding:2px 8px;border-radius:3px;white-space:nowrap}
    .card{display:inline-block;min-width:120px;margin:4px 8px 4px 0;padding:10px 14px;border-radius:6px;color:#fff;font-weight:700}
    .muted{color:#56788A;font-size:12px} .fix{background:#f2fafc;border-left:3px solid #00D9FF;padding:6px 10px;margin:6px 0}
    """
    if for_pdf:   # Qt's rich text has no inline-block/padding on spans: use a table
        cards = ("<table cellspacing='6' cellpadding='8' style='border:none'><tr>" + "".join(
            f"<td bgcolor='{SEV_COLOR[s]}' style='border:none;color:#ffffff;font-weight:700'>{_e(s.upper())}: {c.get(s, 0)}</td>"
            for s in ("critical", "high", "medium", "low")) + "</tr></table>")
    else:
        cards = "".join(f'<span class="card" style="background:{SEV_COLOR[s]}">{_e(s.upper())}: {c.get(s, 0)}</span>'
                        for s in ("critical", "high", "medium", "low"))
    rows = []
    for i, x in enumerate(f, 1):
        cves = ", ".join(_e(v["id"]) + (f" ({v['score']})" if v.get("score") else "") for v in (x.get("cves") or [])[:6])
        rows.append(f"<tr><td>{i}</td><td><span class='sev' style='background:{SEV_COLOR[x['severity']]}'>{_e(x['severity'].upper())}</span><br>{x['score']}</td>"
                    f"<td><b>{_e(x['title'])}</b><br><span class='muted'>{_e(x['asset'])} · {_e(x['source'])}</span>"
                    + (f"<br><span class='muted'>CVE: {cves}</span>" if cves else "")
                    + f"</td><td>{_e(x['recommendation'])}</td></tr>")
    details = []
    for i, x in enumerate(f[:40], 1):
        cv = "".join(f"<li><b>{_e(v['id'])}</b> (CVSS {_e(v.get('score'))}) {_e(v.get('summary',''))[:260]}</li>"
                     for v in (x.get("cves") or [])[:8])
        details.append(f"<h3>{i}. {_e(x['title'])}</h3><p><span class='sev' style='background:{SEV_COLOR[x['severity']]}'>"
                       f"{_e(x['severity'].upper())} {x['score']}</span> &nbsp; <b>Asset:</b> {_e(x['asset'])} &nbsp; "
                       f"<b>Source:</b> {_e(x['source'])}</p>"
                       + (f"<p class='muted'>{_e(x['evidence'])[:600]}</p>" if x.get("evidence") else "")
                       + f"<div class='fix'><b>Remediation:</b> {_e(x['recommendation'])}</div>"
                       + (f"<ul>{cv}</ul>" if cv else ""))
    meta = f"Generated {_e(analysis.get('generated'))}" + (" · Scope: " + _e(scope) if scope else "")
    if for_pdf:
        head = (f"<table width='100%' cellpadding='18' style='border:none'><tr><td bgcolor='#05090D' style='border:none'>"
                f"<span style='color:#EAF7FC;font-size:20px;font-weight:700'>NY</span><span style='color:#00D9FF;font-size:20px;font-weight:700'>X</span>"
                f"<span style='color:#EAF7FC;font-size:20px;font-weight:700'>OR</span><br>"
                f"<span style='color:#EAF7FC;font-size:26px;font-weight:700'>{_e(title)}</span><br>"
                f"<span style='color:#8FB3C4;font-size:12px'>{meta}</span></td></tr></table>")
    else:
        head = (f'<header><div class="brand">NY<span style="color:#EAF7FC">X</span>OR</div><h1>{_e(title)}</h1>'
                f'<div class="muted" style="color:#8FB3C4">{meta}</div></header>')
    body = f"""
{head}
<div class="wrap">
<h2>Executive summary</h2><p>{_e(analysis.get('summary'))}</p><div>{cards}</div>
<h2>Findings ({len(f)})</h2>
<table><tr><th>#</th><th>Severity</th><th>Finding</th><th>Remediation</th></tr>{''.join(rows) or '<tr><td colspan=4>No findings.</td></tr>'}</table>
<h2>Details</h2>{''.join(details)}
<h2>Method and limitations</h2>
<p>Findings come from the tools listed per item (Nmap, Nikto, Suricata, TShark, the system journal) and were ranked by
NYXOR's offline risk engine. CVE matches are based on product versions in an offline copy of the NVD
({_e(db.get('cves', 'n/a'))} CVEs, built {_e(db.get('built', 'n/a'))}); distribution backports can fix a CVE without
changing the version, so confirm each match with the vendor advisory. Absence of findings is not proof of security.
All testing must be covered by written authorization.</p>
<p class="muted">Report produced by NYXOR - analyze · protect · prevail</p></div>"""
    return f"<!DOCTYPE html><html><head><meta charset='utf-8'><title>{_e(title)}</title><style>{css}</style></head><body>{body}</body></html>"


def write_html(analysis: dict, path: str | Path, **kw) -> str:
    Path(path).write_text(render_html(analysis, **kw), encoding="utf-8")
    return str(path)


def write_pdf(analysis: dict, path: str | Path, **kw) -> str:
    """Render the report to PDF with Qt (needs a QGuiApplication)."""
    from PySide6.QtGui import QTextDocument, QPdfWriter, QPageSize, QPageLayout
    from PySide6.QtCore import QMarginsF, QSizeF
    writer = QPdfWriter(str(path))
    writer.setResolution(96)                   # 1 CSS px = 1 device px, so font sizes are right
    writer.setPageSize(QPageSize(QPageSize.A4))
    writer.setPageMargins(QMarginsF(12, 12, 12, 12), QPageLayout.Millimeter)
    writer.setTitle(kw.get("title", "Security Assessment Report"))
    writer.setCreator("NYXOR")
    doc = QTextDocument()
    doc.setHtml(render_html(analysis, for_pdf=True, **kw))
    doc.setPageSize(QSizeF(writer.width(), writer.height()))
    doc.print_(writer)
    return str(path)
