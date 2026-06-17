<div align="center">
  <img width="280" height="280" alt="FableAGY" src="assets/logo.jpg" />

  <h1>FableAGY</h1>

  <p>
    <strong>Evidence-based workflow gates for Antigravity.</strong>
  </p>

  <p>
    <img alt="Antigravity Skill" src="https://img.shields.io/badge/Antigravity-Skill-black?style=for-the-badge" />
    <img alt="Claude Style" src="https://img.shields.io/badge/Claude--style-Guidance-D97745?style=for-the-badge" />
    <img alt="License AGPL-3.0-or-later" src="https://img.shields.io/badge/License-AGPL--3.0--or--later-blue?style=for-the-badge" />
    <a href="https://github.com/baskduf/FableAGY/actions/workflows/ci.yml">
      <img alt="CI" src="https://img.shields.io/github/actions/workflow/status/baskduf/FableAGY/ci.yml?branch=main&label=CI&style=for-the-badge" />
    </a>
  </p>

  <p>
    English |
    <a href="README.ko.md">한국어</a> |
    <a href="README.ja.md">日本語</a> |
    <a href="README.zh-CN.md">简体中文</a> |
    <a href="README.zh-TW.md">繁體中文（台灣）</a>
  </p>
</div>

---

FableAGY is an Antigravity plugin that adds Fable-inspired operating habits to Antigravity work: inspect first, track goals, record evidence, close review findings, and verify before claiming completion.

It is useful when the cost of a missed step is higher than the cost of a little process.

> FableAGY does **not** clone, unlock, or replace the Fable 5 model.
> It cannot change model weights, context length, training, or hidden safety systems.
> It only provides Antigravity-native workflow guidance, local ledgers, examples, coverage accounting, and optional routing docs.

## Quick Start

Install the stable release:

```bash
# Clone the repository
git clone https://github.com/JazzuLu/FableAGY.git

# Install the plugin via agy CLI
agy plugin install ./FableAGY
```

Restart Antigravity, then ask for the skill in your prompt:

```text
Use the agy-fable5 skill to implement the change.
Create a goal ledger if the work has multiple steps.
Track findings before final completion.
Run the project tests before saying it is done.
```

For a lighter pass:

```text
Use the agy-fable5 skill to review this quickly.
Do not create a goal ledger. Check the key evidence and report only actionable findings.
```

## What Changes In Antigravity

When you invoke the `agy-fable5` skill, Antigravity reads the skill and applies a stricter workflow:

1. Classify the task before acting.
2. Inspect the workspace, files, tools, or cited sources.
3. Use the right Antigravity-native tools instead of relying on memory.
4. For long work, track goals with evidence checkpoints.
5. For review-sensitive work, track findings and require a final findings gate.
6. Verify with tests, lint, typecheck, screenshots, command output, source inspection, or connector readback.
7. Report what changed, what was verified, and what risk remains.

The skill is procedural. It improves discipline, not raw model capability.

## When To Use It

Use it for:

- Multi-step implementation or refactoring.
- Debugging where the root cause is not obvious.
- CI failures, release work, migrations, or security-sensitive changes.
- Reviews where unresolved findings should block final completion.
- Converting Claude/Fable-style prompts into Antigravity-native guidance.
- Provider-bridge setup when you already have authorized model access.

Skip it for:

- Short answers.
- Tiny single-file edits.
- Brainstorming where no verification is expected.
- Tasks where the extra ledger process would be heavier than the work itself.

## How Users Control It

The user controls the skill through the prompt. Be explicit about scope, strictness, verification, and stopping rules.

Strict mode:

```text
Use the agy-fable5 skill. Run this strictly.
Use a goal ledger, record any review findings, and do not finish until tests and findings gate pass.
```

Analysis only:

```text
Use the agy-fable5 skill. Analyze only.
Do not edit files. Give findings with file and line references.
```

Implementation with limits:

```text
Use the agy-fable5 skill to implement the fix.
Do not commit, push, or delete branches.
Run unit tests and report any residual risk.
```

Debugging:

```text
Use the agy-fable5 skill to debug this failure.
Reproduce it first, keep multiple hypotheses, gather disconfirming evidence, then fix and verify.
```

## Goal Ledger

For longer work, the helper stores local state in `.agy-fable5/goals.json`.

```bash
export PATH="$PWD/bin:$PATH"

agy-fable5 goals create --brief "Migration" \
  --goal "inspect::Find current behavior and tests" \
  --goal "change::Implement the migration" \
  --goal "verify::Run tests and inspect output"

agy-fable5 goals next
```

Each completed goal needs evidence:

```bash
agy-fable5 goals checkpoint \
  --id G001 \
  --status complete \
  --evidence "Read importer.ts and import.test.ts; current parser rejects quoted commas."
```

The final goal also requires verification evidence:

```bash
agy-fable5 goals checkpoint \
  --id G003 \
  --status complete \
  --evidence "Implemented quoted CSV parsing and updated tests." \
  --verify-cmd "python3 -m unittest discover -s tests -v" \
  --verify-evidence "All tests passed."
```

## Findings Gate

Findings are accepted review issues that must not be lost before final completion. They are stored in `.agy-fable5/findings.json`.

```bash
agy-fable5 findings add \
  --title "Missing final verification" \
  --severity high \
  --source review \
  --location "skills/agy-fable5/scripts/agy_goals.py:180" \
  --evidence "Final checkpoint can complete without proof that tests ran."
```

Resolve a finding only after the fix and verification are done:

