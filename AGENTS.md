# Agent Instructions

## Shared project alignment

This repository uses [`PROJECT_CONTEXT.md`](PROJECT_CONTEXT.md) as its central, evolving source of truth for project goals, architecture, data, technical specifications, and decisions. Before planning or changing project work, read it. If the task belongs to a chat with a dedicated component document, read that document too.

The master project chat is named **MASTER_CHAT**. Its working notes belong in [`MASTER_CHAT.md`](MASTER_CHAT.md). Each separate component chat should use [`COMPONENT_CHAT_TEMPLATE.md`](COMPONENT_CHAT_TEMPLATE.md) to create and maintain its own `<COMPONENT_NAME>_CHAT.md` file.

## How to work

- Work independently on the task assigned in the current chat. Do not assume another chat has completed work unless the repository shows it.
- Keep the central context and the component document aligned. Record settled cross-project decisions in `PROJECT_CONTEXT.md`; record component-specific design and implementation details in that component's chat document.
- When a decision changes, update the relevant documentation in the same work session. If a component decision affects shared architecture, data contracts, or another component, update `PROJECT_CONTEXT.md` and note the impact in the component document.
- Distinguish confirmed decisions from proposals, open questions, and assumptions. Do not silently promote a proposal to a project-wide decision.
- Preserve existing decisions unless the task explicitly changes them. Explain material changes and their rationale in the decision log.
- Keep documentation factual and incremental. The project is being built over time; use `TBD` or an open question rather than inventing missing requirements.
- Follow the development approach in `PROJECT_CONTEXT.md`: build a thin reusable foundation alongside a concrete workflow, and generalize capabilities when the example provides evidence for doing so. Do not treat illustrative use cases or proposed technologies as confirmed requirements.
- For stdio MCP servers, keep protocol traffic on stdout and diagnostics on stderr. Log the operation and safe metadata, give users actionable errors, and avoid logging credentials, full queries, document contents, or provider response bodies. Add tool descriptions that state purpose, constraints, side effects, and important host boundaries.

## Documentation responsibilities

`PROJECT_CONTEXT.md` owns the shared project picture: purpose and scope, architecture, data model and flows, interfaces, shared technology choices, cross-component constraints, and the project decision log. It is expected to grow as the project progresses.

Record concrete design and implementation choices there when they are made, including choices about strategies such as semantic chunking, their rationale, and relevant specifications. Examples in these instructions are not decisions for this project. Do not mark a design choice as selected unless the user or project work has actually confirmed it.

Each `<COMPONENT_NAME>_CHAT.md` owns the component's detailed design and implementation record: responsibility and boundaries, internal architecture, interfaces, data handling, technology choices, dependencies, failure/security/performance considerations, implementation status, and component decisions. Component chat opening sections must follow `COMPONENT_CHAT_TEMPLATE.md`, substituting only the component name. Keep the master chat's alignment section consistent with its master role and the same project links.

When asked to check the project context, read `PROJECT_CONTEXT.md` rather than relying on chat history. Treat it as the shared reference across the master and specialized chats.
