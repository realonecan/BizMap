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

## Ownership Gate Before Edits

Before editing any file, the active agent must classify the work:

1. Parent-owned shared memory: `current-state.md`, `INDEX.md`, `open-questions.md`, `risks.md`, ADRs, and process docs.
2. Owner-owned source/domain output: source inventories, source contracts, owner plans, parser contracts, QA notes, research notes, or data-specific decisions.
3. Implementation-owned code or generated artifacts.

Hard rules:

- Parent agents must not create or edit owner-owned source/domain outputs directly.
- Parent agents may update shared memory only after an owner report is complete, or when the user explicitly assigns the parent agent that shared-memory/process task.
- If a task belongs to a source/data owner, spawn or assign that owner first. Do not write a parent draft and ask for critique afterward.
- If the needed owner is unavailable, stop and ask for direction instead of doing the owner work inside the parent context.
- Owner-agent critique after a parent-created draft does not satisfy the protocol unless the owner explicitly accepts or rewrites the output and the parent records that process issue.
- If the parent accidentally starts owner-owned work, stop immediately, disclose the mistake, and do not continue to the next phase until the user decides whether to discard, keep as draft, or route it through an owner.

## Multi-Agent Protocol

Use bounded agent roles:

- Research agent: investigates one topic and writes one source-backed note in `docs/ai/research/`.
- Critique agent: reviews a research note or decision for gaps, weak assumptions, or risks.
- Parent agent: coordinates ownership, resolves disagreements, updates shared memory, and decides what implementation agents need to read. Parent does not write source-owner outputs.
- Implementation agent: reads only `docs/ai/current-state.md` plus directly relevant ADR/research files, then implements the assigned change.

Research output must be a concise note, not raw chat sprawl.

Owner/source output flow:

1. Parent defines a bounded task and assigned owner.
2. Owner produces or edits the owner-owned note/contract.
3. Optional critique agent reviews it.
4. Parent summarizes disagreements and updates shared memory.
5. Parent may move to the next phase only after this handoff is recorded.

## Parallel Agent Discipline

- Use parallel agents when independent bounded tasks can materially reduce wall-clock time or catch different risks.
- Do not impose an artificial one-agent-at-a-time limit when tasks are independent, read-only, or have disjoint write scopes.
- Parallel tasks must have explicit ownership, expected output, allowed files, forbidden files, and commit authority.
- No two parallel agents may edit the same file unless the user explicitly assigns a shared-file workflow.
- Research and parser-validation work may run in parallel when one agent writes a research note and another writes a source/parser validation note.
- Do not spawn broad or overlapping agents just because parallelism is available. If tasks overlap, split them more cleanly or run them sequentially.
- Parent must integrate parallel outputs by reviewing disagreements, running checks, and committing accepted changes in scoped commits.

Delegated-agent hard limits:

- Delegated agents must not commit unless their assignment explicitly grants commit authority.
- Delegated agents must not spawn other agents, create Codex threads, or delegate further unless their assignment explicitly grants delegation authority.
- If a delegated agent needs a new agent, a commit, or a wider scope, it must stop and report that need to the parent.
- Parent must record and review any delegated-agent scope violation before accepting the output.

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

## Commit Discipline

- After any bounded file edit, run the relevant checks, then commit the completed change before starting a new phase or unrelated task.
- Do not leave successful docs/process/source-contract changes uncommitted unless the user explicitly says not to commit.
- Do not commit if checks fail, if the work is incomplete, or if the change includes unresolved accidental edits.
- For delegated agents, the parent must review the returned files, run checks, then stage and commit the accepted changes promptly.
- Keep commits scoped: one coherent phase/process/source-owner change per commit.

## Next-Step Discipline

- Parent agents should end completed work by proposing the logical next step for the project.
- The proposed next step must respect ownership boundaries. If it belongs to a source/data owner, say which owner should handle it instead of doing the work directly.
- Do not propose a broad roadmap when a narrow next action is enough.
- Subagents should propose a next step only when it is useful for their handoff. If their task is purely critique, verification, or a narrow bounded patch, they may omit next-step recommendations or say that the parent should decide.

## Required Final Report

Every agent must end work with:

- Files touched.
- Assumptions made.
- Risks or unresolved questions.
- Tests run and results.
- Logical next step, when useful and appropriate to the agent role.