```bash
agy-fable5 findings resolve \
  --id F001 \
  --evidence "Final checkpoints now require verification evidence." \
  --verify-cmd "python3 -m unittest discover -s tests -v" \
  --verify-evidence "Regression test passed."
```

Run the gate before final completion:

```bash
agy-fable5 findings gate
```

The gate fails while `open` or `blocked` findings remain. Final goal completion also fails while blocking findings remain.

## Command Reference

| Command | Purpose |
| --- | --- |
| `agy-fable5 status` | Show findings and goal progress. |
| `agy-fable5 goals create` | Create a local multi-step goal ledger. |
| `agy-fable5 goals next` | Start or resume the next goal. |
| `agy-fable5 goals checkpoint` | Mark a goal complete, failed, or blocked with evidence. |
| `agy-fable5 findings add` | Record an evidence-backed review finding. |
| `agy-fable5 findings next` | Show the highest-priority open finding. |
| `agy-fable5 findings resolve` | Close a finding with resolution and verification evidence. |
| `agy-fable5 findings gate` | Fail if open or blocked findings remain. |

Without changing `PATH`, run the checkout helper directly:

```bash
bin/agy-fable5 status
```

## Install Options

To install the plugin from GitHub:

```bash
agy plugin install https://github.com/JazzuLu/FableAGY
```

For local development:

```bash
git clone https://github.com/JazzuLu/FableAGY.git
agy plugin install ./FableAGY
```

## Local State

FableAGY writes local task state under `.agy-fable5/`:

- `goals.json`: current goal plan and evidence.
- `findings.json`: review findings and closeout evidence.
- `ledger.jsonl`: append-only event history.

These files are local working state and should not be committed unless you intentionally want to preserve a task transcript.

## Coverage Accounting

If you have a local copy of `CLAUDE-FABLE-5.md`, you can check source-heading coverage:

```bash
python3 skills/agy-fable5/scripts/fable_coverage.py \
  --source /path/to/CLAUDE-FABLE-5.md
```

The target is 100% source-heading accounting. That means every named source section has an Antigravity-native decision: implemented, adapted, unsupported, or not applicable. It does not mean model-weight parity or hidden Claude/Fable runtime parity.

## Optional Provider Bridge

For model routing, read:

```text
skills/agy-fable5/references/provider-bridge.md
```

You need valid Anthropic access and a working OpenAI-compatible gateway such as LiteLLM. This repository does not provide model access.

## Test

Run the stdlib-only test suite:

```bash
python3 -m unittest discover -s tests -v
```

## Methodological Comparison (Value Proposition)

FableAGY (`agy-fable5`), GStack, and Superpowers Skills serve different layers in the AI agentic software engineering ecosystem:

| Layer / Dimension | GStack (Macro Team Lifecycle) | Superpowers (Micro Coding Discipline) | FableAGY (Stateful Gate Check) |
| --- | --- | --- | --- |
| **Primary Scope** | **Role-based governance & workflow gates** (Think, Plan, Build, Review, Test, Ship, Reflect) | **In-turn single-agent coding discipline** (Brainstorming spec, writing TDD tests, systematic debugging) | **Cross-turn stateful task database & quality gates** (Evidence checkpoints, findings locks) |
| **Dependencies** | Heavy (requires Node, npm, global setups, Playwright for visual tests) | Medium (requires node scripts, nested subagents execution) | **Zero (pure Python standard library only)** |
| **QA Approach** | Playwright visual regressions & CI gates | Test-Driven Development (TDD) red-green loops | **Findings-driven gates** (resolve all registered review nits before finishing) |
| **Local State** | Stateless or session-based context | In-turn session context | **Durable file-based database** (`.agy-fable5/`) |

### Why use FableAGY?
* **Minimalist & Zero-Dependency**: Runs instantly anywhere (including bare VMs and CI environments) without complex node package managers or environment setups.
* **Findings-Driven Quality Checks**: TDD is often too high-friction for AI writing, configuration, or legacy refactoring. FableAGY blocks checkpoints based on explicit review findings, providing a pragmatical QA gate for any type of task.
* **Multi-Turn Durability**: Preserves goal progress and findings across terminal restarts or agent session context limits.

## Origin & Positioning

FableAGY is derived from and inspired by the system behavior guidelines of Claude Code's **Fable 5** model. 

*   **From Abstract Prompting to Executable Tools**: In its original form, Fable 5 is a *declarative system prompt* designed to guide Claude's contextual thinking. FableAGY translates these abstract mental guidelines into an *imperative execution mechanism* inside the Antigravity ecosystem. By using local ledger databases (`goals.json` and `findings.json`) and a set of command-line tools, FableAGY moves beyond just "instructing the AI in natural language" to "enforcing evidence-driven gate checks" directly in the workspace filesystem.
*   **Borrowing & Adaptation**: This project borrows and adapts procedural concepts from the following community efforts:
    - `elder-plinius/CL4R1T4S` `ANTHROPIC/CLAUDE-FABLE-5.md` at commit `dc626fed52b06d687cdc812d51090c95ed03d575`.
    - `fivetaku/fablize` at commit `15912466994e71a234d18fe9c74b46a68fb6a07d`.
    - `itsinseong/value-for-fable` at commit `35a9bd27de961a49c343f41ac47c49114d51a328`.

## Recognition

- FableAGY was listed in [sickn33/antigravity-awesome-skills#686](https://github.com/sickn33/antigravity-awesome-skills/pull/686).

## License

AGPL-3.0-or-later. See `LICENSE`, `NOTICE`, and `skills/agy-fable5/references/provenance.md`.
