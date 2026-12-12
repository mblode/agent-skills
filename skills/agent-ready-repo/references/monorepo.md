# Can a fresh agent change one workspace safely?

Start with a file in a shared package. A fresh agent can find the owning workspace from the root and catch a break in an app it never edited. Use the repo's tools. If the full suite is fast, run it without adding a task runner or cache.

## Trace one change

In Audit, trace an existing change through these rows using logs and read-only checks. Missing proof is a gap. In Build, wire each check at its playbook step.

| Row | What to prove |
|---|---|
| 5.1, 5.2 | Follow the root instructions to the workspace manifest or build target. Find the local rules and the exact setup and check commands, including where to run them. |
| 1.4 | Compare actual imports and generated inputs with declared dependencies. Reject undeclared dependencies and imports of another workspace's internals. Name the public entry point to use instead. |
| 8.2 | Install from a clean checkout with the pinned toolchain. Where a lockfile exists, enforce it unchanged. Check what the consumer resolves: the edited workspace, not a published copy or a dependency available only at the root. |
| 4.6, 4.7 | When tests need state, seeding twice should give the same data. Parallel worktrees get independent data and ports. Refuse a missing slot rather than using a shared service. |
| 4.9 | Give local runs and CI one command that checks the changed workspace and its direct and transitive consumers. Include prerequisites such as regenerating a client before testing its callers. |

## If you skip work

- **Selection:** compare against the merge base. Include uncommitted edits and untracked files locally. Resolve old and new paths against their respective graphs so renames and deletions keep their consumers. Run the full suite on shared config or lockfile changes. Do the same for an unknown path, missing base or incomplete graph. Print the reason. An empty run cannot pass.
- **Caching:** key results on source and upstream inputs, including generated code. Include the resolved dependencies, toolchain and platform. Account for config and environment values that affect output. Change one input and check for a miss. Compare with an uncached run.

## A break only the app catches

`receipt` imports `labels`, which imports `money`. Only `receipt` checks the printed price. In Build or Apply, use a disposable fixture. In Audit, look for the equivalent test and run log.

1. Start green. Change only `money` so `5` prints as `5` instead of `5.00`. Its numeric test and the string check in `labels` still pass. The normal check must fail in `receipt`.
2. Restore the formatter and rerun to green. If targeting, an edit confined to an unrelated `clock` app should select only its checks and prerequisites.

Record the base and tested revision, command and selection reason. List the checks that ran and their results. Mark skips and cache hits separately. Fail if a required consumer has no result.

For a deployable app, match the built artifact's digest and revision to the deployment record before claiming it shipped. A live check is separate.

**Apply first:** if `receipt` stayed green because it never ran, restore full coverage before tuning selection. If it ran against stale code, fix resolution or bypass the bad cache. Repeat the failing and passing controls.
