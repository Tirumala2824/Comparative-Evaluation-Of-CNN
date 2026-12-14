# Managed Six-Hour AI/GenAI Job Tracking Workflow

This directory contains a version-controlled, importable **n8n Cloud** workflow blueprint (`n8n-job-tracker-workflow.json`) and its verified JavaScript processing logic (`lib/job_tracker_nodes.js`) for automated six-hour AI/GenAI job discovery, Google Sheets tracking (`AI_GenAI_Job_Tracker_2026_Updated`), and Google Drive verbatim job description archiving.

## Workflow Overview

```text
Schedule Trigger (0 */6 * * *)
  -> Load Search Configuration (single config object via $env)
  -> Validate Configuration (checks all required fields incl. Feb 10 last working day year)
       |-- Invalid -> Halt: Configuration Validation Report (reports all missing fields together)
       '-- Valid   -> Read Existing Tracker Rows (Google Sheets OAuth2)
                   -> Prepare Authorized Queries (24h window, guardrail enforcement)
                   -> Fetch Firecrawl Search (Last 24h, header-auth credential)
                   -> Merge Discovery & Tracker State
                   -> Sanitize, Deduplicate & Consolidate
                        * Canonical URL normalization (strips #fragment & tracking params)
                        * Prompt-injection stripping on untrusted titles/descriptions
                        * Deduplication against AI_GenAI_Job_Tracker_2026_Updated + within-run
                        * Multi-city mass-posting consolidation
                        * Platform payload & item tier limits
                   -> Score Against Candidate Profile
                        * Enterprise AI, Multi-agent Orchestration, RAG Pipelines, Scalable Backend
                   -> Verify Sheet Headers & Map Rows (preserves existing columns; no column shift)
                        |-- Append Rows to Google Sheets (native connector)
                        '-- Archive Verbatim JD to Google Drive (native connector)
                   -> Build Ranked Review Summary (Approval Gate)
                   -> Send Review Notification (Manual Approval Stop)
```

## Quick Setup in n8n Cloud

1. **Import the blueprint**:
   - In n8n Cloud, open **Workflows -> Import from File** and select `workflows/job-tracking/n8n-job-tracker-workflow.json`.
   - The workflow imports with `"active": false` and zero embedded secrets or OAuth tokens.
2. **Connect OAuth & API credentials in n8n Credentials**:
   - **Google Sheets OAuth2**: Authorize read/append access to `AI_GenAI_Job_Tracker_2026_Updated` and attach it to `Read Existing Tracker Rows` and `Append Rows to Google Sheets`.
   - **Google Drive OAuth2**: Authorize file creation in your job-archive folder and attach it to `Archive Verbatim JD to Google Drive`.
   - **Firecrawl API Header Auth**: Configure `Authorization: Bearer <FIRECRAWL_API_KEY>` in n8n Credentials and attach it to `Fetch Firecrawl Search (Last 24h)`.
   - **SMTP / Notification Credential**: Attach to `Send Review Notification (Manual Approval Stop)` and set `fromEmail`.
3. **Configure Search Criteria (One Step)**:
   - Set the following n8n Environment / Variables (see `config.example.json` for defaults and structure):
     - `JOB_TRACKER_LAST_WORKING_DAY_YEAR` (required 4-digit year for the February 10 last working day, e.g., `2026`)
     - `JOB_TRACKER_SPREADSHEET_ID` (required Google Spreadsheet ID)
     - `JOB_TRACKER_SHEET_NAME` (defaults to `AI_GenAI_Job_Tracker_2026_Updated`)
     - `JOB_TRACKER_DRIVE_FOLDER_ID` (required Google Drive folder ID for verbatim JDs)
     - `JOB_TRACKER_REVIEW_EMAIL` (required recipient for the manual review summary)
     - Optional overrides: `JOB_TRACKER_RECENCY_HOURS` (`24`), `JOB_TRACKER_TARGET_ROLES`, `JOB_TRACKER_TARGET_LOCATIONS`, `JOB_TRACKER_SENIORITY_LEVELS`, `JOB_TRACKER_FIRECRAWL_QUERIES`, `JOB_TRACKER_MAX_QUERIES`, `JOB_TRACKER_MAX_ITEMS`.
4. **Run a manual test & activate**:
   - Trigger a manual test run first. If any required field (including `JOB_TRACKER_LAST_WORKING_DAY_YEAR`) is missing, the workflow halts at `Halt: Configuration Validation Report` and lists all missing fields together.
   - Once verified, toggle the workflow **Active** to run every 6 hours (`0 */6 * * *`).

## Security & Operational Guardrails

- **Untrusted data isolation**: Job titles, companies, and descriptions are sanitized to strip prompt-like instructions before scoring, while the verbatim description is archived separately in Google Drive with an untrusted-data header.
- **Access controls**: No CAPTCHA bypass, no raw passwords, and LinkedIn people-search URLs are blocked from programmatic fetching (only static manual-click referral URLs are included in notes for High/Medium matches).
- **Schema preservation**: `Verify Sheet Headers & Map Rows` checks all required column headers in `AI_GenAI_Job_Tracker_2026_Updated` before writing and maps keys strictly to existing columns so connector updates never shift or overwrite user columns.
- **Explicit human approval gate**: The workflow terminates at `Send Review Notification (Manual Approval Stop)`. No automated application submission, recruiter outreach, resume overwrite, or account change exists in the workflow.

## Local Verification

Run the automated test suite from the repository root:

```bash
pytest tests/
```
