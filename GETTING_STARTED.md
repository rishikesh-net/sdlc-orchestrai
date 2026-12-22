# Getting Started with SDLCOrchestrAI

Add SDLCOrchestrAI’s CLI and AI-agent workflow to an existing repository, then try the requirements, design, threat-model, and backlog steps. The pack is a Python-based workflow toolkit, not an application scaffold: its .NET/React/PostgreSQL defaults guide agent output but do not create those frameworks. CI templates and `verify` enforce specific automated checks; a passing check does not approve an artifact or prove the feature is correct. Review each phase yourself before proceeding.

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

This copies the pack, writes `.sdlc/config.yaml` with `tracker: local` by default, and updates `.gitignore`. Local Markdown tickets need no account or external CLI, so this is the easiest first run. To use GitHub Issues, pass `--tracker github`, then authenticate with `gh auth login`. Set `github.repo` to `owner/repo` in `.sdlc/config.yaml` or set `SDLC_REPO`; if both are empty (or still the placeholder) the CLI tries to infer the repo from the `origin` GitHub remote. In a repo with no `origin`, or with a non-GitHub remote URL, configure `github.repo` or `SDLC_REPO` explicitly. A dry run also needs a resolvable repository name.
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

3. **Initialize state, check the environment, and sync skills to your client:**
   ```bash
   python scripts/sdlc.py init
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

### Minimal example: email notification preferences

This short example shows how artifacts connect. In practice, ask your agent to draft each artifact, review it, and run the matching gate before moving on. The examples below are abbreviated; they show the important IDs and links rather than complete production specifications.

**1. Requirement — `docs/requirements/notification-preferences.md`:**

```markdown
# Email notification preferences

## Requirements
- REQ-001: A signed-in customer can enable or disable each supported email notification type.
- REQ-002: The system applies saved preferences when sending non-essential email notifications.

## Open Questions
- Which notification types are supported at launch?
```

```bash
python scripts/sdlc.py verify --gate requirements --feature notification-preferences
```

Resolve the open question with the product owner and review the requirement before approving this phase.

**2. Design and threat model:** create `docs/design/notification-preferences.md` and reference both IDs (for example, “REQ-001: preferences are stored per customer and notification type”). Include the API and data model, then create `docs/security/notification-preferences-threats.md` with relevant threats and controls. Review both artifacts, then run:

```bash
python scripts/sdlc.py verify --gate design --feature notification-preferences
python scripts/sdlc.py verify --gate threat-model --feature notification-preferences
```

These checks confirm artifact presence and ID references; a person still reviews the proposed design and whether the threat analysis is adequate.

**3. Backlog:** create `docs/backlog/notification-preferences-backlog.json` with an epic and a story that references the requirement IDs. A minimal story entry looks like this:

```json
{
  "schema_version": 1,
  "feature": "notification-preferences",
  "source_docs": ["docs/requirements/notification-preferences.md", "docs/design/notification-preferences.md"],
  "items": [
    {"id": "E1", "type": "epic", "title": "Email notification preferences"},
    {
      "id": "E1-S1", "type": "story", "parent": "E1",
      "title": "Save notification preferences",
      "user_story": "As a customer, I can save my email notification choices.",
      "acceptance_criteria": ["Given I am signed in, when I save a notification choice, then it is stored for my account."],
      "req_refs": ["REQ-001", "REQ-002"],
      "design_ref": "docs/design/notification-preferences.md"
    }
  ]
}
```

```bash
python scripts/sdlc.py verify --gate backlog --feature notification-preferences
python scripts/sdlc.py backlog push --file docs/backlog/notification-preferences-backlog.json --dry-run
```

Review the preview. With the default local tracker, applying the push writes Markdown tickets under `docs/backlog/tickets/`; with GitHub configured, it creates or updates issues. Apply only after reviewing the dry run:

```bash
python scripts/sdlc.py backlog push --file docs/backlog/notification-preferences-backlog.json
```

**4. Implement and review:** after approving the backlog, start the story and ask the agent to implement it against the acceptance criteria and design:

```bash
python scripts/sdlc.py story start E1-S1 --feature notification-preferences
python scripts/sdlc.py verify --gate implementation
```

Have the agent add and run relevant tests, inspect the diff, and prepare a PR. Then complete the Mode B security review and run `python scripts/sdlc.py verify --gate security-review --feature notification-preferences` before merge. Passing CLI checks does not replace those reviews.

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

## What the verification gates establish

The gate commands are deterministic pre-flight checks, not approvals or quality certifications. Requirements checks artifact presence and ID uniqueness; design checks requirement references; threat-model checks for a model and basic threat/control markers; backlog checks JSON and reference coverage; implementation checks branch, working-tree, and test-file signals; security-review checks for a review verdict or parseable scan findings. None of these checks decides whether the content is correct, complete, safe, or suitable for release. Review each artifact and run the relevant project tests and security tools before approving the phase.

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
