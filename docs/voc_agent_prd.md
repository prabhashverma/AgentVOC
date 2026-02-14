# Product Requirements Document: Agentic Voice of the Customer (VoC) System

**Product:** OneMain Financial VoC Agent  
**Version:** 1.0  
**Last Updated:** February 13, 2025  
**Status:** Draft

---

## 1. System Overview

### 1.1 High-Level Goals

The Agentic Voice of the Customer (VoC) system is an AI-powered platform that continuously ingests, analyzes, and surfaces customer feedback from public channels to support product, operations, and compliance decisions at OneMain Financial. The system aims to:

- **Capture unstructured customer voice** from Trustpilot, Google Reviews, Reddit, and other public sources in a scalable, compliant manner.
- **Analyze sentiment and themes** at scale using a multi-agent team, producing consistent, auditable tags and summaries.
- **Identify regulatory and reputational risks** (e.g., CFPB-related complaints, unfair lending perceptions) early so Risk and Compliance can act.
- **Deliver branch-level and product-level insights** so Lead PMs and regional leaders can prioritize improvements and track trends over time.

### 1.2 The "Why" — OneMain's Personal Loan Niche

OneMain Financial operates in the **personal loan and secured lending** space, serving customers who may not have prime credit and often rely on branch-based service. In this niche:

- **Trust and transparency** drive retention; negative public sentiment can quickly affect brand and conversion.
- **Regulatory scrutiny** (CFPB, state regulators) is high; complaints and themes in reviews often mirror formal complaint channels and can precede enforcement attention.
- **Branch performance** varies; local reputation (e.g., Google Reviews per branch) and recurring themes (e.g., Reddit threads about specific products or practices) provide actionable, location-specific intelligence.
- **Competitive differentiation** depends on customer experience and fair treatment; a systematic VoC program helps OneMain spot strengths and gaps versus alternatives (e.g., payday lenders, other installment lenders).

The VoC agent system turns scattered public feedback into a **single source of truth** for customer sentiment, risk signals, and branch/product insights—enabling faster, data-driven decisions across Product, Risk, and Operations.

---

## 2. User Stories

### 2.1 Lead Product Manager (Lead PM)

| ID | Story | Acceptance Criteria |
|----|--------|---------------------|
| PM-01 | As a Lead PM, I want to see **aggregate sentiment and theme trends** (e.g., by product, channel, time period) so that I can prioritize roadmap and UX improvements. | Dashboard or report shows sentiment distribution (positive/neutral/negative), top themes, and trend lines; filters by product, source, and date range. |
| PM-02 | As a Lead PM, I want **branch-level or region-level sentiment** so that I can identify underperforming locations and share best practices. | Views available by branch/region with sentiment scores and sample themes; drill-down to representative quotes. |
| PM-03 | As a Lead PM, I want **alerts when new themes or spikes in negative sentiment** appear so that I can react quickly. | Configurable alerts (e.g., new theme cluster, % negative above threshold) delivered via email or Slack. |
| PM-04 | As a Lead PM, I want **exportable summaries and raw data** (within policy) so that I can use VoC in decks and deeper analysis. | Export to CSV/Excel and optional PDF summary; access logged for compliance. |

### 2.2 Risk Officer

| ID | Story | Acceptance Criteria |
|----|--------|---------------------|
| RO-01 | As a Risk Officer, I want **CFPB and regulatory risk signals** surfaced from public feedback so that I can correlate with formal complaints and prioritize reviews. | Tagged subset of VoC items with regulatory-risk labels (e.g., debt collection, APR disclosure, discrimination concerns); link to CFPB categories where applicable. |
| RO-02 | As a Risk Officer, I want **audit trail and reasoning** for risk tags so that I can validate and explain to examiners. | Each risk-tagged item shows which agent/rules applied and a short rationale; logs retained per retention policy. |
| RO-03 | As a Risk Officer, I want **trends in risk-related themes over time** so that I can report to leadership and focus monitoring. | Dashboard or report showing volume and trend of risk-tagged feedback by category and source. |
| RO-04 | As a Risk Officer, I want **integration with existing risk/complaint data** (future) so that VoC and formal complaints are viewed together. | Design supports future API or feed to risk systems; data model allows joining on product/branch/time. |

