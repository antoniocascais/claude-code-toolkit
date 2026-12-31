---
name: skill-forge
description: Creates, updates and validates reusable Agent Skills for Codex, Claude Code and Mistral Vibe. Use for skill design, invocation policy, portability reviews and packaging scripts or references.
license: AGPL-3.0-only
metadata:
  author: Antonio Cascais
  source: https://github.com/antoniocascais/claude-code-toolkit
---

# Skill Forge

Build one shared workflow by default. Keep provider-specific behavior explicit
when the task depends on a particular runtime, data format or tool.

## Establish the contract

- Identify a realistic request, the expected result and a nearby request that
  belongs to another skill. Check existing skills for overlap before creating one.
- Use the user's request and repository conventions to infer the destination,
  inputs and desired invocation mode. Ask only about material ambiguity.
- Separate permission to load instructions from permission to perform an action.
  Describe what can run unattended, what needs approval and where to stop.
- Preserve existing invocation choices, attribution, hooks and user changes
  when revising a skill. Flag incompatible requirements before changing behavior.

## Choose a source

In this toolkit, work in `skills/<name>/`. If setup renders a private
`SKILL.md`, edit the tracked `SKILL.md.example` and preserve its placeholders.
Check how the target install discovers the skill before adding copies or links.
Elsewhere, use the requested project's existing skill root.

Use [the field and runtime reference](references/spec-reference.md) for
discovery paths, frontmatter rules, explicit invocation and tool permissions.
For shared manual-only skills, pair `disable-model-invocation: true` with
`policy.allow_implicit_invocation: false` in `agents/openai.yaml`.

## Write the entry point

Start with the smallest useful interface. For example,

```markdown
---
name: compare-rollout-plans
description: Compares two proposed rollout plans for blast radius and rollback gaps. Use for planning before deployment.
---

# Compare rollout plans

Identify the first irreversible step in each plan and the evidence needed
to roll back safely. Report affected services, missing signals and the
smallest change that would make recovery testable. Leave live systems alone.
```

- Pick a descriptive name that makes sense even when only names are visible.
  Explain the outcome and selection boundary in a concise description.
- Capture domain knowledge, failure modes and constraints the agent would
  otherwise have to rediscover. Omit generic advice and lists of synonyms.
- Use judgment for open-ended reviews. Specify exact inputs, validation and
  failure handling for fragile operations. Avoid asking twice for known facts.
- Keep the entry point under 500 lines where practical. Link directly to
  optional references and explain when to read each one.
- Put repeatable operations in `scripts/` and reusable output files in `assets/`.
  Document dependencies, inputs, outputs, side effects and failure signals.
- Resolve resources from the directory containing the loaded skill. Pass the
  resolved path to shell commands even when the working directory is elsewhere.
- Use ordinary request text for portable arguments. If a hook provides
  essential data, describe a safe direct fallback or declare the requirement.
- Preserve upstream notices. For a shared skill with a chosen license, include
  the matching license text and confirmed author/source metadata. Never guess them.

For examples, see [manual notification checks](references/examples/simple.md)
and [reports with optional references](references/examples/medium.md).
For Claude Code only, consult [execution and arguments](references/advanced-features.md)
or [lifecycle hooks](references/hooks.md) when the workflow calls for them.

## Verify the result

1. Parse YAML and check the folder name, declared inputs and referenced files.
   For templates, test a sample rendering without overwriting live settings.
2. In this toolkit, run `bats tests/test-skill-invocation.bats` from the repo
   root with Python 3 and PyYAML. It checks Git-tracked sources and policies.
   Check new untracked and private files separately until covered.
3. Exercise safe scripts from another working directory with representative
   inputs and a failure case. Use disposable fixtures for writes.
4. When a target runtime is available, check discovery, explicit invocation,
   a natural request and a near miss. A manual-only skill should stay idle on
   the natural request. Verify the resulting behavior separately from selection.
5. Report what changed, the tests run and any unverified runtimes. Distinguish
   validator limitations from observed runtime failures.
