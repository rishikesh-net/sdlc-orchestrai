# Getting Started with SDLCOrchestrAI

Go from a fresh repository to your first feature flowing through requirements, system design, threat modeling, backlog tickets, and a tested PR in **about 10 minutes**.

---

## 1. Prerequisites

| Tool | Needed for | Check |
|---|---|---|
| **Python 3.8+** | Universal CLI (`scripts/sdlc.py`) | `python3 --version` *(or `py -3 --version` on Windows)* |
| **Git** | Branches and version control | `git --version` |
| **An AI client** | Claude Code, Copilot, Cursor, OpenCode, or Antigravity | — |
| **GitHub CLI (`gh`)** | *Optional* — only needed when pushing to GitHub Issues/PRs | `gh --version` |

Optional security/stack tools: `gitleaks`, `semgrep`, `trivy`, `osv-scanner`, `zizmor`, `dotnet`, `npm` (missing tools are reported clearly by `check-env` and never block setup; `dotnet`/`node` only warn when `.NET`/Node project files are present, and each scanner can be toggled in `.sdlc/config.yaml`).

---

## 2. Install & Sync (2 Minutes)

**Option A (recommended) — curl bootstrap.** Run from the root of your repository:

```bash
# macOS / Linux
curl -fsSL https://raw.githubusercontent.com/rishikesh-net/sdlc-orchestrai/release/install.py | python3 - --tracker local

# Windows (PowerShell — use `py -3` if `python` hits the Microsoft Store alias)
Invoke-RestMethod https://raw.githubusercontent.com/rishikesh-net/sdlc-orchestrai/release/install.py | py -3 - --tracker local
```

This copies the pack, writes `.sdlc/config.yaml`, and updates `.gitignore` — skip steps 1–2 below and continue at step 3.
Use `--dry-run` to preview only (it **copies nothing**), `-t <dir>` to target another folder, `--ref <tag|sha>` to pin a release version, `--upgrade` to update pack files while keeping `.sdlc/config.yaml`, and `--force` to overwrite everything. If a run reports "Nothing copied", the pack is already present in your target folder.

**Option B — copy the pack files manually.**

1. **Copy the pack files** into the **root of your repository** (skip `scripts/tests/` and `docs/`):
   `LICENSE`, `VERSION`, `AGENTS.md`, `CLAUDE.md`, `.github/copilot-instructions.md`, `skills/`, `scripts/sdlc*`, `install.py`, `.sdlc/config.yaml`, `.sdlc/schema/`, `.github/workflows/security.yml`, and `.github/workflows/sync-check.yml`.
   *(If `.gitignore` or `.github/` already exist, merge instead of overwriting — add `.agent/`, `.claude/`, `.cursor/`, `.github/skills/`, `.opencode/`, and `.sdlc/reports/*` with `!.sdlc/reports/.gitkeep` to `.gitignore`.)*

2. **Choose your tracker in `.sdlc/config.yaml`:**
   - **Fastest 2-minute trial (zero auth):**
     ```yaml
     tracker: local
     local:
       output_dir: docs/backlog/tickets
     ```
   - **Team setup (GitHub Issues & Projects):**
     ```yaml
     tracker: github
     github:
       repo: your-org/your-repo  # optional if git origin is a GitHub remote
       project_number: ""     # optional GitHub Projects v2 number
       project_owner: ""      # optional; defaults to repo owner
     ```
     *(If using `github`, authenticate once: `gh auth login`.)*
   - **Configure security scanners (optional — defaults to `auto`):**
     ```yaml
     security:
       strict: false
       scanners:
         gitleaks: auto      # auto | enabled | disabled
         semgrep: auto
         trivy: auto         # IaC / Dockerfile / config
         osv_scanner: auto   # lockfile SCA (NuGet, npm, PyPI)
         zizmor: auto        # GitHub Actions workflows
     ```

3. **Run the environment check and sync skills to your client:**
   ```bash
   python scripts/sdlc.py check-env
   python scripts/sdlc.py sync-skills          # or --client claude|copilot|cursor|opencode|antigravity
   ```
   *(Shortcuts: `scripts/sdlc.cmd` or `scripts/sdlc.ps1` on Windows, `./scripts/sdlc` on macOS/Linux. There is no global `sdlc` command — always run it from the repo root via the script or a shortcut, e.g. `python scripts/sdlc.py init`.)*

4. **Verify your AI client sees the skills** by opening the repo and asking:
   > *"Which sdlc- skills do you have available?"*
   You should see all 6 skills (`sdlc-requirements-analyzer`, `sdlc-system-design`, `sdlc-backlog-breakdown`, `sdlc-feature-implementer`, `sdlc-security-review`, `sdlc-session-handoff`).

---

## 3. Your First Feature End-to-End

Try a small, real feature first. **Review each artifact before moving to the next step**—the human approval gates are where rework is prevented.

### Step 1: Requirements
- **Prompt:**
  > *Here's the feature request: customers should be able to choose which email notifications they receive. Turn it into requirements.*
- **Output:** `docs/requirements/<feature>.md` with `REQ-` / `NFR-` IDs, actors, and open questions.
- **Check:**
  ```bash
  python scripts/sdlc.py verify --gate requirements --feature <feature>
  ```

### Step 2: System Design & Threat Model
- **Prompt:**
  > *Design this feature from `docs/requirements/<feature>.md`.*
