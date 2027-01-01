# agent-skills-creator sources

Provenance for the vendor-dependent claims in this skill. Maintenance only: nothing here loads during a task. Read on 2 January 2027; the vendor pages carry no dates, so recheck them before changing a number.

| Claim | Source |
|---|---|
| Codex CLI lists names and locations only from 0.176.0; listing budget; `agents/openai.yaml`; name after the task | https://learn.chatgpt.com/docs/build-skills |
| Claude Code listing budget, 1,536-character entries, least-used descriptions dropped first, compaction re-attachment | https://code.claude.com/docs/en/skills |
| Name and description limits, one-level references, evaluation first | https://platform.claude.com/docs/en/agents-and-tools/agent-skills/best-practices |
| Over-reading, over-caution, outdated brevity rules, word limits, calculations, parallel slow checks | https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/prompting-claude-opus-5-6 |
| Early stops, effort instead of "think carefully", reasoning in the response, named frontend patterns | https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/prompting-claude-opus-5-5 |
| Broad style rules removed one at a time, partial blockers, checking before substituting a result | https://developers.openai.com/api/docs/guides/latest-model |
| Trigger-evaluation numbers | https://agentskills.io/skill-creation/optimizing-descriptions |
| Script interface rules | https://agentskills.io/skill-creation/using-scripts |

## Adopted earlier

Vercel, [State of agent skills](https://vercel.com/blog/state-of-agent-skills), September 25, 2026: extends the existing author-over-adopt guidance with organization policy, ownership checks before authoring, and job portability. Its effectiveness and code-maintenance arguments inform the retention and evaluation guidance. Registry statistics are omitted because installs do not establish quality.

## Limits of the evidence

- The vendor pages are advice, mostly without published measurements. Anthropic reports that description tuning improved triggering on 5 of 6 public skills (https://claude.com/blog/improving-skill-creator-test-measure-and-refine-agent-skills, 3 March 2026) with no sample sizes.
- The GPT-6.3 guide says nothing about skills. Its prompting advice is applied here by analogy.
- Local routing run, 2 January 2027: 54 prompts over this collection's 30 skills, two runs per arm with Claude Sonnet. Names with descriptions: 54 and 54. Names and paths only: 47 and 48, mostly guardrail requests going to `codebase-architecture` instead of `agent-ready-repo`. The prompts were written by the same author as the descriptions, and Codex itself was not run.

## Rejected

- Removing assertions that pass in both arms (agentskills.io). This skill keeps contract assertions because a later edit can regress them.
- Gerund skill names (Anthropic). Existing names are published, and a task or artifact name routes as well.
