#!/usr/bin/env python3
"""Generate the static recruiter landing page and sanitized brief pages.

Reads ``portfolio/proof-manifest.json``, ``portfolio/linkedin-positioning.json``,
and markdown briefs in ``portfolio/briefs/`` to deterministically emit:

- ``portfolio/site/index.html``
- ``portfolio/site/styles.css``
- ``portfolio/site/briefs/enterprise-knowledge-assistant.html``
- ``portfolio/site/briefs/contract-risk-analyzer-policy-summary.html``
"""

from __future__ import annotations

import argparse
import html
import json
import re
from pathlib import Path
from typing import Any

PORTFOLIO_DIR = Path(__file__).resolve().parents[1]
DEFAULT_MANIFEST = PORTFOLIO_DIR / "proof-manifest.json"
DEFAULT_LINKEDIN = PORTFOLIO_DIR / "linkedin-positioning.json"
DEFAULT_OUT_DIR = PORTFOLIO_DIR / "site"

STYLES_CSS = """\
:root {
  --bg: #0b0d12;
  --bg-elevated: #121621;
  --bg-card: #151a27;
  --border: #242b3d;
  --border-strong: #333e57;
  --text: #f3f6fc;
  --text-muted: #9aa6bf;
  --text-subtle: #7c87a0;
  --accent: #6ee7b7;
  --accent-blue: #60a5fa;
  --accent-amber: #fbbf24;
  --accent-purple: #c084fc;
  --radius: 14px;
  --radius-sm: 8px;
  --max-width: 1120px;
}

*,
*::before,
*::after {
  box-sizing: border-box;
}

html {
  background: var(--bg);
  color: var(--text);
  font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Inter, Roboto, sans-serif;
  line-height: 1.6;
  -webkit-font-smoothing: antialiased;
}

body {
  margin: 0;
  background:
    radial-gradient(circle at 12% 0%, rgba(96, 165, 250, 0.12), transparent 38%),
    radial-gradient(circle at 88% 8%, rgba(110, 231, 183, 0.08), transparent 34%),
    var(--bg);
  min-height: 100vh;
}

a {
  color: var(--accent-blue);
  text-decoration: none;
}

a:hover {
  text-decoration: underline;
}

.container {
  width: 100%;
  max-width: var(--max-width);
  margin: 0 auto;
  padding: 0 20px;
}

.site-header {
  border-bottom: 1px solid var(--border);
  background: rgba(11, 13, 18, 0.88);
  position: sticky;
  top: 0;
  z-index: 20;
  backdrop-filter: blur(10px);
}

.nav-bar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
  min-height: 64px;
  flex-wrap: wrap;
  padding: 10px 0;
}

.brand {
  font-weight: 700;
  color: var(--text);
  font-size: 0.98rem;
  letter-spacing: -0.01em;
}

.nav-links {
  display: flex;
  align-items: center;
  gap: 18px;
  flex-wrap: wrap;
  font-size: 0.9rem;
}

.nav-links a {
  color: var(--text-muted);
}

.nav-links a:hover {
  color: var(--text);
  text-decoration: none;
}

.hero {
  padding: 56px 0 36px;
}

.eyebrow {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  font-size: 0.78rem;
  font-weight: 600;
  letter-spacing: 0.06em;
  text-transform: uppercase;
  color: var(--accent);
  background: rgba(110, 231, 183, 0.1);
  border: 1px solid rgba(110, 231, 183, 0.28);
  padding: 5px 12px;
  border-radius: 999px;
}

.hero h1 {
  margin: 18px 0 12px;
  font-size: clamp(1.9rem, 4vw, 2.85rem);
  line-height: 1.15;
  letter-spacing: -0.03em;
}

.hero-subtitle {
  margin: 0;
  font-size: 1.08rem;
  color: var(--text-muted);
  max-width: 760px;
}

.hero-actions {
  display: flex;
  flex-wrap: wrap;
  gap: 12px;
  margin-top: 24px;
}

.btn {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  padding: 10px 16px;
  border-radius: var(--radius-sm);
  font-size: 0.9rem;
  font-weight: 600;
  border: 1px solid var(--border-strong);
  color: var(--text);
  background: var(--bg-elevated);
  transition: border-color 0.15s ease, background 0.15s ease;
}

.btn:hover {
  text-decoration: none;
  border-color: var(--accent-blue);
  background: #1a2234;
}

.btn-primary {
  background: var(--accent-blue);
  border-color: var(--accent-blue);
  color: #07101f;
}

.btn-primary:hover {
  background: #93c5fd;
  border-color: #93c5fd;
}

.summary-strip {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 14px;
  margin: 24px 0 12px;
}

.metric-card {
  background: var(--bg-elevated);
  border: 1px solid var(--border);
  border-radius: var(--radius);
  padding: 16px 18px;
}

.metric-value {
  font-size: 1.45rem;
  font-weight: 700;
  color: var(--text);
  line-height: 1.2;
}

.metric-label {
  font-size: 0.82rem;
  color: var(--text-muted);
  margin-top: 4px;
}

.section {
  padding: 32px 0;
}

.section-header {
  margin-bottom: 20px;
}

.section-header h2 {
  margin: 0 0 6px;
  font-size: 1.45rem;
  letter-spacing: -0.02em;
}

.section-header p {
  margin: 0;
  color: var(--text-muted);
  font-size: 0.95rem;
  max-width: 780px;
}

.cards-grid {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 18px;
}

.card {
  background: var(--bg-card);
  border: 1px solid var(--border);
  border-radius: var(--radius);
  padding: 22px;
  display: flex;
  flex-direction: column;
  gap: 14px;
  min-width: 0;
}

.card-top {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 10px;
  flex-wrap: wrap;
}

.card h3 {
  margin: 0;
  font-size: 1.18rem;
  letter-spacing: -0.01em;
}

.card-tagline {
  margin: 4px 0 0;
  color: var(--text-muted);
  font-size: 0.9rem;
}

.badge {
  display: inline-flex;
  align-items: center;
  padding: 4px 10px;
  border-radius: 999px;
  font-size: 0.74rem;
  font-weight: 600;
  white-space: nowrap;
}

.badge-public {
  color: var(--accent);
  background: rgba(110, 231, 183, 0.12);
  border: 1px solid rgba(110, 231, 183, 0.3);
}

.badge-private {
  color: var(--accent-amber);
  background: rgba(251, 191, 36, 0.12);
  border: 1px solid rgba(251, 191, 36, 0.32);
}

.badge-brief {
  color: var(--accent-purple);
  background: rgba(192, 132, 252, 0.12);
  border: 1px solid rgba(192, 132, 252, 0.32);
}

.detail-block h4 {
  margin: 0 0 4px;
  font-size: 0.76rem;
  text-transform: uppercase;
  letter-spacing: 0.06em;
  color: var(--text-subtle);
}

.detail-block p {
  margin: 0;
  font-size: 0.9rem;
  color: var(--text-muted);
}

.disclosure {
  font-size: 0.82rem;
  color: var(--text-subtle);
  background: rgba(255, 255, 255, 0.025);
  border-left: 3px solid var(--border-strong);
  padding: 10px 12px;
  border-radius: 0 var(--radius-sm) var(--radius-sm) 0;
}

.tags {
  display: flex;
  flex-wrap: wrap;
  gap: 7px;
}

.tag {
  font-size: 0.76rem;
  padding: 3px 9px;
  border-radius: 6px;
  background: #1d2436;
  border: 1px solid var(--border);
  color: #d6e0f5;
}

.evidence-list {
  display: flex;
  flex-direction: column;
  gap: 8px;
  margin-top: auto;
  padding-top: 8px;
  border-top: 1px solid var(--border);
}

.evidence-link {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  padding: 8px 11px;
  border-radius: var(--radius-sm);
  background: var(--bg-elevated);
  border: 1px solid var(--border);
  font-size: 0.84rem;
  color: var(--text);
  overflow-wrap: anywhere;
}

.evidence-link:hover {
  border-color: var(--accent-blue);
  text-decoration: none;
}

.access-pill {
  font-size: 0.7rem;
  color: var(--text-subtle);
  text-transform: uppercase;
  letter-spacing: 0.05em;
  flex-shrink: 0;
}

.brief-panel {
  background: var(--bg-card);
  border: 1px solid var(--border);
  border-radius: var(--radius);
  padding: 24px;
  display: grid;
  grid-template-columns: 1.5fr 1fr;
  gap: 24px;
  align-items: start;
}

.diagram-box {
  background: #0d111a;
  border: 1px solid var(--border);
  border-radius: var(--radius-sm);
  padding: 16px;
  font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
  font-size: 0.78rem;
  line-height: 1.55;
  color: #cbd5e1;
  overflow-x: auto;
  white-space: pre;
}

.positioning-card {
  background: var(--bg-elevated);
  border: 1px solid var(--border);
  border-radius: var(--radius);
  padding: 22px;
}

.headline-preview {
  background: #0d111a;
  border: 1px solid var(--border-strong);
  border-radius: var(--radius-sm);
  padding: 14px 16px;
  font-size: 0.96rem;
  color: var(--text);
  margin: 12px 0;
  overflow-wrap: anywhere;
}

.meta-row {
  display: flex;
  flex-wrap: wrap;
  gap: 16px;
  font-size: 0.84rem;
  color: var(--text-muted);
}

.site-footer {
  border-top: 1px solid var(--border);
  margin-top: 40px;
  padding: 28px 0 44px;
  color: var(--text-subtle);
  font-size: 0.85rem;
}

.brief-article {
  max-width: 820px;
  margin: 36px auto 56px;
  background: var(--bg-card);
  border: 1px solid var(--border);
  border-radius: var(--radius);
  padding: 32px;
}

.brief-article h1 {
  margin-top: 0;
  font-size: clamp(1.5rem, 3vw, 2.1rem);
  line-height: 1.2;
}

.brief-article h2 {
  margin-top: 28px;
  font-size: 1.2rem;
  border-bottom: 1px solid var(--border);
  padding-bottom: 6px;
}

.brief-article blockquote {
  margin: 16px 0;
  padding: 12px 16px;
  background: rgba(192, 132, 252, 0.08);
  border-left: 3px solid var(--accent-purple);
  border-radius: 0 var(--radius-sm) var(--radius-sm) 0;
  color: var(--text-muted);
}

.brief-article pre {
  background: #0d111a;
  border: 1px solid var(--border);
  border-radius: var(--radius-sm);
  padding: 14px;
  overflow-x: auto;
  font-size: 0.82rem;
}

.brief-article code {
  font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
  font-size: 0.86em;
  background: rgba(255, 255, 255, 0.06);
  padding: 2px 5px;
  border-radius: 4px;
}

.brief-article pre code {
  background: transparent;
  padding: 0;
}

.table-wrap {
  width: 100%;
  overflow-x: auto;
  margin: 16px 0;
}

.brief-article table {
  width: 100%;
  border-collapse: collapse;
  font-size: 0.88rem;
}

.brief-article th,
.brief-article td {
  text-align: left;
  padding: 10px 12px;
  border-bottom: 1px solid var(--border);
}

.brief-article th {
  color: var(--text);
  background: rgba(255, 255, 255, 0.03);
}

.brief-article td {
  color: var(--text-muted);
}

@media (max-width: 980px) {
  .cards-grid {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
  .summary-strip {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
  .brief-panel {
    grid-template-columns: 1fr;
  }
}

@media (max-width: 640px) {
  .cards-grid,
  .summary-strip {
    grid-template-columns: 1fr;
  }
  .hero {
    padding: 36px 0 24px;
  }
  .brief-article {
    padding: 20px;
  }
}
"""


