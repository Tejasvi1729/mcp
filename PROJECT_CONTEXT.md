# Project Context

> Central, evolving source of truth for the project. Update this document as confirmed requirements and decisions emerge. Keep proposals and unresolved questions clearly marked.

## Project identity

- **Repository:** `mcp`
- **Master chat:** `MASTER_CHAT` (see [`MASTER_CHAT.md`](MASTER_CHAT.md))
- **Project status:** Initial documentation scaffold
- **Last updated:** 2026-11-30

## Purpose and goals

- **Problem this project solves:** TBD
- **Primary users:** TBD
- **Goals:** TBD
- **Out of scope:** TBD
- **Success criteria:** TBD

## Requirements

### Confirmed

- Keep shared architecture, data, technical specifications, and cross-project decisions in this document so all chats can align by reading it.

### Open requirements

- Product/domain requirements: TBD
- Functional requirements: TBD
- Non-functional requirements (latency, scale, reliability, accessibility): TBD
- Supported inputs, outputs, and integrations: TBD

## System architecture

- **Architecture overview:** TBD
- **Runtime/deployment model:** TBD
- **Components and responsibilities:** TBD
- **Trust boundaries and external services:** TBD

### Component index

| Component | Responsibility | Chat document | Status |
| --- | --- | --- | --- |
| TBD | TBD | Create `<COMPONENT_NAME>_CHAT.md` from `COMPONENT_CHAT_TEMPLATE.md` | Not started |

## Data and information flow

- **Entities and schemas:** TBD
- **Data sources and destinations:** TBD
- **Ingestion and transformation flow:** TBD
- **Storage, retention, and deletion:** TBD
- **Privacy and sensitive data handling:** TBD

### Chunking specification

Record the selected chunking strategy and its concrete specifications here if and when chunking is part of the project. Semantic chunking is an example of a design decision to document, not a decision already made for this project.

- **Strategy:** TBD
- **Input types and normalization:** TBD
- **Semantic boundary method:** TBD
- **Chunk size and limits:** TBD
- **Overlap or context carryover:** TBD
- **Metadata attached to each chunk:** TBD
- **Handling of tables, code, lists, and other structured content:** TBD
- **Fallback when semantic boundaries cannot be determined:** TBD
- **Evaluation criteria and test corpus:** TBD

## Shared interfaces and contracts

- **API/event contracts:** TBD
- **Shared schemas:** TBD
- **Error and retry conventions:** TBD
- **Versioning and compatibility:** TBD

## Technology and engineering standards

- **Languages and frameworks:** TBD
- **Infrastructure and deployment:** TBD
- **Observability:** TBD
- **Testing approach:** TBD
- **Security standards:** TBD
- **Repository conventions:** TBD

## Cross-component constraints

- TBD

## Decision log

Record decisions that affect multiple components or define shared technical direction. Component-local decisions belong in that component's chat document; promote them here when they affect shared boundaries or constraints.

| ID | Date | Decision | Rationale / impact | Status |
| --- | --- | --- | --- | --- |
| TBD | TBD | TBD | TBD | Proposed / Confirmed / Superseded |

## Open questions and risks

- **Open questions:** TBD
- **Risks and mitigations:** TBD
- **Assumptions to validate:** TBD

## Change notes

- 2026-11-30: Created the initial shared context scaffold. No product or technical design choices are asserted as decided.
