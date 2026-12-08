# Org rules template

Write this to the organization Drive `AGENTS.md`. Fill every `<...>` with the team's own values, and delete any line the team doesn't want. Keep it under 40 lines: it loads into every thread.

```markdown
# <Company> organization rules

## The repository comes first
- Before writing or following a Captain rule, read the repository's AGENTS.md and skills. When a Captain rule disagrees with the repo, the repo wins; fix the Captain rule.
- Planned work starts as a written plan or spec in the repository. A quick fix ships with a test.

## Production
- A Captain or thread never writes production data, runs a migration, or changes a provider setting (hosting, database, sign-in, DNS) directly. The change goes through a pull request, or a card that a named person approves first. Reading production to find a bug is fine.
- Never merge without the word of the person who asked for the work, on that specific pull request.
- Never say a fix is live until you have checked it in production.

## Writing to people
- Lead with the outcome in one sentence. Then at most three short lines: what was wrong, what changed, what the reader does next.
- Plain English. Leave out file paths and PR numbers unless someone asks.
- One question at a time, and only when blocked. Every decision is one card with a recommended option.
- Say nothing when nothing changed.

## Machines
- Coding threads: medium machines. Captains, triage and read-only checks: small. Read-only subagents share a machine.
- Archive a thread when its work is done and no open pull request needs it.

## Where things live
- Slack and <issue tracker> are for people. Capy threads and Capy issues are for agents.
- Secrets live in Capy environment variables, never in Drive, prompts or the repository.
```
