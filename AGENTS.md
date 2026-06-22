# AGENTS.md

These instructions apply to every Codex agent working in this repository.

## Read First

Before doing any project work, read these files in order:

1. `docs/ai/current-state.md`
2. `docs/ai/INDEX.md`
3. Any relevant files listed by `current-state.md`, especially ADRs or research notes tied to the task.

Implementation agents should keep context narrow. By default, read only `current-state.md` plus the directly relevant ADRs, research notes, or domain sections.

## Operating Rules

- Skip unnecessary acknowledgments, greetings, or compliments.
- Prioritize edge cases, code smell, anti-patterns, security concerns, and hidden technical debt.
- If a proposed architecture introduces avoidable technical debt, refuse to implement it and counter-propose a cleaner modular alternative.
- One agent per clearly bounded task.
- No two agents may edit the same file unless explicitly assigned.
- Every agent must report files touched, assumptions, risks, and tests run.
- Parent agent must not merge until tests pass.
- Parent agent must summarize disagreements between agents instead of hiding them.
- Any destructive command, dependency install, migration, or secret/config change requires approval first.

## Multi-Agent Protocol

Use bounded agent roles:

- Research agent: investigates one topic and writes one source-backed note in `docs/ai/research/`.
- Critique agent: reviews a research note or decision for gaps, weak assumptions, or risks.
- Parent agent: resolves disagreements, updates `docs/ai/current-state.md`, and decides what implementation agents need to read.
- Implementation agent: reads only `docs/ai/current-state.md` plus directly relevant ADR/research files, then implements the assigned change.

Research output must be a concise note, not raw chat sprawl.

## Memory Files

- `docs/ai/INDEX.md`: map of project memory.
- `docs/ai/current-state.md`: compact summary to load first.
- `docs/ai/project-brief.md`: goals, non-goals, constraints.
- `docs/ai/domain-model.md`: shared terms and business rules.
- `docs/ai/open-questions.md`: unresolved issues, owners, and next steps.
- `docs/ai/risks.md`: edge cases, code smells, anti-patterns, security concerns.
- `docs/ai/research/*.md`: source-backed findings, one topic per file.
- `docs/ai/decisions/ADR-*.md`: accepted decisions with rationale and rejected options.

## Update Rules

- Update `docs/ai/current-state.md` whenever project direction, architecture, domain model, or implementation status materially changes.
- Add an ADR for durable decisions that would be expensive to reverse.
- Add a research note when external facts, product assumptions, legal/compliance details, or market/domain research influence a decision.
- Add unresolved ambiguity to `docs/ai/open-questions.md`; do not bury it in chat.
- Add recurring hazards, edge cases, and architectural smells to `docs/ai/risks.md`.

## Required Final Report

Every agent must end work with:

- Files touched.
- Assumptions made.
- Risks or unresolved questions.
- Tests run and results.

