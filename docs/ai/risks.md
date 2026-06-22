# Risks

Last updated: 2026-06-22

Use this file to track edge cases, code smells, anti-patterns, security concerns, and architecture risks.

| ID | Risk | Impact | Likelihood | Status | Mitigation |
| --- | --- | --- | --- | --- | --- |
| R-0001 | Starting implementation before goals and domain rules are defined. | High | Medium | Open | Complete `project-brief.md` and `domain-model.md` first. |
| R-0002 | Allowing project context to live only in chat history. | High | Medium | Open | Keep durable context in `docs/ai/` and update `current-state.md`. |
| R-0003 | Multiple agents editing the same file without explicit coordination. | Medium | Medium | Open | Assign bounded ownership before edits. |
| R-0004 | Architecture chosen before constraints and workflows are known. | High | Medium | Open | Use ADRs only after alternatives and tradeoffs are recorded. |

## Risk Review Rules

- Add new risks as soon as they are discovered.
- Link risks to ADRs or research notes when decisions mitigate or accept them.
- Do not hide unresolved architectural disagreement; summarize it in `current-state.md`.

