---
name: human-approval
description: When to ask a human for a decision or information and when not to. Covers approving remote web domains, resolving an ambiguous company identity, and management questions. Use before ingesting or downloading any remote source and whenever you consider asking the user something.
---

# Human Approval and Questions

## When to ask
1. **Remote web domain.** Before ingesting or downloading from a remote URL (including a reference report or a picture), call `request_human_decision` with `decision_key="domain_<host>"` and `approve_domain="<host>"`. With `--auto-approve` the run does not pause. Local files never need approval.
2. **Missing company information** that only the company has: `request_management_input` (see `cold-start-company`), batched and specific.
3. **Ambiguous identity.** If the name matches several entities, ask once with `request_human_decision` (`approve_names` / `exclude_names`).

## Do not ask
- Routine confirmations ("Should I draft Chapter 3?", "Should I build the ledger?"). Work autonomously.
- Formatting or style approvals. Follow professional corporate standards.
- A decision already made. `request_human_decision` returns the stored decision for a key that was already decided.
- Information you can find in authorised public sources.

## Persistence
Decisions are saved in `approvals.json` and `run_manifest.json` in the run folder. Agent progress is saved in `checkpoints.sqlite`. On resume, saved decisions and answers are reloaded, so do not repeat questions.