- **Output:** `docs/design/<feature>.md`, ADRs in `docs/adr/`, and `docs/security/<feature>-threats.md`.
- **Check (verifies every `REQ-ID` is covered in the design and checks the threat model):**
  ```bash
  python scripts/sdlc.py verify --gate design --feature <feature>
  python scripts/sdlc.py verify --gate threat-model --feature <feature>
  ```

### Step 3: Backlog Breakdown
- **Prompt:**
  > *Break the approved design into a backlog.*
- **Output:** `docs/backlog/<feature>-backlog.md` and `<feature>-backlog.json` (epics, 1–3 day vertical-slice stories, Given/When/Then criteria).
- **Check (verifies schema and 100% `REQ-ID` coverage):**
  ```bash
  python scripts/sdlc.py verify --gate backlog --feature <feature>
  ```

### Step 4: Dry Run, Then Create Tickets
- **Preview first (writes nothing):**
  ```bash
  python scripts/sdlc.py backlog push --file docs/backlog/<feature>-backlog.json --dry-run
  ```
- **Apply when satisfied** (re-running is idempotent and updates instead of duplicating):
  ```bash
  python scripts/sdlc.py backlog push --file docs/backlog/<feature>-backlog.json
  ```

### Step 5: Implement Story to PR
1. Inspect story criteria and start an isolated branch (`feat/<id>-<slug>`):
   ```bash
   python scripts/sdlc.py story show E1-S1 --feature <feature>
   python scripts/sdlc.py story start E1-S1 --feature <feature>
   ```
2. Ask your agent:
   > *"Implement story E1-S1 using sdlc-feature-implementer."*
   The agent scaffolds Given/When/Then tests first (TDD), implements minimal code, and runs local tests (`dotnet test` / `npm test`).
3. Verify the implementation gate and generate the PR body:
   ```bash
   python scripts/sdlc.py verify --gate implementation
   python scripts/sdlc.py story pr-body E1-S1 --feature <feature> --output .sdlc/pr-body.md
   gh pr create --body-file .sdlc/pr-body.md
   ```

### Step 6: Pre-Merge Security Review
- **Prompt:**
  > *Security review my branch against main.*
- **Output:** `docs/security/<feature>-review.md` with OWASP/stack findings and merge verdict.
- **Check:**
  ```bash
  python scripts/sdlc.py verify --gate security-review --feature <feature>
  ```

---

## 4. Daily Cheat Sheet

| I want to... | Run or ask |
|---|---|
| Check environment & config | `python scripts/sdlc.py check-env` |
| Sync edited skills to clients | `python scripts/sdlc.py sync-skills` *(or `--client <name>`)* |
| Verify gate & `REQ-ID` coverage | `python scripts/sdlc.py verify --gate <requirements\|design\|threat-model\|backlog\|implementation\|security-review\|all> --feature <slug> [--strict]` |
| Preview ticket creation | `python scripts/sdlc.py backlog push --file ... --dry-run` |
| Start implementing a story | `python scripts/sdlc.py story start E1-S1 --feature <slug>` |
| Generate PR description | `python scripts/sdlc.py story pr-body E1-S1 --feature <slug> --output .sdlc/pr-body.md` |
| Run local security scans | `python scripts/sdlc.py scan --feature <slug>` |

---

## 5. Advanced Workflows (When You Need Them)

- **Large requirements (>40 REQs or >400 lines):** Use a vertical-slice pack (`docs/requirements/<feature>/`) with `python scripts/sdlc.py req` (`analyze`, `skeleton`, `split --dry-run`, `split`, `show --slice`). See [splitting-existing-docs.md](skills/sdlc-requirements-analyzer/references/splitting-existing-docs.md).
- **Switching AI clients mid-feature (opt-in):** Run `python scripts/sdlc.py checkpoint --client <name> --feature <slug> --phase <phase> --next "..."` and commit `.sdlc/`, then run `python scripts/sdlc.py resume` in the new client. See [state-protocol.md](skills/sdlc-session-handoff/references/state-protocol.md).
- **CI enforcement & security config:** Commit `.github/workflows/security.yml` and `.github/workflows/sync-check.yml`, set your .NET/Node versions in `security.yml` if applicable, and toggle scanners (`auto` | `enabled` | `disabled`) in `.sdlc/config.yaml` under `security:`. See [security-tooling-expansion.md](https://github.com/rishikesh-net/sdlc-orchestrai/blob/release/docs/design/security-tooling-expansion.md) for the full roadmap (including Roslyn, ESLint SDL, Squawk, pytm, and ZAP).
- **Customize for your team:** Edit `skills/sdlc-system-design/references/design-principles.md`, `skills/sdlc-security-review/references/`, and `AGENTS.md`, then re-run `python scripts/sdlc.py sync-skills`.

---

## 6. Troubleshooting

| Problem | Fix |
|---|---|
| Agent does not see `sdlc-*` skills | Run `python scripts/sdlc.py sync-skills` and restart the client session |
| Antigravity wrapper reads `.agents/` | Run `SDLC_SYNC_EXTRA=".agents/skills" python scripts/sdlc.py sync-skills` |
| `python` fails on Windows Store alias | Run via `scripts/sdlc.cmd <cmd>` (auto-detects installed Python) or `py -3 scripts/sdlc.py <cmd>` |
| `gh CLI not installed or not authenticated` | Use `tracker: local` for offline tickets, or install `gh` and run `gh auth login` |
| Duplicate skills in OpenCode | Sync only your active client(s), e.g. `python scripts/sdlc.py sync-skills --client claude` (OpenCode also reads `.claude/skills/`) |
