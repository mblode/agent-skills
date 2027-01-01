# agent-ready-repo sources

Provenance for `skills/agent-ready-repo` (named `agent-friendly` until November 2026). Never loads during a task.

- Lauren Tan, talk and interview on agent factories (2026), and [pstack](https://github.com/cursor/plugins/tree/main/pstack) (MIT, © 2026 Lauren Tan): the principle "encode lessons in structure", files over registries, one writer per value, no history comments, and verification skills. The catalogue restates the ideas in its own words; no pstack file is vendored.
- Bend, [`LAWS.bend`](https://bend-lang.com): laws as an instruction file backed by proof, behind `references/laws.md`.
- Boris Cherny on using Lean and TLA+ to find race conditions: the TLA+ and Lean rows in `references/laws.md`.
- A private production monorepo of several dozen client apps, written mostly by coding agents (read November 2026): every step in `references/build-playbook.md`, the anonymised incidents in it and in `references/doctrine.md`, and the audit rows marked with a playbook step. Client names, hosts, people, credential names and open security findings were left out on purpose.

## 2027-01 Harden mode moved here

`codebase-architecture` had a Harden mode and six guardrail references that this skill only indexed, so "harden the repo" and "make this repo agent-friendly" loaded different skills for one job. The mode, its references and its evals live here now; `codebase-architecture` keeps Design and Deepen.

Ablation notes that came with it. Cutting either of these has been observed to regress a scenario:

- "Never hand-roll a baseline" in `references/enforcement-ladder.md` (the 400-file size-limit eval). The model reaches for a baseline script unprompted, so this stays an absolute.
- "Exits 0 without `--threshold`" in `references/guardrail-tooling.md` (the jscpd evals). Without it the model adds a bare `jscpd` step and reports the gate as wired.
