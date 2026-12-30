# Audit workflow

Adapted from [OpenClaw test-audit](https://github.com/openclaw/openclaw/blob/bf3646103f7c3ad96ff3ecadb7c6b794c3e8eb6d/.agents/skills/test-audit/references/audit.md).
Copyright (c) 2026 OpenClaw Foundation. [MIT license](../LICENSE).

Report findings only unless edits are authorized. For new or replacement
tests, use the [authoring gate](../SKILL.md#authoring-gate).

## Junk patterns

The shared checklist for both modes: the authoring gate rejects a new test that
matches one, and audits hunt for existing tests that do.

- assertion-free coverage probes;
- self-comparisons and identity copiers;
- copied fixtures, inventories, manifests, or export lists;
- exact source, import, or string greps;
- private predicate or call-shape tests duplicated at real boundaries;
- duplicate invocations of the same contract;
- provider-local replays of shared helpers;
- tests whose only purpose is preserving test-only exports, globals, or wrappers;
- dead production code whose only callers are tests;
- expected values produced by the helper or renderer under test;
- mocks that implement the asserted behavior, or one identical mock standing in
  for different APIs;
- fixtures that supply the receipt, admission, or callback ordering the owner
  should produce, or persistence asserted against a store the path never writes;
- capability tests that restate declared flags instead of exercising the
  delivery or acknowledgement the flag promises;
- negative controls that pass for an unrelated reason, such as a denial from a
  different guard or a rejection the production path never reaches;
- names or fixtures that promise more than the input exercises, such as a
  "retires the window" test asserting the window was not cleared.

## Value bar

Tests justify their maintenance cost by protecting behavior, a credible
regression, or an independently meaningful contract. In an audit, an existing
test that must change for behavior-preserving source reorganization is suspect,
not automatically deletable; the authoring gate still rejects new ones.

Before judging a candidate, read the complete test and production owner, its
entry point, callers, callees, sibling implementations, overlapping tests, CI
routing, and relevant history. Read root and scoped `CLAUDE.md`/`AGENTS.md`
files first.
When the test claims dependency-backed behavior, inspect the dependency source
or types directly.

## Discovery

Keep discovery read-only and report evidence before editing. For broad scope,
run parallel discovery lanes when available:

- one lane per production owner area (core modules, packages, plugins);
- UI, apps, scripts, and tooling;
- a cross-cutting pattern sweep.

Outside campaign mode, prefer a few high-confidence candidates over a large
speculative inventory. Hunt for the [junk patterns](#junk-patterns).

## Retention bar

Keep a test when it independently enforces a public API, SDK, protocol,
config, migration, storage, security, platform, default, output-byte, generated
cross-language, package, release, or architecture contract. Also keep:

- call ordering when order is observable behavior;
- regressions with a credible failure mode;
- source inspection when it is the cheapest independent guard: it fails when
  the contract changes (the user-facing key, byte, or path) and survives an
  identifier-only refactor;
- a retained test that fails on the baseline: treat it as a possible product
  bug, reproduce it, and repair the owner rather than deleting it.

Static or slow is not a deletion reason. A test that resembles implementation
may still be the independent contract; prove otherwise before removing it.

## Candidate evidence

Record every field below before editing. A missing field means the candidate is
not ready for deletion:

- exact test name and location;
- what failure it can actually detect;
- non-test callers of the covered production or support seam;
- stronger remaining owner-boundary proof, or why no proof is needed;
- relevant history and the reason the test or seam exists;
- production or test-support deletion unlocked;
- risk and the focused validation command.

## Edit shape

Choose one coherent owner-boundary batch. Delete obsolete test-only exports,
globals, wrappers, and dead production paths instead of preserving aliases.
Move retained regressions to their canonical owners. Consolidate repeated
package or dependency assertions into one generic contract.

Prefer net-negative production LOC. Do not add replacement tests that restate
the same implementation, and do not convert uncertain candidates into cleanup
to increase deletion counts.

## Validation

Never edit source or tests while a test watcher is running in the checkout;
it races your edits and reports stale results.

Find the gates first: `Makefile` targets, CI workflow steps, and package
scripts. Use the repo's own commands, never a guessed runner.

1. Run the smallest owner and sibling tests with the repo's test command,
   filtered to the changed paths.
2. For removed source greps or plan assertions, run the executable script or
   dry-run that owns the real contract.
3. Run targeted formatting, then `git diff --check`.
4. Run the full gate CI would run for these paths (tests, lint, type check).
5. After removals, check for orphaned dependencies, support files and exports.
   Use the repository's dependency and unused-code checks where available.
   Otherwise trace references, including dynamic registration and CI consumers.
   Verify each finding before removing anything and report any gaps.
6. Inspect `git diff --numstat` and separate production and tooling changes
   from tests and test support.

Reuse existing timings. Measure expensive new setup, suspected slowdowns or
claimed speedups under comparable conditions. Distinguish individual test
duration, elapsed suite time and CI job time.

## Landing and continuation

Commit, push, open a PR, or land only when authorized. Land one coherent PR
at a time; after landing, refresh from current `main` and rerun
read-only discovery for the next high-confidence batch.

## Handoff

Report:

- root cause and removed low-value categories;
- production owner simplifications;
- retained false positives and why they remain valuable;
- checks run, missing evidence and any measured cost changes;
- production versus test LOC;
- PR and merge state;
- named follow-ups.
