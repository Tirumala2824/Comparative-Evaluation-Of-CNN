# Enterprise Knowledge Assistant — Sanitized Architecture Brief

> **Classification:** Sanitized Enterprise Architecture Brief (No Public Repository)
> **Confidentiality Notice:** This document describes high-level system architecture and engineering patterns only. No proprietary client data, confidential enterprise documents, internal endpoints, or private credentials are included.

## 1. Problem Statement

Enterprise engineering and operations teams routinely work across fragmented knowledge sources—runbooks, architecture specifications, policy manuals, and structured SQL records. Keyword search alone misses semantic intent, while ungrounded LLM prompts introduce hallucination risk and lack auditability.

The Enterprise Knowledge Assistant was designed to provide citation-grounded answers and structured workflow assistance while respecting enterprise access boundaries and audit requirements.

## 2. High-Level Architecture

```text
User Query (Authenticated Session)
    |
    v
[FastAPI Gateway & Policy Guardrails]
    |  - Request validation, rate limiting, PII/secret redaction
    v
[LangGraph Stateful Orchestrator]
    |-- Intent & Routing Node
    |-- Hybrid Retrieval Node (LangChain + Vector Index + Structured SQL)
    |-- Grounded Synthesis Node (Azure OpenAI with mandatory inline citations)
    |-- Verification / Abstention Node (Checks evidence coverage before response)
    v
[Structured Response + Source Citations + Audit Trace]
```

## 3. Core Engineering Components

| Layer | Technologies & Patterns | Responsibility |
| --- | --- | --- |
| API & Orchestration | Python, FastAPI, LangGraph, LangChain | Async API endpoints, deterministic state transitions, tool routing, retry/fallback handling |
| LLM & Retrieval | Azure OpenAI, RAG, Hybrid Search, SQL | Embedding generation, semantic + metadata-filtered retrieval, citation-bound synthesis |
| Safety & Governance | Input/output guardrails, role-scoped retrieval | Prevents cross-tenant leakage, enforces abstention when evidence is insufficient |
| Packaging & Delivery | Docker, environment-driven configuration | Reproducible container builds with zero hardcoded secrets |

## 4. Guardrails & Evaluation Approach

- **Citation Grounding:** Every factual claim is bound to retrieved document chunks; queries without supporting evidence return an explicit abstention rather than speculative output.
- **Data Isolation:** Retrieval filters execute before prompt assembly so unauthorized records never enter model context.
- **Offline Evaluation:** Retrieval recall, citation faithfulness, and latency percentiles are tracked on synthetic benchmark suites prior to release.

## 5. Verification Status

- **Public Source Code:** Not available (proprietary enterprise work; intentionally omitted from public GitHub).
- **Portfolio Representation:** Presented strictly as a sanitized architecture brief until a standalone public reference implementation exists.
