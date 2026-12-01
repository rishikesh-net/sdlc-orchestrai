# SDLCOrchestrAI: README Loopholes & Hardening Plan

**Status:** Approved / Implementing  
**Scope:** `README.md`, `GETTING_STARTED.md`, `install.py`, `scripts/sdlc.py`, `scripts/sdlc_common.py`, `scripts/sdlc.ps1`, `.sdlc/config.yaml`, `.github/workflows/security.yml`, `skills/*/SKILL.md`, `scripts/tests/`

---

## 1. Context & Gap Summary

Comparing the promises in [README.md](../../README.md) against the actual behavior of the CLI, bootstrap installer, workflows, and canonical skills revealed five concrete loopholes:

1. **Gate & Verification Gaps (`scripts/sdlc.py`)**:
   - `verify` (`--gate`) omits `threat-model` and `security-review`, even though both are human gates in the delivery chain diagram.
   - `verify_requirements`, `verify_design`, and `verify_backlog` only inspect single-file `docs/requirements/<feature>.md`, silently skipping cross-doc `REQ-ID` coverage for vertical-slice requirements packs (`docs/requirements/<feature>/`).
   - Running `verify --gate design` (or `backlog`) without `--feature` exits `0` (`PASSED`) when zero artifacts exist.
   - `find_story()` falls back to `skills/sdlc-backlog-breakdown/templates/backlog.example.json`, allowing `story show E1-S1` / `story start E1-S1` to silently operate on example template data when a repo has no backlog yet.
2. **Install, `.gitignore`, & Windows UX (`install.py`, `scripts/sdlc.ps1`, `sync-skills`)**:
   - `README.md` states `sync-skills` writes `.gitignore`d copies, yet `install.py` never adds `.agent/`, `.claude/`, `.cursor/`, `.github/skills/`, `.opencode/`, or `.sdlc/reports/*` to the target repository's `.gitignore`.
   - `README.md` manual-copy list omits `.github/workflows/sync-check.yml` and `install.py`.
   - `install.py` hardcodes the mutable `release` branch tarball with no `--ref <tag|sha>` option.
   - Windows instructions invoke `python` directly, which hits the Microsoft Store App Execution Alias on common Windows setups; `scripts/sdlc.ps1` also lags behind `scripts/sdlc.cmd` on Python 3.14/3.15 and `py -3` detection.
   - `sync-skills` always writes all 5 client targets with no `--client` filter.
3. **Security & CI Config Mirage (`.sdlc/config.yaml`, `.github/workflows/security.yml`, `sdlc_common.py`)**:
   - `.sdlc/config.yaml` lists `roslyn`, `eslint_sdl`, `squawk`, `pytm`, and `zap_ci_dast`, none of which are implemented in `scan.py` or checked in `check-env`.
   - `parse_simple_yaml()` in `scripts/sdlc_common.py` and `scripts/sdlc.py` silently discards YAML list items (`- ...`).
   - `security.yml` runs `trivy-action` without `exit-code: "1"` (so Critical/High IaC findings pass CI) and runs `setup-dotnet`/`setup-node` unconditionally even in non-.NET/Node repos.
4. **Dead Commands in Canonical Skills (`skills/*/SKILL.md`)**:
   - Four `SKILL.md` files still tell agents to invoke `python scripts/sdlc.py slices plan` and `sdlc slices check`, which do not exist in `scripts/sdlc.py`, and reference `parallel-orchestration.md`, which was removed.
5. **Stack-Noisy `check-env`**:
   - `check-env` warns when `dotnet` or `node` are absent even in repositories with no `.NET` or `Node.js` project files.

---

## 2. Hardening Changes