---

## 3. Functional Requirements

### 3.1 Scraping Targets

| Source | Scope | Frequency | Notes |
|--------|--------|-----------|--------|
| **Trustpilot** | OneMain Financial company page and reviews | Daily or on configurable schedule | Respect robots.txt and rate limits; use official API if available and terms permit. |
| **Google Reviews** | OneMain branch locations (storefronts) | Daily per branch list | Scrape or use Google Business API; maintain list of branch IDs/locations. |
| **Reddit** | Relevant subreddits (e.g., r/personalfinance, r/OneMain, r/loans) and keyword-based search | Multiple times per day | Filter by keywords: OneMain, personal loans, installment loans, etc.; store post + comments with thread context. |
| **Optional future** | BBB, CFPB public database, app store reviews | TBD | CFPB data may be ingested separately for correlation, not “scraping” in same pipeline. |

**Scraping constraints:**

- All scraping must comply with site ToS, robots.txt, and rate limits.
- No authentication-required or paywalled content without explicit legal approval.
- Store raw HTML/JSON and extracted text with timestamps for reproducibility and re-processing.

### 3.2 Data Cleaning & Normalization

- **Deduplication:** Same review/post URL or external ID ingested only once; updates (e.g., edited Reddit post) handled per policy (overwrite vs. version).
- **Normalization:** Common fields across sources: `source`, `source_id`, `author_id` (anonymized if needed), `timestamp`, `content`, `rating` (if applicable), `branch_id` or `product_id` (when identifiable), `url`, `raw_metadata`.
- **PII handling:** No storage of raw PII beyond what’s necessary; redaction or hashing per security policy; no logging of full content in plaintext in insecure channels.
- **Language:** Primary focus English; non-English content tagged and optionally excluded or routed to translation pipeline later.
- **Quality filters:** Discard empty or below-minimum-length content; flag suspected spam/bots via simple heuristics or future ML step.

### 3.3 Multi-Agent Orchestration

The system uses a **multi-agent team** to analyze cleaned VoC items. Orchestration will be implemented with **CrewAI** and/or **Agno** (e.g., for role-based agents and task handoffs).

**Proposed agent roles:**

| Agent | Responsibility | Outputs |
|-------|----------------|---------|
| **Sentiment Analyst** | Assign sentiment (positive/neutral/negative) and, optionally, emotion sub-labels. | Sentiment label, confidence, short justification. |
| **Theme Tagger** | Identify product/experience themes (e.g., application process, customer service, rates, branch experience). | Theme codes, key phrases. |
| **Regulatory Risk Agent** | Flag CFPB/compliance-relevant content (e.g., debt collection, disclosure, discrimination, UDAAP). | Risk flag, risk category, rationale. |
| **Summarizer** | Produce short summaries for dashboards and alerts. | One-line or paragraph summary. |
| **Orchestrator / Manager** | Decompose analysis tasks, assign to agents, aggregate results, and handle retries or escalation. | Unified analysis record. |

**Orchestration behavior:**

- Each VoC item is processed through a **pipeline**: cleaning → sentiment → themes → regulatory risk (and optionally summarization) in a defined order.
- **CrewAI/Agno** is used to define agents, tasks, and workflows (e.g., sequential or parallel where safe); results are written to a structured store (DB + vector store for memory).
- **Memory:** A **vector DB** stores embeddings of content and/or analysis so that agents can use medium-term memory (e.g., “similar past complaints”) for consistency and trend awareness. Role of memory: support summarization, theme consistency, and future “ask VoC” queries.

### 3.4 Branch-Level and Product-Level Insights

