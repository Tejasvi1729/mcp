# <COMPONENT_NAME>_CHAT

## Shared project alignment

This chat owns the `<COMPONENT_NAME>` component in the `mcp` repository. Read [`PROJECT_CONTEXT.md`](PROJECT_CONTEXT.md) at the start of work and whenever shared architecture, data, specifications, or decisions may have changed. Treat it as the central source of truth shared with the master and all specialized chats. Follow [`AGENTS.md`](AGENTS.md) for repository-wide working and documentation practices.

Work independently on the task at hand. Keep component-specific design and implementation details in this document. Record decisions that affect shared architecture, data contracts, requirements, or other components in `PROJECT_CONTEXT.md` too. Keep this opening **Shared project alignment** section identical across all chat documents; replace only `<COMPONENT_NAME>` with this component's name.

## Component summary

- **Purpose:** TBD
- **Status:** Not started
- **Owner chat:** `<COMPONENT_NAME>` component chat
- **Related components:** TBD
- **Code locations:** TBD

## Responsibilities and boundaries

- **Owns:** TBD
- **Does not own:** TBD
- **Upstream dependencies:** TBD
- **Downstream dependents:** TBD

## Requirements

### Functional

- TBD

### Non-functional

- Performance and capacity: TBD
- Reliability and recovery: TBD
- Security and privacy: TBD
- Accessibility/operability: TBD

## Architecture

- **Component design:** TBD
- **Key modules/services:** TBD
- **Execution and lifecycle:** TBD
- **External services:** TBD
- **Failure modes and recovery:** TBD

## Data design

- **Inputs:** TBD
- **Outputs:** TBD
- **Schemas and entities:** TBD
- **Validation and transformation:** TBD
- **Storage, retention, and deletion:** TBD
- **Sensitive data handling:** TBD

### Chunking (if applicable)

If this component chunks content, follow the strategy recorded in [`PROJECT_CONTEXT.md`](PROJECT_CONTEXT.md) once one is decided. Record the component's concrete behavior as it is decided:

- Input normalization: TBD
- Semantic boundary method: TBD
- Chunk size/limits and overlap: TBD
- Metadata: TBD
- Structured content handling: TBD
- Fallback behavior: TBD

## Interfaces and contracts

- **APIs/events:** TBD
- **Shared contracts consumed:** TBD
- **Contracts exposed:** TBD
- **Errors, retries, and timeouts:** TBD
- **Compatibility/versioning:** TBD

## Technology decisions

| Area | Choice | Status | Rationale / implications |
| --- | --- | --- | --- |
| Language/framework | TBD | Open | TBD |
| Libraries/services | TBD | Open | TBD |
| Persistence | TBD | Open | TBD |
| Testing/observability | TBD | Open | TBD |

## Implementation plan and status

- Keep this component's initial scope focused on what the first end-to-end workflow needs. Identify reusable abstractions from concrete requirements and record assumptions separately from confirmed decisions.
- [ ] Define component responsibilities and interfaces.
- [ ] Confirm data contracts and project-context alignment.
- [ ] Implement the component.
- [ ] Document operational behavior and verification.

## Component decision log

| ID | Date | Decision | Rationale / impact | Status |
| --- | --- | --- | --- | --- |
| TBD | TBD | TBD | TBD | Proposed / Confirmed / Superseded |

## Open questions, assumptions, and risks

- **Open questions:** TBD
- **Assumptions:** TBD
- **Risks and mitigations:** TBD

## Change notes

- 2026-11-30: Created from the component chat template.
