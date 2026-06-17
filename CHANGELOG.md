# Changelog

All notable changes to FableAntigravity should be documented here.

This project uses a lightweight changelog format:

- `Added` for new docs, skills, scripts, tests, or examples.
- `Changed` for updates to existing behavior or wording.
- `Fixed` for bug fixes.
- `Security` for vulnerability-related changes.

## Unreleased

### Changed

- Reworked the README around quick start, user control, goal ledgers, findings gates, command reference, local state, and explicit limitations.
- Added localized README files for Korean, Japanese, Simplified Chinese, and Traditional Chinese (Taiwan).
- Accounted for the `critical_child_safety_instructions` source heading in the Fable coverage matrix and mapped it to Antigravity-native safety guidance.
- Added explicit conversion priorities and "do not convert" boundaries for turning Claude/Fable prompt sections into Antigravity-native behavior.
- Added currentness notes for Fable/Mythos provider availability so routing examples are treated as templates unless official docs and account access prove availability.

## 0.4.1 - 2026-06-15

### Fixed

- Fixed `goals create --force` so stale findings from a replaced plan are archived before they can block the new final checkpoint.
- Fixed malformed `.agy-fable5` ledger JSON handling so CLI commands report controlled `agy-fable5` errors instead of Python tracebacks.

## 0.4.0 - 2026-06-15

### Added

- Added `agy_findings.py` to track evidence-backed review findings and gate final completion.
- Added the `agy-fable5` wrapper command for checkout-based terminal use, with `agy-findings` and `agy-goals` as advanced aliases.

### Changed

- Integrated open or blocked findings into the final `agy_goals.py` checkpoint gate.

## 0.3.1 - 2026-06-15

### Added

- OSS community baseline with contribution, conduct, governance, security, support, and roadmap docs.
- GitHub issue templates, pull request template, and CI workflow.
- Release checklist, CODEOWNERS, repository hygiene ignores, and GitHub Actions update automation.

### Changed

- Standardized local verification, release, and provider bridge examples on `python3`.
- Strengthened marketplace plugin path tests to verify every entry resolves inside the repository.

### Fixed

- Fixed the goal ledger so failed or blocked stories are never reported as complete.
- Reopened failed or blocked stories through `next` before advancing later pending stories.

## 0.3.0

### Added

- Antigravity Fable5 plugin package.
- Fable-style Antigravity skill with reference docs.
- Goal ledger, coverage checker, and LiteLLM config helper scripts.
- Local marketplace example and install flow.