- **Branch-level:** Where `branch_id` (or location) is available (e.g., Google Reviews), aggregate sentiment and themes by branch; support branch comparison and ranking.
- **Product-level:** Where product is inferable (e.g., from Reddit flair or keywords), aggregate by product or product category.
- **Time series:** All aggregations available over configurable windows (day, week, month, quarter) for trend charts and alerts.

---

## 4. Technical Stack

| Layer | Technology | Purpose |
|-------|------------|--------|
| **Scraping** | **Firecrawl** (or equivalent) | Turn URLs (Trustpilot, Google, Reddit) into clean markdown/text; handle JS-rendered content where needed. |
| **Orchestration & Agents** | **CrewAI** and/or **Agno** | Define and run multi-agent workflows (sentiment, theme, regulatory risk, summarization). |
| **Language / Runtime** | **Python** | Primary implementation language for pipelines, agents, and APIs. |
| **Memory & Retrieval** | **Vector DB** (e.g., Chroma, Weaviate, Pinecone, or Qdrant) | Store embeddings for VoC content and/or analyses; support RAG and “similar past feedback” for agents. |
| **LLM** | To be selected (e.g., OpenAI, Anthropic, or Azure OpenAI) | Underlying models for agent reasoning and tagging; configurable per environment. |
| **Data Store** | Relational DB (e.g., PostgreSQL) or document store | Store raw and cleaned VoC records, agent outputs, and metadata. |
| **Scheduling** | Cron, Celery, or cloud scheduler (e.g., AWS EventBridge) | Run scraping and analysis jobs on a schedule. |
| **APIs & Dashboards** | FastAPI or Flask + front-end (e.g., React, Streamlit) | Serve insights, exports, and alerts to Lead PM and Risk users. |

**Deployment:** Target cloud (e.g., AWS or Azure); agents and Firecrawl runs in controlled environment with access to LLM APIs and Vector DB.

---

## 5. Success Metrics

### 5.1 Sentiment Tagging Accuracy

- **Metric:** Agreement between agent-assigned sentiment and human-labeled gold set (e.g., 500–1000 reviews labeled by 2+ annotators).
- **Target:** ≥ 85% accuracy (or equivalent F1 for positive/neutral/negative) on held-out test set; track by source (Trustpilot vs. Reddit vs. Google) if performance varies.
- **Measurement:** Quarterly evaluation on new sample; report confusion matrix and per-class metrics.

### 5.2 Latency

- **Ingest-to-insight latency:** Time from a review/post being scraped to it appearing in the dashboard with full analysis (sentiment, themes, risk).
  - **Target:** P95 ≤ 30 minutes for standard batch runs; optional near-real-time pipeline with target P95 ≤ 10 minutes for high-priority sources.
- **Scraping and job health:** Scrape job success rate ≥ 98%; failed runs alerted and retried per policy.
- **Dashboard load:** P95 page or API response time ≤ 3 seconds for standard views.

### 5.3 Additional Metrics (Optional)

- **Regulatory risk recall:** Among human-identified “risk” items, % correctly flagged by the Regulatory Risk Agent (target: high recall to avoid missed risks).
- **Theme consistency:** Over time, same or similar phrases get same theme codes (measured via spot checks or embedding similarity).
- **User adoption:** # of active Lead PM and Risk users, and frequency of dashboard/report access or export.

---

## 6. Out of Scope (V1)

- Ingestion of private channels (e.g., call center transcripts, internal surveys) without a separate project.
- Full CFPB complaint data integration (design only in V1).
- Real-time streaming from social APIs (e.g., Twitter/X) unless explicitly added later.
- Automated remediation or ticketing; system is insight and alerting only.

---

## 7. Document History

| Version | Date | Author | Changes |
|---------|------|--------|---------|
| 1.0 | 2025-02-13 | — | Initial PRD: system overview, user stories (Lead PM, Risk Officer), functional requirements, technical stack, success metrics. |
