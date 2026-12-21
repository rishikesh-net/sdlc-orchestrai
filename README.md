# SDLCOrchestrAI

**A portable SDLC skill pack that takes AI coding agents from feature idea to tested PR—with human approval gates and security built in.**

SDLCOrchestrAI gives AI coding agents a repeatable, gate-driven workflow tuned for **.NET API + React + PostgreSQL** projects using **GitHub Issues** or **local Markdown tickets**. It runs from a single source of truth (`skills/` + `AGENTS.md`) across **Claude Code, GitHub Copilot, Cursor, OpenCode, and Google Antigravity**.

**What this repository is:** a Python-based CLI, workflow guidance, templates, and CI examples for teams using AI coding agents. It is not a .NET/React application scaffold. The stack defaults guide generated design and implementation work; they do not add those frameworks to your repository. CI and CLI checks provide deterministic validation for defined artifact formats and configured scans, while people remain responsible for reviewing requirements, design decisions, code behavior, and security findings. A passing gate check confirms only the checks implemented for that gate.

> **New here?** Follow the 5-minute walkthrough in [GETTING_STARTED.md](GETTING_STARTED.md).

---

## Install (curl bootstrap)

Run this from the root of the repository you want to add SDLCOrchestrAI to. This **copies** the pack into the current directory, writes `.sdlc/config.yaml`, and updates `.gitignore` for generated client folders and scan reports:

```bash
# macOS / Linux
curl -fsSL https://raw.githubusercontent.com/rishikesh-net/sdlc-orchestrai/release/install.py | python3 -

# Windows (PowerShell — use py -3 if `python` hits the Microsoft Store alias)
Invoke-RestMethod https://raw.githubusercontent.com/rishikesh-net/sdlc-orchestrai/release/install.py | py -3 -
```

Preview first (optional) — `--dry-run` only lists what *would* be copied and **writes nothing**:

```bash
# Windows (PowerShell)
Invoke-RestMethod https://raw.githubusercontent.com/rishikesh-net/sdlc-orchestrai/release/install.py | py -3 - --dry-run
```

Pass flags after `-`, e.g. `... | python3 - -t ../my-app --tracker github --ref v0.1.0` (`--ref` pins a tag or commit SHA instead of `release`; `--upgrade` updates pack files while preserving `.sdlc/config.yaml`; `--force` overwrites everything including config).
Prefer copying files by hand? See [GETTING_STARTED.md](GETTING_STARTED.md).

---

## How it works

Six skills form the delivery chain. Each phase produces a reviewable artifact before the next begins—**every arrow is a human approval gate**.

```mermaid
flowchart LR
  A[Feature request] --> B[sdlc-requirements-analyzer]
  B -->|docs/requirements| C[sdlc-system-design]
  C -->|docs/design + ADRs| D[sdlc-security-review<br/>Mode A: threat model]
  D --> E[sdlc-backlog-breakdown]
  E -->|backlog.json| F[backlog push<br/>dry-run, then apply]
  F --> G[Tracker tickets<br/>Local MD or GitHub]
  G --> H[sdlc-feature-implementer<br/>branch + TDD + code + PR]
  H --> I[sdlc-security-review<br/>Mode B + CI scans]
  I --> J[Merge]
```

Traceability runs end to end: `REQ-012` -> design section -> `E1-S3` -> ticket `#123` -> PR.

---

## 2-Minute Quick Start

1. **Copy the pack into your repository** (`LICENSE`, `VERSION`, `AGENTS.md`, `CLAUDE.md`, `.github/copilot-instructions.md`, `skills/`, `scripts/sdlc*`, `install.py`, `.sdlc/config.yaml`, `.sdlc/schema/`, `.github/workflows/security.yml`, and `.github/workflows/sync-check.yml`, plus `.gitignore` rules for generated client folders). Fresh installs use local Markdown tickets by default, so no GitHub authentication is needed to try the workflow.
2. **Initialize, check your environment, and sync skills to your client:**
   ```bash
   python scripts/sdlc.py init
   python scripts/sdlc.py check-env
   python scripts/sdlc.py sync-skills          # or --client claude|copilot|cursor|opencode|antigravity
   ```
   *(Shortcut launchers: `scripts/sdlc.cmd` or `scripts/sdlc.ps1` on Windows — auto-detects installed Python even when `python` hits the Store alias — and `./scripts/sdlc` on macOS/Linux.)*
3. **Start your first feature** by asking your AI client:
   > *"Here's the feature request: customers should be able to choose which email notifications they receive. Turn it into requirements using sdlc-requirements-analyzer."*

---

## Skills at a glance

