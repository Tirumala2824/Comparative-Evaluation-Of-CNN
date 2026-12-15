#!/usr/bin/env python3
"""Automated verification audit for the curated portfolio proof manifest.

Validates:
1. Manifest schema completeness and strict featured repository allowlist
   (CredX, contract-risk-analyzer, Cross-sell-prediction).
2. Strict exclusion of Comparative-Evaluation-Of-CNN and align-paypal from
   primary featured proof slots.
3. Honest status disclosures and contract-risk-analyzer private snapshot
   artifact exposure (docs/assets/contract-risk-analyzer-demo.mp4 and
   docs/scoring-policy-summary.md).
4. Enterprise Knowledge Assistant sanitized case-study labeling with zero dead
   repository links.
5. Static landing page and local brief link integrity.
6. LinkedIn headline draft coverage (>= 8/10 core skills, required keywords,
   <= 220 characters, pending explicit user approval).
7. Optional live HTTP checks for public repository URLs (--check-remote-urls).
"""

from __future__ import annotations

import argparse
import json
import sys
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass
from html.parser import HTMLParser
from pathlib import Path
from typing import Any

PORTFOLIO_DIR = Path(__file__).resolve().parents[1]
REPO_ROOT = PORTFOLIO_DIR.parent
DEFAULT_MANIFEST = PORTFOLIO_DIR / "proof-manifest.json"
DEFAULT_LINKEDIN = PORTFOLIO_DIR / "linkedin-positioning.json"
DEFAULT_SITE_DIR = PORTFOLIO_DIR / "site"

EXPECTED_FEATURED_REPOS = {
    "Tirumala2824/CredX",
    "Tirumala2824/contract-risk-analyzer",
    "Tirumala2824/Cross-sell-prediction",
}
EXCLUDED_REPOS = {
    "Tirumala2824/Comparative-Evaluation-Of-CNN",
    "Tirumala2824/align-paypal",
}
REQUIRED_LINKEDIN_KEYWORDS = ("LangGraph", "FastAPI", "Azure OpenAI", "Docker")


@dataclass
class CheckResult:
    name: str
    passed: bool
    detail: str


