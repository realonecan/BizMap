# AI Project Memory Index

This directory stores durable project context for Codex agents.

## Start Here

- `current-state.md`: compact summary every agent reads first.
- `project-brief.md`: goals, non-goals, constraints, and success criteria.
- `domain-model.md`: shared terminology, entities, workflows, and business rules.

## Working Memory

- `open-questions.md`: unresolved questions with owners and next actions.
- `risks.md`: known edge cases, code smells, anti-patterns, security concerns, and operational risks.

## Research

Use `research/` for source-backed findings.

Expected format:

- One topic per file.
- Prefer filenames like `YYYY-MM-DD-topic-name.md`.
- Include sources, assumptions, findings, implications, and open gaps.
- Do not paste raw chat transcripts.

## Decisions

Use `decisions/` for Architecture Decision Records.

Expected format:

- Filenames: `ADR-0001-short-title.md`, `ADR-0002-short-title.md`, etc.
- Include status, context, decision, rationale, rejected options, consequences, and review date if useful.

## Agent Workflow

1. Read `current-state.md`.
2. Check this index for relevant supporting files.
3. Read only the files relevant to the bounded task.
4. Write results back to the appropriate memory file.
5. Update `current-state.md` when the project state changes.