| Skill | Purpose | Main output |
|---|---|---|
| `sdlc-requirements-analyzer` | Turns ideas or docs into structured, testable `REQ-` / `NFR-` requirements (supports vertical-slice packs for >40 REQs) | `docs/requirements/<feature>.md` |
| `sdlc-system-design` | Produces architecture, data model, API contracts, rollout plan, and ADRs | `docs/design/<feature>.md`, `docs/adr/*.md` |
| `sdlc-backlog-breakdown` | Splits approved design into vertical-slice stories with Given/When/Then criteria; pushes tickets idempotently | `docs/backlog/<feature>-backlog.{md,json}` |
| `sdlc-feature-implementer` | Guides story execution: feature branch, TDD test scaffolding, clean code, local verify, draft PR | Branch, tests, code, draft PR |
| `sdlc-security-review` | STRIDE threat modeling at design time; OWASP + stack security review of diffs/PRs with SARIF output | `docs/security/*-{threats,review}.md` |
| `sdlc-session-handoff` | **Opt-in** cross-client memory: checkpoint progress before switching clients and resume without rescanning | `.sdlc/state.json`, `.sdlc/HANDOFF.md` |

---

## Supported clients

Edit only `skills/` and `AGENTS.md`. Running `python scripts/sdlc.py sync-skills` (or `--client <name>`) generates local, `.gitignore`d copies:

| Client | Instructions | Local skill folder |
|---|---|---|
| Claude Code | `CLAUDE.md` -> `AGENTS.md` | `.claude/skills/` |
| GitHub Copilot (VS Code) | `.github/copilot-instructions.md`, `AGENTS.md` | `.github/skills/` |
| Cursor | `AGENTS.md` | `.cursor/rules/*.mdc` |
| OpenCode | `AGENTS.md` | `.opencode/skills/` |
| Google Antigravity (IDE & client) | `AGENTS.md` | `.agent/skills/` |

---

## Guardrails & CI

- **Human gates between phases:** `python scripts/sdlc.py verify --gate <requirements|design|threat-model|backlog|implementation|security-review|all> --feature <slug> [--strict]` checks defined artifact rules such as `REQ-ID` uniqueness and coverage. It does not approve artifacts or replace review of correctness, completeness, product fit, code behavior, or security risk; a human reviews and approves each phase.
- **What each gate checks:** `requirements` checks for requirement artifacts and duplicate IDs; it does not assess whether requirements are useful, complete, feasible, or testable. `design` checks for design artifacts and requirement ID references; it does not validate architecture quality or operational feasibility. `threat-model` checks for a threat-model artifact and basic threat/control markers; it does not prove the threat analysis is complete or mitigations work. `backlog` checks JSON structure, item IDs, story acceptance-criteria presence, and requirement-reference coverage; it does not judge story sizing or whether criteria are clear and sufficient. `implementation` reports branch, working-tree, and test-file signals; it does not run or assess the project’s full test suite. `security-review` checks that a review report with a verdict or normalized scan findings exists and parses; it does not independently review the diff or establish that the code is secure. Run project builds, tests, and scans as appropriate, and have a human review the artifact and evidence at every gate.
- **Dry-run before side effects:** Preview ticket creation with `python scripts/sdlc.py backlog push --file ... --dry-run` before applying.
- **Security built in & configurable:** `.github/workflows/security.yml` enforces `gitleaks` secret scanning, `SDLC_STRICT=1` dependency audits (`dotnet`, `npm`, `osv-scanner`), CodeQL (auto-detected languages), and blocking `trivy` Critical/High IaC checks, while running pinned `semgrep`/`zizmor` SAST checks (`--only sast`) and uploading SARIF 2.1.0 artifacts. Scanners are configurable (`auto` / `enabled` / `disabled`) in `.sdlc/config.yaml` under `security:`.
- **Drift & state checks:** `.github/workflows/sync-check.yml` verifies skill generation, `state.json` schema validity, unit tests, and requirements packs.
- **No secrets in docs or memory:** Reports cite `file:line` only.

---

## Documentation map

| Guide | What it covers |
|---|---|
| [GETTING_STARTED.md](GETTING_STARTED.md) | Step-by-step setup, first feature walkthrough (6 prompts), daily cheat sheet, and troubleshooting |
| [skills/sdlc-requirements-analyzer/references/splitting-existing-docs.md](skills/sdlc-requirements-analyzer/references/splitting-existing-docs.md) | Splitting large (>40 REQ / >400 line) specs into vertical-slice packs with `python scripts/sdlc.py req` |
| [skills/sdlc-backlog-breakdown/references/tracker-adapters.md](skills/sdlc-backlog-breakdown/references/tracker-adapters.md) | `local` vs. `github` tracker adapters and `backlog push/pull` options |
| [skills/sdlc-security-review/references/sarif.md](skills/sdlc-security-review/references/sarif.md) | Security scanner fallbacks (`python scripts/sdlc.py scan`) and SARIF 2.1.0 output |
| [skills/sdlc-session-handoff/references/state-protocol.md](skills/sdlc-session-handoff/references/state-protocol.md) | Opt-in `resume` / `checkpoint` protocol when switching AI clients mid-feature |
| [AGENTS.md](AGENTS.md) | Shared stack conventions, safety rules, and approval gates for all agents |

---

## License

MIT License — see [LICENSE](LICENSE).