class _LinkExtractor(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.hrefs: list[str] = []
        self.project_ids: list[str] = []
        self.case_study_ids: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attr_map = dict(attrs)
        if tag in ("a", "link") and attr_map.get("href"):
            self.hrefs.append(attr_map["href"])
        if attr_map.get("data-project-id"):
            self.project_ids.append(attr_map["data-project-id"])
        if attr_map.get("data-case-study-id"):
            self.case_study_ids.append(attr_map["data-case-study-id"])


def _is_valid_http_url(url: str) -> bool:
    parsed = urllib.parse.urlparse(url)
    return parsed.scheme == "https" and bool(parsed.netloc)


def _check_remote_url(url: str, timeout: float = 8.0) -> tuple[bool, str]:
    req = urllib.request.Request(
        url,
        method="HEAD",
        headers={"User-Agent": "portfolio-proof-verifier/1.0"},
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return 200 <= resp.status < 400, f"HTTP {resp.status}"
    except urllib.error.HTTPError as exc:
        return False, f"HTTP {exc.code}"
    except Exception as exc:  # pragma: no cover - network error path
        return False, str(exc)


def run_audit(
    manifest_path: Path = DEFAULT_MANIFEST,
    linkedin_path: Path = DEFAULT_LINKEDIN,
    site_dir: Path = DEFAULT_SITE_DIR,
    check_remote_urls: bool = False,
) -> dict[str, Any]:
    results: list[CheckResult] = []

    def record(name: str, condition: bool, detail: str) -> None:
        results.append(CheckResult(name=name, passed=bool(condition), detail=detail))

    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    linkedin = json.loads(linkedin_path.read_text(encoding="utf-8"))

    # 1. Verified repositories allowlist & exclusion enforcement
    verified = manifest.get("verified_repositories", [])
    verified_repo_names = {item.get("repository") for item in verified}
    record(
        "verified_repositories_exact_match",
        verified_repo_names == EXPECTED_FEATURED_REPOS and len(verified) == 3,
        f"Expected {sorted(EXPECTED_FEATURED_REPOS)}, found {sorted(r or '' for r in verified_repo_names)}",
    )
    record(
        "excluded_repositories_not_featured",
        verified_repo_names.isdisjoint(EXCLUDED_REPOS),
        "Verified no excluded research/scaffold repo appears in featured slots",
    )

    # 2. Required fields and valid URLs on every verified repository
    required_repo_fields = (
        "id",
        "name",
        "repository",
        "repository_url",
        "visibility",
        "status_badge",
        "status_disclosure",
        "problem",
        "architecture",
        "stack",
        "evidence_links",
    )
    missing_fields = [
        f"{item.get('id', 'unknown')}.{field}"
        for item in verified
        for field in required_repo_fields
        if not item.get(field)
    ]
    record(
        "verified_repositories_schema_complete",
        not missing_fields,
        "All required manifest fields present" if not missing_fields else f"Missing: {missing_fields}",
    )

    by_id = {item["id"]: item for item in verified}

    # 3. Honest status disclosures
    credx = by_id.get("credx", {})
    record(
        "credx_honest_experimental_status",
        "experimental" in credx.get("status_disclosure", "").lower()
        and "not" in credx.get("status_disclosure", "").lower(),
        "CredX discloses experimental/development-stage status per README.md:L9",
    )

    cross_sell = by_id.get("cross-sell-prediction", {})
    record(
        "cross_sell_honest_research_status",
        "experiment" in cross_sell.get("status_disclosure", "").lower()
        and "not a production" in cross_sell.get("status_disclosure", "").lower(),
        "Cross-sell-prediction discloses public ML experiment status per README.md:L11",
    )

    # 4. Contract Risk Analyzer private snapshot & sanitized artifacts
    cra = by_id.get("contract-risk-analyzer", {})
    cra_assets = cra.get("sanitized_assets", {})
    cra_urls = [link.get("url", "") for link in cra.get("evidence_links", [])]
    record(
        "contract_risk_analyzer_private_snapshot",
        cra.get("visibility") == "private"
        and "private" in cra.get("status_badge", "").lower()
        and cra_assets.get("walkthrough_video_path") == "docs/assets/contract-risk-analyzer-demo.mp4"
        and cra_assets.get("policy_summary_path") == "docs/scoring-policy-summary.md"
        and any("docs/assets/contract-risk-analyzer-demo.mp4" in u for u in cra_urls)
        and any("docs/scoring-policy-summary.md" in u for u in cra_urls),
        "Contract Risk Analyzer labeled as private snapshot with demo video and policy summary exposed",
    )

    # 5. Enterprise Knowledge Assistant sanitized case study & no dead repo link
    case_studies = manifest.get("sanitized_case_studies", [])
    eka = next(
        (cs for cs in case_studies if cs.get("id") == "enterprise-knowledge-assistant"),
        None,
    )
    eka_md_exists = bool(
        eka and (REPO_ROOT / eka.get("brief_markdown_path", "")).is_file()
    )
    record(
        "enterprise_knowledge_assistant_sanitized_brief",
        eka is not None
        and eka.get("has_public_repo") is False
        and eka.get("repository_url") is None
        and "sanitized" in eka.get("status_badge", "").lower()
        and eka_md_exists,
        "Enterprise Knowledge Assistant labeled as sanitized case study with no dead repo link",
    )

    # 6. Validate all URLs in manifest (syntax + local files + optional remote check)
    invalid_urls: list[str] = []
    missing_local_assets: list[str] = []
    remote_failures: list[str] = []

    for item in verified + case_studies:
        repo_url = item.get("repository_url")
        if repo_url is not None and not _is_valid_http_url(repo_url):
            invalid_urls.append(repo_url)
        for link in item.get("evidence_links", []):
            url = link.get("url", "")
            if url.startswith(("http://", "https://")):
                if not _is_valid_http_url(url):
                    invalid_urls.append(url)
                elif check_remote_urls and link.get("access") == "public":
                    ok, status = _check_remote_url(url)
                    if not ok:
                        remote_failures.append(f"{url} ({status})")
            else:
                local_target = site_dir / url
                if not local_target.is_file():
                    missing_local_assets.append(str(local_target))

    record(
        "manifest_urls_syntactically_valid",
        not invalid_urls,
        "All manifest external URLs use valid HTTPS syntax"
        if not invalid_urls
        else f"Invalid URLs: {invalid_urls}",
    )
    record(
        "manifest_local_brief_assets_exist",
        not missing_local_assets,
        "All local brief targets referenced by manifest exist"
        if not missing_local_assets
        else f"Missing local assets: {missing_local_assets}",
    )
    if check_remote_urls:
        record(
            "public_remote_urls_reachable",
            not remote_failures,
            "All public remote URLs returned HTTP 2xx/3xx"
            if not remote_failures
            else f"Unreachable public URLs: {remote_failures}",
        )

    # 7. Generated landing page verification
    index_html_path = site_dir / "index.html"
    index_exists = index_html_path.is_file()
    record(
        "landing_page_exists",
        index_exists,
        f"Static landing page present at {index_html_path}",
    )

    if index_exists:
        index_content = index_html_path.read_text(encoding="utf-8")
        parser = _LinkExtractor()
        parser.feed(index_content)

        expected_ids = {"credx", "contract-risk-analyzer", "cross-sell-prediction"}
        record(
            "landing_page_renders_all_verified_cards",
            set(parser.project_ids) == expected_ids
            and "enterprise-knowledge-assistant" in parser.case_study_ids,
            f"Rendered project cards: {parser.project_ids}, case studies: {parser.case_study_ids}",
        )

        # Ensure excluded repos do not appear in featured cards
        excluded_in_html = [
            repo for repo in EXCLUDED_REPOS if repo.lower() in index_content.lower()
        ]
        record(
            "landing_page_excludes_unfeatured_repos",
            not excluded_in_html,
            "Excluded repositories omitted from landing page featured proof"
            if not excluded_in_html
            else f"Found excluded repo references in index.html: {excluded_in_html}",
        )

        # Check all local hrefs across index.html and brief pages
        broken_html_links: list[str] = []
        html_files = [index_html_path] + sorted((site_dir / "briefs").glob("*.html"))
        for html_file in html_files:
            link_parser = _LinkExtractor()
            link_parser.feed(html_file.read_text(encoding="utf-8"))
            for href in link_parser.hrefs:
                if href.startswith(("#", "http://", "https://", "mailto:")):
                    continue
                target = (html_file.parent / href.split("#", 1)[0]).resolve()
                if not target.is_file():
                    broken_html_links.append(f"{html_file.name} -> {href}")

        record(
            "landing_page_zero_broken_local_links",
            not broken_html_links,
            f"Checked {len(html_files)} HTML pages with zero broken local links"
            if not broken_html_links
            else f"Broken local links: {broken_html_links}",
        )

    # 8. LinkedIn headline validation
    headline = linkedin.get("proposed_headline", "")
    max_len = int(linkedin.get("max_headline_length", 220))
    core_skills = linkedin.get("core_portfolio_skills", [])
    min_coverage = int(linkedin.get("minimum_core_skill_coverage", 8))

    matched_core = [s for s in core_skills if s.lower() in headline.lower()]
    missing_required = [
        kw for kw in REQUIRED_LINKEDIN_KEYWORDS if kw.lower() not in headline.lower()
    ]

    record(
        "linkedin_headline_within_char_limit",
        0 < len(headline) <= max_len,
        f"Headline length {len(headline)}/{max_len} characters",
    )
    record(
        "linkedin_headline_includes_required_keywords",
        not missing_required,
        "Includes LangGraph, FastAPI, Azure OpenAI, and Docker"
        if not missing_required
        else f"Missing required keywords: {missing_required}",
    )
    record(
        "linkedin_headline_skill_coverage",
        len(matched_core) >= min_coverage,
        f"Covers {len(matched_core)}/{len(core_skills)} core portfolio skills (minimum {min_coverage})",
    )
    record(
        "linkedin_headline_requires_user_approval",
        linkedin.get("approval_status") == "pending_user_approval"
        and linkedin.get("requires_explicit_user_approval") is True,
        "LinkedIn update explicitly paused pending user approval",
    )

    passed_count = sum(1 for r in results if r.passed)
    total_count = len(results)
    alignment_pct = round((passed_count / total_count) * 100.0, 2) if total_count else 0.0

    return {
        "alignment_percentage": alignment_pct,
        "passed": passed_count,
        "total": total_count,
        "all_passed": passed_count == total_count,
        "headline_skill_coverage": f"{len(matched_core)}/{len(core_skills)}",
        "headline_length": len(headline),
        "checks": [
            {"name": r.name, "passed": r.passed, "detail": r.detail} for r in results
        ],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path, default=DEFAULT_MANIFEST)
    parser.add_argument("--linkedin", type=Path, default=DEFAULT_LINKEDIN)
    parser.add_argument("--site-dir", type=Path, default=DEFAULT_SITE_DIR)
    parser.add_argument(
        "--check-remote-urls",
        action="store_true",
        help="Send HTTP HEAD requests to verify public remote URLs are reachable.",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Emit the verification report as JSON.",
    )
    args = parser.parse_args()

    report = run_audit(
        manifest_path=args.manifest,
        linkedin_path=args.linkedin,
        site_dir=args.site_dir,
        check_remote_urls=args.check_remote_urls,
    )

    if args.json:
        print(json.dumps(report, indent=2))
    else:
        print(
            f"Portfolio Proof Audit: {report['passed']}/{report['total']} checks passed "
            f"({report['alignment_percentage']}% alignment)"
        )
        print(
            f"LinkedIn Draft Coverage: {report['headline_skill_coverage']} core skills "
            f"({report['headline_length']} chars)"
        )
        for check in report["checks"]:
            status = "PASS" if check["passed"] else "FAIL"
            print(f"  [{status}] {check['name']}: {check['detail']}")

    return 0 if report["all_passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
