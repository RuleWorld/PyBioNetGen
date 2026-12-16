# Contributing to PyBioNetGen

> [!NOTE]
> **Maintenance mode (bug fixes only):** Active feature development has moved to [BioNetGen 3 (`RuleWorld/BNG3`)](https://github.com/RuleWorld/BNG3). This repository accepts **bug reports and bug-fix pull requests only**. Please direct feature requests and new development proposals to [RuleWorld/BNG3](https://github.com/RuleWorld/BNG3/issues).

Thank you for helping keep PyBioNetGen reliable. To avoid introducing regressions while maintaining `main`, please follow these guidelines.

## PR Scope & Workflow

1. **Bug fixes only.** Pull requests should fix verified bugs in existing functionality (or strengthen regression test coverage / CI). New features belong in [RuleWorld/BNG3](https://github.com/RuleWorld/BNG3).
2. **One issue / one subsystem per PR.** Avoid bundling unrelated fixes into large multi-issue PRs. Focused PRs review faster, bisect cleanly, and avoid merge conflicts.
3. **Link a bug issue and coordinate first.** Open (or comment on) a bug report before submitting a fix so maintainers can confirm scope and avoid duplicated effort.
4. **Require review and green CI.** `main` is protected: all changes go through a pull request with at least one approving review and passing required CI checks (`lint` and `pytest`).

## Testing Expectations

Every bug-fix PR should include a minimal regression test under `tests/` that **fails on `main`** and passes with the fix.

### Local Verification Commands

```bash
pip install -r requirements-dev.txt
pip install -e .
pytest
black --check .
```
