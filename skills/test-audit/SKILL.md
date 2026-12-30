---
name: test-audit
description: "Decide whether a new or changed test earns its place, review a diff for coverage gaps, or audit a suite for duplicate or implementation-coupled tests. Use test-quality to strengthen assertions in tests worth keeping."
---

# Test Audit

> Adapted from the OpenClaw Foundation's [test-audit skill](https://github.com/openclaw/openclaw/tree/80930af448ebabc84174146b56bc106d37fab3b4/.agents/skills/test-audit) (`80930af`).
> Selected updates from [test-audit](https://github.com/openclaw/openclaw/tree/bf3646103f7c3ad96ff3ecadb7c6b794c3e8eb6d/.agents/skills/test-audit) and [openclaw-testing](https://github.com/openclaw/openclaw/blob/bf3646103f7c3ad96ff3ecadb7c6b794c3e8eb6d/.agents/skills/openclaw-testing/SKILL.md) (`bf36461`), adapted for other repositories.
> Copyright (c) 2026 OpenClaw Foundation. [MIT license](LICENSE).

Audits are read-only unless the user authorizes edits. Report findings with
evidence. Measure success by the regressions the suite can catch.

- **New or changed tests** — apply the gate below. Use [test-quality](../test-quality/SKILL.md) for assertion design once the test earns its place.
- **Focused audit** — follow the [audit workflow](references/audit.md) for discovery, retention decisions, validation and handoff.
- **Whole subsystem** — start with [CAMPAIGN.md](CAMPAIGN.md) and apply the audit workflow to each area.

## Authoring gate

Answer these four questions before adding or changing a test. Resolve missing
answers before proceeding.

1. What observable behavior, invariant, or independent contract does it protect?
2. What credible regression makes it fail?
3. Why does existing coverage not already catch that failure? Each contract has
   one primary test owner at the strongest boundary; another layer needs its
   own distinct risk, such as a transport or lifecycle failure the owner cannot
   reach. Prefer extending a table-driven case or shared fixture over a
   near-duplicate test; consolidate duplicated setup in the same change.
4. Does it need a production seam (export, flag, wrapper, injection hook) that no
   production caller needs? If yes, move the test to the real boundary instead.

Check the test name and negative controls. Reject circular expectations,
mocks that supply the answer, and assertions that break on harmless refactors.
Check suspicious cases against the [examples](references/audit.md#junk-patterns)
and [independent contracts](references/audit.md#retention-bar).

## Regression selection

For a fix, first look for an existing test that fails on the original defect
and passes after the repair. Otherwise add the cheapest case that does.
Check that the failure comes from the defect itself. If the original baseline
is unavailable, report why and distinguish verified results from assumptions.

For user-visible changes, exercise the affected flow and recovery with the
same inputs when feasible. Apply the gate before turning a demonstration
into a permanent test. If a helper passes while its caller fails, cover the caller.
