# Curated Portfolio Proof Manifest & Recruiter Landing Page

This directory contains the curated recruiter proof manifest, sanitized architecture/policy briefs, static landing page generator, LinkedIn positioning draft, and automated verification audit.

## Structure

- `proof-manifest.json` — Structured source of truth listing only verified repositories (`CredX`, `contract-risk-analyzer`, and `Cross-sell-prediction`), the sanitized `Enterprise Knowledge Assistant` architecture brief, and explicit exclusions (`Comparative-Evaluation-Of-CNN`, `align-paypal`).
- `linkedin-positioning.json` — Draft LinkedIn headline for `https://www.linkedin.com/in/tirumala569` adding `LangGraph`, `FastAPI`, `Azure OpenAI`, and `Docker` within LinkedIn's 220-character limit. External profile updates require explicit user approval.
- `briefs/` — Sanitized Markdown briefs (`enterprise-knowledge-assistant.md` and `contract-risk-analyzer-policy-summary.md`).
- `scripts/generate_landing_page.py` — Deterministically generates the static recruiter landing page and rendered brief pages into `site/`.
- `scripts/verify_proof_manifest.py` — Automated audit script checking manifest completeness, honest status disclosures, private snapshot labeling, link integrity, and LinkedIn headline skill coverage.
- `site/` — Generated static HTML/CSS recruiter landing page ready for local preview or static hosting.

## Usage

Regenerate the static landing page from the manifest:

```bash
python3 portfolio/scripts/generate_landing_page.py
```

Run the automated proof verification audit:

```bash
python3 portfolio/scripts/verify_proof_manifest.py
```

Preview locally:

```bash
python3 -m http.server 8080 --directory portfolio/site
```