def _esc(value: str) -> str:
    return html.escape(value, quote=True)


def _inline_md(text: str) -> str:
    escaped = _esc(text)
    escaped = re.sub(r"`([^`]+)`", r"<code>\1</code>", escaped)
    escaped = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", escaped)
    return escaped


def render_markdown_to_html(markdown_text: str) -> str:
    """Convert the subset of Markdown used in sanitized briefs to clean HTML."""
    lines = markdown_text.splitlines()
    out: list[str] = []
    i = 0
    while i < len(lines):
        line = lines[i]
        stripped = line.strip()

        if not stripped:
            i += 1
            continue

        if stripped.startswith("```"):
            code_lines: list[str] = []
            i += 1
            while i < len(lines) and not lines[i].strip().startswith("```"):
                code_lines.append(lines[i])
                i += 1
            i += 1
            out.append(f"<pre><code>{_esc(chr(10).join(code_lines))}</code></pre>")
            continue

        if stripped.startswith("# "):
            out.append(f"<h1>{_inline_md(stripped[2:])}</h1>")
            i += 1
            continue

        if stripped.startswith("## "):
            out.append(f"<h2>{_inline_md(stripped[3:])}</h2>")
            i += 1
            continue

        if stripped.startswith("> "):
            quote_lines: list[str] = []
            while i < len(lines) and lines[i].strip().startswith("> "):
                quote_lines.append(_inline_md(lines[i].strip()[2:]))
                i += 1
            out.append(f"<blockquote>{'<br>'.join(quote_lines)}</blockquote>")
            continue

        if stripped.startswith("|") and i + 1 < len(lines) and "---" in lines[i + 1]:
            headers = [cell.strip() for cell in stripped.strip("|").split("|")]
            i += 2
            rows: list[list[str]] = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                rows.append(
                    [cell.strip() for cell in lines[i].strip().strip("|").split("|")]
                )
                i += 1
            thead = "".join(f"<th>{_inline_md(h)}</th>" for h in headers)
            tbody_rows = []
            for row in rows:
                cells = "".join(f"<td>{_inline_md(c)}</td>" for c in row)
                tbody_rows.append(f"<tr>{cells}</tr>")
            out.append(
                '<div class="table-wrap"><table><thead><tr>'
                f"{thead}</tr></thead><tbody>{''.join(tbody_rows)}</tbody></table></div>"
            )
            continue

        if stripped.startswith("- "):
            items: list[str] = []
            while i < len(lines) and lines[i].strip().startswith("- "):
                items.append(f"<li>{_inline_md(lines[i].strip()[2:])}</li>")
                i += 1
            out.append(f"<ul>{''.join(items)}</ul>")
            continue

        para_lines: list[str] = []
        while (
            i < len(lines)
            and lines[i].strip()
            and not lines[i].strip().startswith(("# ", "## ", "> ", "- ", "```", "|"))
        ):
            para_lines.append(_inline_md(lines[i].strip()))
            i += 1
        out.append(f"<p>{' '.join(para_lines)}</p>")

    return "\n".join(out)


