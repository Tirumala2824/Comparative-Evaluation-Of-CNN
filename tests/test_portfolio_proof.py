"""Tests for the curated portfolio proof manifest, landing page, and audit script."""

from __future__ import annotations

import copy
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PORTFOLIO_SCRIPTS = ROOT / "portfolio" / "scripts"
if str(PORTFOLIO_SCRIPTS) not in sys.path:
    sys.path.insert(0, str(PORTFOLIO_SCRIPTS))

import generate_landing_page  # noqa: E402
import verify_proof_manifest  # noqa: E402


def test_proof_audit_reports_100_percent_alignment():
    report = verify_proof_manifest.run_audit()
    assert report["all_passed"], f"Failed checks: {[c for c in report['checks'] if not c['passed']]}"
    assert report["alignment_percentage"] == 100.0
    assert report["headline_length"] <= 220


def test_generator_is_deterministic(tmp_path: Path):
    out_a = tmp_path / "site_a"
    out_b = tmp_path / "site_b"
    generate_landing_page.generate_site(out_dir=out_a)
    generate_landing_page.generate_site(out_dir=out_b)

    for rel in (
        "index.html",
        "styles.css",
        "briefs/enterprise-knowledge-assistant.html",
        "briefs/contract-risk-analyzer-policy-summary.html",
    ):
        assert (out_a / rel).read_text(encoding="utf-8") == (out_b / rel).read_text(
            encoding="utf-8"
        )


def test_audit_rejects_excluded_repo_in_featured_slots(tmp_path: Path):
    manifest = json.loads((ROOT / "portfolio" / "proof-manifest.json").read_text(encoding="utf-8"))
    mutated = copy.deepcopy(manifest)
    mutated["verified_repositories"].append(
        {
            "id": "align-paypal",
            "name": "ALIGN",
            "repository": "Tirumala2824/align-paypal",
            "repository_url": "https://github.com/Tirumala2824/align-paypal",
            "visibility": "public",
            "status_badge": "Public",
            "status_disclosure": "Scaffold",
            "problem": "Escrow",
            "architecture": "Scaffold",
            "stack": ["FastAPI"],
            "evidence_links": [],
        }
    )
    manifest_path = tmp_path / "proof-manifest.json"
    manifest_path.write_text(json.dumps(mutated), encoding="utf-8")

    report = verify_proof_manifest.run_audit(manifest_path=manifest_path)
    failed = {c["name"] for c in report["checks"] if not c["passed"]}
    assert "verified_repositories_exact_match" in failed
    assert "excluded_repositories_not_featured" in failed


def test_audit_rejects_dead_repo_link_on_enterprise_knowledge_assistant(tmp_path: Path):
    manifest = json.loads((ROOT / "portfolio" / "proof-manifest.json").read_text(encoding="utf-8"))
    mutated = copy.deepcopy(manifest)
    mutated["sanitized_case_studies"][0]["repository_url"] = (
        "https://github.com/Tirumala2824/enterprise-knowledge-assistant"
    )
    manifest_path = tmp_path / "proof-manifest.json"
    manifest_path.write_text(json.dumps(mutated), encoding="utf-8")

    report = verify_proof_manifest.run_audit(manifest_path=manifest_path)
    failed = {c["name"] for c in report["checks"] if not c["passed"]}
    assert "enterprise_knowledge_assistant_sanitized_brief" in failed


def test_audit_rejects_incomplete_or_overlong_linkedin_headline(tmp_path: Path):
    linkedin = json.loads(
        (ROOT / "portfolio" / "linkedin-positioning.json").read_text(encoding="utf-8")
    )
    mutated = copy.deepcopy(linkedin)
    mutated["proposed_headline"] = "AI Engineer | Python | " + ("x" * 210)
    linkedin_path = tmp_path / "linkedin-positioning.json"
    linkedin_path.write_text(json.dumps(mutated), encoding="utf-8")

    report = verify_proof_manifest.run_audit(linkedin_path=linkedin_path)
    failed = {c["name"] for c in report["checks"] if not c["passed"]}
    assert "linkedin_headline_within_char_limit" in failed
    assert "linkedin_headline_includes_required_keywords" in failed
    assert "linkedin_headline_skill_coverage" in failed
