# Contract Risk Analyzer — Sanitized Scoring Policy Summary

> **Repository Status:** Private Engineering Snapshot (`Tirumala2824/contract-risk-analyzer`, `README.md:L8`)
> **Disclaimer:** This summary is derived from `docs/scoring-policy-summary.md` in the private snapshot repository for recruiter architecture review. The system does not provide legal advice and is not a production certification.

## 1. Snapshot Artifacts

- **Policy Summary Source:** `docs/scoring-policy-summary.md` (in private snapshot `Tirumala2824/contract-risk-analyzer`)
- **Sanitized Walkthrough Video:** `docs/assets/contract-risk-analyzer-demo.mp4` (in private snapshot `Tirumala2824/contract-risk-analyzer`; available during technical review or via authorized repository access)
- **Confidentiality Boundary:** Confidential contract samples are excluded from the repository; runtime uploads are ignored by Git, and environment templates contain only blank placeholders.

## 2. Six Independent Risk Domains

Each uploaded contract (PDF, DOCX, or XLSX) is evaluated independently across six categories on a **0–100** risk scale (higher values indicate greater risk):

| Code | Category |
| --- | --- |
| A | Legal |
| B | Compliance |
| C | Financial |
| D | Operational |
| E | Security |
| F | Fraud |

## 3. Four-Judge Consensus Model

Each category calculates deterministic sub-risks and combines four independent judges:

| Judge | Weight | Role |
| --- | --- | --- |
| Rule | `0.30` | Deterministic rule-based assessment |
| Template | `0.30` | Comparison against a reference standard/template |
| Bayesian | `0.25` | Probabilistic / Bayesian assessment |
| LLM | `0.15` | Azure OpenAI / language-model assessment |

```text
Final Score = 0.30 x Rule + 0.30 x Template + 0.25 x Bayesian + 0.15 x LLM
```

Confidence is derived from the spread between the highest and lowest judge scores; high inter-judge disagreement reduces confidence and triggers human escalation.

## 4. Risk Bands & Contract Rollup

| Score Band | Risk Level | Operational Routing |
| --- | --- | --- |
| `0-20` | Low | Limited identified risk; eligible for auto-approval with audit logging |
| `21-40` | Medium | Manageable risk requiring normal controls |
| `41-60` | High | Senior legal review routing (`PENDING REVIEW`) |
| `61-80` | Very High | Escalation and human review expected |
| `81-100` | Critical | Mandatory human review (`BLOCKED`) |

Overall contract state rolls up conservatively:
- Any mandatory-review category produces `BLOCKED`.
- Otherwise, any senior-review category produces `PENDING REVIEW`.
- Otherwise, the contract is `AUTO-APPROVED` while retaining full audit records (sub-risk inputs, all four judge scores, final scores, confidence values, actions, timestamps, and model versions) in MongoDB.