def render_brief_page(title: str, candidate_name: str, body_html: str) -> str:
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{_esc(title)} — {_esc(candidate_name)}</title>
  <link rel="stylesheet" href="../styles.css">
</head>
<body>
  <header class="site-header">
    <div class="container nav-bar">
      <a class="brand" href="../index.html">{_esc(candidate_name)} · Proof Manifest</a>
      <nav class="nav-links" aria-label="Brief navigation">
        <a href="../index.html">Back to Recruiter Landing Page</a>
      </nav>
    </div>
  </header>
  <main class="container">
    <article class="brief-article">
      {body_html}
    </article>
  </main>
</body>
</html>
"""


def _render_repo_card(project: dict[str, Any]) -> str:
    badge_class = "badge-private" if project["visibility"] == "private" else "badge-public"
    tags_html = "".join(f'<span class="tag">{_esc(tech)}</span>' for tech in project["stack"])
    links_html = []
    for link in project["evidence_links"]:
        is_external = link["url"].startswith(("http://", "https://"))
        target_attrs = ' target="_blank" rel="noopener noreferrer"' if is_external else ""
        access_label = "Private Snapshot" if link["access"] == "private_snapshot" else "Public"
        links_html.append(
            f'<a class="evidence-link" href="{_esc(link["url"])}"{target_attrs}>'
            f'<span>{_esc(link["label"])}</span>'
            f'<span class="access-pill">{_esc(access_label)}</span>'
            "</a>"
        )

    return f"""      <article class="card" data-project-id="{_esc(project['id'])}">
        <div class="card-top">
          <div>
            <h3>{_esc(project['name'])}</h3>
            <p class="card-tagline">{_esc(project['tagline'])}</p>
          </div>
          <span class="badge {badge_class}">{_esc(project['status_badge'])}</span>
        </div>
        <div class="detail-block">
          <h4>Problem</h4>
          <p>{_esc(project['problem'])}</p>
        </div>
        <div class="detail-block">
          <h4>Architecture</h4>
          <p>{_esc(project['architecture'])}</p>
        </div>
        <div class="tags" aria-label="Technology stack">{tags_html}</div>
        <div class="disclosure">{_esc(project['status_disclosure'])}</div>
        <div class="evidence-list" aria-label="Verified evidence links">
          {''.join(links_html)}
        </div>
      </article>"""


def render_index_page(manifest: dict[str, Any], linkedin: dict[str, Any]) -> str:
    candidate = manifest["candidate"]
    verified_repos = manifest["verified_repositories"]
    case_studies = manifest["sanitized_case_studies"]
    eka = case_studies[0]

    repo_cards_html = "\n".join(_render_repo_card(p) for p in verified_repos)
    eka_tags_html = "".join(f'<span class="tag">{_esc(t)}</span>' for t in eka["stack"])
    eka_links_html = "".join(
        f'<a class="btn btn-primary" href="{_esc(link["url"])}">{_esc(link["label"])}</a>'
        for link in eka["evidence_links"]
    )

    headline = linkedin["proposed_headline"]
    matched_skills = [
        skill
        for skill in linkedin["core_portfolio_skills"]
        if skill.lower() in headline.lower()
    ]
    skill_tags_html = "".join(
        f'<span class="tag">{_esc(skill)}</span>'
        for skill in linkedin["core_portfolio_skills"]
    )

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{_esc(candidate['name'])} — Verified AI Engineering Proof Manifest</title>
  <meta name="description" content="Curated recruiter proof manifest grounded in verified repositories and sanitized enterprise architecture briefs.">
  <link rel="stylesheet" href="styles.css">
</head>
<body>
  <header class="site-header">
    <div class="container nav-bar">
      <a class="brand" href="index.html">{_esc(candidate['name'])}</a>
      <nav class="nav-links" aria-label="Primary navigation">
        <a href="#verified-repositories">Verified Repositories</a>
        <a href="#enterprise-brief">Enterprise Brief</a>
        <a href="#linkedin-positioning">LinkedIn Draft</a>
        <a href="{_esc(candidate['github_profile'])}" target="_blank" rel="noopener noreferrer">GitHub</a>
        <a href="{_esc(candidate['linkedin_profile'])}" target="_blank" rel="noopener noreferrer">LinkedIn</a>
      </nav>
    </div>
  </header>

  <main class="container">
    <section class="hero">
      <span class="eyebrow">Verified Technical Proof Manifest</span>
      <h1>{_esc(candidate['name'])} — {_esc(candidate['title'])}</h1>
      <p class="hero-subtitle">{_esc(candidate['positioning'])}</p>
      <div class="hero-actions">
        <a class="btn btn-primary" href="#verified-repositories">Inspect Verified Proof</a>
        <a class="btn" href="{_esc(candidate['github_profile'])}" target="_blank" rel="noopener noreferrer">GitHub Profile</a>
        <a class="btn" href="{_esc(candidate['linkedin_profile'])}" target="_blank" rel="noopener noreferrer">LinkedIn Profile</a>
      </div>

      <div class="summary-strip" aria-label="Verification highlights">
        <div class="metric-card">
          <div class="metric-value">{len(verified_repos)}</div>
          <div class="metric-label">Verified Featured Repositories</div>
        </div>
        <div class="metric-card">
          <div class="metric-value">{len(case_studies)}</div>
          <div class="metric-label">Sanitized Enterprise Brief</div>
        </div>
        <div class="metric-card">
          <div class="metric-value">{len(matched_skills)}/{len(linkedin['core_portfolio_skills'])}</div>
          <div class="metric-label">Draft Headline Skill Coverage</div>
        </div>
        <div class="metric-card">
          <div class="metric-value">0</div>
          <div class="metric-label">Unverified Public Code Claims</div>
        </div>
      </div>
    </section>

    <section class="section" id="verified-repositories">
      <div class="section-header">
        <h2>Featured Verified Repositories</h2>
        <p>Every featured project below links directly to a verified repository or labeled private engineering snapshot with honest maturity disclosures.</p>
      </div>
      <div class="cards-grid">
{repo_cards_html}
      </div>
    </section>

    <section class="section" id="enterprise-brief">
      <div class="section-header">
        <h2>Sanitized Enterprise Architecture Brief</h2>
        <p>Proprietary work is documented strictly as a sanitized architecture brief with no dead public repository link.</p>
      </div>
      <div class="brief-panel" data-case-study-id="{_esc(eka['id'])}">
        <div style="display:flex;flex-direction:column;gap:14px;">
          <div class="card-top">
            <div>
              <h3 style="margin:0;font-size:1.25rem;">{_esc(eka['name'])}</h3>
              <p class="card-tagline">{_esc(eka['tagline'])}</p>
            </div>
            <span class="badge badge-brief">{_esc(eka['status_badge'])}</span>
          </div>
          <div class="detail-block">
            <h4>Problem</h4>
            <p>{_esc(eka['problem'])}</p>
          </div>
          <div class="detail-block">
            <h4>Architecture</h4>
            <p>{_esc(eka['architecture'])}</p>
          </div>
          <div class="tags" aria-label="Enterprise Knowledge Assistant stack">{eka_tags_html}</div>
          <div class="disclosure">{_esc(eka['status_disclosure'])}</div>
          <div>{eka_links_html}</div>
        </div>
        <div class="diagram-box" aria-label="Enterprise Knowledge Assistant architecture flow">User Query (Role-Scoped)
   |
   v
FastAPI Gateway + Guardrails
   |
   v
LangGraph Stateful Orchestrator
  |-&gt; Intent Router
  |-&gt; Hybrid Retrieval (Vector + SQL)
  |-&gt; Azure OpenAI Grounded Synthesis
  |-&gt; Citation Verification / Abstention
   |
   v
Grounded Answer + Citations + Audit Log</div>
      </div>
    </section>

    <section class="section" id="linkedin-positioning">
      <div class="section-header">
        <h2>LinkedIn Headline Positioning Draft</h2>
        <p>Drafted to align recruiter search discovery with core portfolio skills. External profile edits remain paused until explicit user approval.</p>
      </div>
      <div class="positioning-card">
        <div class="card-top">
          <h3 style="margin:0;font-size:1.05rem;">Proposed Headline for tirumala569</h3>
          <span class="badge badge-private">Pending User Approval</span>
        </div>
        <div class="headline-preview">{_esc(headline)}</div>
        <div class="meta-row">
          <span>Length: <strong>{len(headline)} / {linkedin['max_headline_length']} chars</strong></span>
          <span>Core Skills Matched: <strong>{len(matched_skills)} / {len(linkedin['core_portfolio_skills'])}</strong></span>
          <span>Added Keywords: <strong>{_esc(', '.join(linkedin['required_added_skills']))}</strong></span>
        </div>
        <div class="tags" style="margin-top:14px;" aria-label="Core portfolio skills">{skill_tags_html}</div>
      </div>
    </section>
  </main>

  <footer class="site-footer">
    <div class="container">
      Generated from <code>portfolio/proof-manifest.json</code>. Offline research and hackathon scaffold repositories are intentionally excluded from primary featured proof slots.
    </div>
  </footer>
</body>
</html>
"""