### 2.1 CLI & Gate Verification (`scripts/sdlc.py`, `scripts/sdlc_common.py`)
- **YAML List Support:** Extend `parse_simple_yaml()` in both `scripts/sdlc_common.py` and `scripts/sdlc.py` to parse simple `- item` YAML lists so list-valued config keys are never silently dropped.
- **Requirements Pack Verification:** Add `_collect_req_ids(feature)` reading either `docs/requirements/<feature>.md` or `docs/requirements/<feature>/{00-index.md,nfr.md,slices/*.md}` (excluding `_source/`). Update `verify_requirements()`, `verify_design()`, and `verify_backlog()` to validate packs as well as single files.
- **Security Gates:** Add `verify_threat_model(feature)` (`docs/security/<feature>-threats.md` or `docs/security/<feature>/*-threats.md`) and `verify_security_review(feature)` (`docs/security/<feature>-review.md` or `.sdlc/reports/<feature>-findings.json`) and expose `--gate threat-model` and `--gate security-review`.
- **Fail on Missing Explicit Gate Artifacts:** When a specific `--gate` (other than `all` without `--feature`) or a specific `--feature` yields zero findings/artifacts, emit a `fail` finding instead of silently passing.
- **Remove Template Story Fallback:** Remove `backlog.example.json` from `find_story()` by default (opt-in via `SDLC_ALLOW_EXAMPLE=1` only) so `story show` / `story start` never silently operate on template stories.
- **Selective `sync-skills --client`:** Add `--client <all|claude|copilot|cursor|opencode|antigravity>` (repeatable) to `sync-skills` so teams only materialize folders for their active client(s).
- **Stack-Aware `check-env` + Unimplemented Scanner Warning:** Only warn for missing `dotnet` / `node` when `.sln`/`.csproj`/`*.cs` or `package.json` exist in the repository (otherwise report `ok` as optional/unused). Warn if `.sdlc/config.yaml` enables any unimplemented scanner key.

### 2.2 Bootstrap Installer & Windows Launchers (`install.py`, `scripts/sdlc.ps1`)
- **Manage `.gitignore` Idempotently:** Add `_ensure_gitignore(target, dry_run)` in `install.py` to append SDLC client/report ignores (`.agent/`, `.claude/`, `.cursor/`, `.github/skills/`, `.opencode/`, `.sdlc/reports/*` with `!.sdlc/reports/.gitkeep`) only when missing, preserving `--dry-run` and second-run `"Nothing copied"` behavior.
- **Version/Ref Pinning:** Add `--ref` (default `release`) to `install.py` and `sdlc.py install` so teams can pin immutable tags or commits.
- **PowerShell Launcher Parity:** Update `scripts/sdlc.ps1` to check `py -3` and Python `3.9`–`3.15` paths matching `scripts/sdlc.cmd`.

### 2.3 Security Config & Workflows (`.sdlc/config.yaml`, `.github/workflows/security.yml`)
- Remove unimplemented scanner keys (`roslyn`, `eslint_sdl`, `squawk`, `pytm`, `zap_ci_dast`) from the default `.sdlc/config.yaml` (keeping a comment pointer to `docs/design/security-tooling-expansion.md`).
- In `.github/workflows/security.yml`, gate `setup-dotnet` and `setup-node` in `dependencies` using `hashFiles(...)`, and set `severity: "CRITICAL,HIGH"` + `exit-code: "1"` on `trivy-action` in `iac`.

### 2.4 Skill Prompt Hygiene & Documentation (`skills/*/SKILL.md`, `README.md`, `GETTING_STARTED.md`)
- Remove dead `slices plan` / `slices check` and missing `parallel-orchestration.md` references from `sdlc-requirements-analyzer`, `sdlc-system-design`, `sdlc-security-review`, and `sdlc-backlog-breakdown` `SKILL.md` files, and run `sync-skills`.
- Update `README.md` and `GETTING_STARTED.md` to document Windows `py -3` / `scripts\sdlc.cmd`, `--ref`, `--client`, `--gate threat-model` / `security-review`, the full manual copy list, and accurate CI enforcement behavior.

---

## 3. Verification Plan
- Add unit tests in `scripts/tests/test_hardening.py` covering:
  - Pack-mode `verify` (`requirements`, `design`, `backlog`), `threat-model` / `security-review` gates, and explicit-gate missing-artifact failures.
  - `find_story()` rejecting `E1-S1` when only `backlog.example.json` exists.
  - `parse_simple_yaml()` list parsing.
  - `sync-skills --client <name>`.
  - `install.py` `.gitignore` creation + idempotency + `--ref`.
  - Guard test asserting every `python scripts/sdlc.py <subcommand>` cited in `skills/*/SKILL.md` is a valid subcommand in `scripts/sdlc.py`.
- Run the full `unittest` suite, `sync-skills --check`, `check-env`, and `validate`.