def generate_site(
    manifest_path: Path = DEFAULT_MANIFEST,
    linkedin_path: Path = DEFAULT_LINKEDIN,
    out_dir: Path = DEFAULT_OUT_DIR,
) -> list[Path]:
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    linkedin = json.loads(linkedin_path.read_text(encoding="utf-8"))

    out_dir.mkdir(parents=True, exist_ok=True)
    briefs_out = out_dir / "briefs"
    briefs_out.mkdir(parents=True, exist_ok=True)

    written: list[Path] = []

    css_path = out_dir / "styles.css"
    css_path.write_text(STYLES_CSS, encoding="utf-8")
    written.append(css_path)

    index_path = out_dir / "index.html"
    index_path.write_text(render_index_page(manifest, linkedin), encoding="utf-8")
    written.append(index_path)

    candidate_name = manifest["candidate"]["name"]
    briefs_source_dir = manifest_path.parent / "briefs"
    brief_specs = [
        (
            briefs_source_dir / "enterprise-knowledge-assistant.md",
            briefs_out / "enterprise-knowledge-assistant.html",
            "Enterprise Knowledge Assistant — Sanitized Architecture Brief",
        ),
        (
            briefs_source_dir / "contract-risk-analyzer-policy-summary.md",
            briefs_out / "contract-risk-analyzer-policy-summary.html",
            "Contract Risk Analyzer — Sanitized Scoring Policy Summary",
        ),
    ]

    for src_md, dest_html, page_title in brief_specs:
        body_html = render_markdown_to_html(src_md.read_text(encoding="utf-8"))
        dest_html.write_text(
            render_brief_page(page_title, candidate_name, body_html),
            encoding="utf-8",
        )
        written.append(dest_html)

    return written


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path, default=DEFAULT_MANIFEST)
    parser.add_argument("--linkedin", type=Path, default=DEFAULT_LINKEDIN)
    parser.add_argument("--out-dir", type=Path, default=DEFAULT_OUT_DIR)
    args = parser.parse_args()

    written = generate_site(args.manifest, args.linkedin, args.out_dir)
    for path in written:
        print(f"Generated {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
