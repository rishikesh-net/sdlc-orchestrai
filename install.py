#!/usr/bin/env python3
"""
SDLCOrchestrAI bootstrap installer.

Usage - remote (curl, piped into Python):
    # macOS / Linux
    curl -fsSL https://raw.githubusercontent.com/rishikesh-net/sdlc-orchestrai/release/install.py | python3 -

    # Windows (PowerShell or cmd)
    curl.exe -fsSL https://raw.githubusercontent.com/rishikesh-net/sdlc-orchestrai/release/install.py | python -
    # PowerShell-native alternative:
    Invoke-RestMethod https://raw.githubusercontent.com/rishikesh-net/sdlc-orchestrai/release/install.py | python -

Usage - local (after cloning):
    python install.py [--target <dir>] [--tracker local|github] [--dry-run] [--force]

What it does:
    1. Detects whether it is running from a local clone or piped via stdin.
    2. Remote: downloads the release-branch tarball and extracts the pack files.
    3. Local:  copies pack files from the repo into --target (default: current working directory).
    4. Prints a post-install checklist.
"""

import argparse
import os
import shutil
import sys
import tarfile
import tempfile
import urllib.request
from pathlib import Path
from typing import Optional

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------

GITHUB_REPO = "rishikesh-net/sdlc-orchestrai"
GITHUB_RELEASE_TARBALL = f"https://github.com/{GITHUB_REPO}/archive/refs/heads/release.tar.gz"

GITIGNORE_ENTRIES = [
    ".sdlc/reports/*",
    "!.sdlc/reports/.gitkeep",
    ".agent/",
    ".claude/",
    ".cursor/",
    ".github/skills/",
    ".opencode/",
]


def _tarball_url(ref: str = "release") -> str:
    """Return the GitHub tarball URL for a branch, tag, or commit SHA."""
    if not ref or ref == "release":
        return GITHUB_RELEASE_TARBALL
    return f"https://github.com/{GITHUB_REPO}/archive/{ref}.tar.gz"

# Pack files/dirs to copy from source root -> target root.
# (source_rel, target_rel, is_dir)
PACK_ITEMS = [
    ("LICENSE",                               "LICENSE",                                 False),
    ("VERSION",                               "VERSION",                                 False),
    ("AGENTS.md",                             "AGENTS.md",                               False),
    ("CLAUDE.md",                             "CLAUDE.md",                               False),
    (".github/copilot-instructions.md",       ".github/copilot-instructions.md",         False),
    (".github/workflows/security.yml",        ".github/workflows/security.yml",          False),
    (".github/workflows/sync-check.yml",      ".github/workflows/sync-check.yml",        False),
    ("skills",                                "skills",                                  True),
    (".sdlc/schema",                          ".sdlc/schema",                            True),
    ("scripts/sdlc.py",                       "scripts/sdlc.py",                         False),
    ("scripts/sdlc_common.py",                "scripts/sdlc_common.py",                  False),
    ("scripts/sdlc_graph.py",                 "scripts/sdlc_graph.py",                   False),
    ("scripts/sdlc.cmd",                      "scripts/sdlc.cmd",                        False),
    ("scripts/sdlc.ps1",                      "scripts/sdlc.ps1",                        False),
    ("scripts/sdlc",                          "scripts/sdlc",                            False),
    ("install.py",                            "install.py",                              False),
]

CONFIG_YAML_LOCAL = """\
tracker: local
local:
  output_dir: docs/backlog/tickets

security:
  strict: false
  scanners:
    gitleaks: auto
    trufflehog: auto
    semgrep: auto
    trivy: auto
    osv_scanner: auto
    zizmor: auto
    dotnet: auto
    npm_audit: auto
"""

CONFIG_YAML_GITHUB = """\
tracker: github
github:
  repo: ""          # your-org/your-repo
  project_number: ""
  project_owner: ""

security:
  strict: false
  scanners:
    gitleaks: auto
    trufflehog: auto
    semgrep: auto
    trivy: auto
    osv_scanner: auto
    zizmor: auto
    dotnet: auto
    npm_audit: auto
"""

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _print(msg: str, dry_run: bool = False) -> None:
    prefix = "[dry-run] " if dry_run else ""
    print(f"{prefix}{msg}")


def _copy_item(src: Path, dst: Path, is_dir: bool, force: bool, dry_run: bool) -> bool:
    """Copy src -> dst. Returns True if copied / would copy."""
    if dst.exists() and not force:
        print(f"  skipped  {dst}  (already exists; use --force to overwrite)")
        return False
    if dry_run:
        action = "copy dir " if is_dir else "copy file"
        _print(f"  {action}  {src}  ->  {dst}", dry_run=True)
        return True
    dst.parent.mkdir(parents=True, exist_ok=True)
    if is_dir:
        if dst.exists():
            shutil.rmtree(dst)
        shutil.copytree(src, dst)
    else:
        shutil.copy2(src, dst)
    print(f"  OK  {dst}")
    return True


def _write_config(target: Path, tracker: str, force: bool, dry_run: bool, preserve_existing: bool = False) -> bool:
    """Write .sdlc/config.yaml. Returns True if written / would write, False if skipped."""
    cfg = target / ".sdlc" / "config.yaml"
    content = CONFIG_YAML_LOCAL if tracker == "local" else CONFIG_YAML_GITHUB
    if cfg.exists() and (preserve_existing or not force):
        reason = "preserved during upgrade; use --reset-config to overwrite" if preserve_existing else "already exists; use --force to overwrite"
        print(f"  skipped  .sdlc/config.yaml  ({reason})")
        return False
    if dry_run:
        _print(f"  write    .sdlc/config.yaml  (tracker: {tracker})", dry_run=True)
        return True
    cfg.parent.mkdir(parents=True, exist_ok=True)
    cfg.write_text(content, encoding="utf-8")
    print(f"  OK  .sdlc/config.yaml  (tracker: {tracker})")
    return True


def _ensure_gitignore(target: Path, dry_run: bool) -> bool:
    """Idempotently add SDLCOrchestrAI client/report ignore entries to .gitignore."""
    gi = target / ".gitignore"
    existing_text = ""
    existing_lines = set()
    if gi.is_file():
        existing_text = gi.read_text(encoding="utf-8", errors="replace")
        existing_lines = {line.strip() for line in existing_text.splitlines()}
    missing = [entry for entry in GITIGNORE_ENTRIES if entry not in existing_lines]
    if not missing:
        print("  skipped  .gitignore  (already contains SDLCOrchestrAI entries)")
        return False
    if dry_run:
        _print(f"  update   .gitignore  (+{len(missing)} SDLCOrchestrAI ignore entries)", dry_run=True)
        return True
    block_lines = ["", "# SDLCOrchestrAI (auto-generated client skills & scan reports)"] + missing
    prefix = existing_text.rstrip("\r\n")
    new_text = (prefix + "\n" if prefix else "") + "\n".join(block_lines).lstrip("\n") + "\n"
    gi.parent.mkdir(parents=True, exist_ok=True)
    gi.write_text(new_text, encoding="utf-8")
    print(f"  OK  .gitignore  (+{len(missing)} SDLCOrchestrAI ignore entries)")
    return True


def _post_install_checklist(target: Path) -> None:
    scripts_prefix = "python scripts/sdlc.py"
    if sys.platform == "win32":
        scripts_prefix = "python scripts\\sdlc.py"
    version = "unknown"
    try:
        version = (target / "VERSION").read_text(encoding="utf-8").strip() or "unknown"
    except Exception:
        pass
    print()
    print("=" * 60)
    print(f"  SDLCOrchestrAI {version} installed successfully!")
    print("=" * 60)
    print()
    print("Next steps:")
    print(f"  cd {target}")
    print(f"  {scripts_prefix} check-env        # verify prerequisites")
    print(f"  {scripts_prefix} sync-skills      # sync skills to your AI client")
    print()
    print("Then open your AI client in this repository and ask:")
    print('  "Which sdlc- skills do you have available?"')
    print()
    print("Full walkthrough: https://github.com/rishikesh-net/sdlc-orchestrai/blob/release/GETTING_STARTED.md")


# ---------------------------------------------------------------------------
# Install from local source (clone scenario)
# ---------------------------------------------------------------------------


def _sync_existing_clients(target: Path) -> None:
    """Re-sync client skill folders that already exist in *target* after an upgrade."""
    import subprocess

    client_dirs = {
        "claude": target / ".claude" / "skills",
        "copilot": target / ".github" / "skills",
        "opencode": target / ".opencode" / "skills",
        "antigravity": target / ".agent" / "skills",
        "cursor": target / ".cursor" / "rules",
    }
    present = [name for name, path in client_dirs.items() if path.exists()]
    sdlc_py = target / "scripts" / "sdlc.py"
    if not present or not sdlc_py.is_file():
        return
    cmd = [sys.executable, str(sdlc_py), "sync-skills"]
    for client in present:
        cmd.extend(["--client", client])
    subprocess.run(cmd, cwd=str(target), check=False)


def _install_local(
    source: Path,
    target: Path,
    tracker: str,
    force: bool,
    dry_run: bool,
    upgrade: bool = False,
    reset_config: bool = False,
) -> int:
    print(f"\nInstalling from local source: {source}")
    print(f"Target directory:             {target}")
    if dry_run:
        print("DRY RUN - no files will be written (re-run without --dry-run to install).")
    print()
    if not dry_run:
        target.mkdir(parents=True, exist_ok=True)

    item_force = force or upgrade
    copied = 0
    skipped = 0
    missing = 0
    for src_rel, dst_rel, is_dir in PACK_ITEMS:
        src = source / src_rel
        dst = target / dst_rel
        if not src.exists():
            print(f"  missing  {src_rel}  (skipped)")
            missing += 1
            continue
        if _copy_item(src, dst, is_dir, item_force, dry_run):
            copied += 1
        else:
            skipped += 1

    if _write_config(
        target,
        tracker,
        force=force or reset_config,
        dry_run=dry_run,
        preserve_existing=upgrade and not reset_config,
    ):
        copied += 1
    else:
        skipped += 1

    if _ensure_gitignore(target, dry_run):
        copied += 1
    else:
        skipped += 1

    if dry_run:
        print()
        print(
            f"Dry run complete - no files were written. "
            f"{copied} item(s) would be copied, {skipped} skipped, {missing} missing."
        )
        print("Re-run without --dry-run to install.")
    elif copied == 0:
        print()
        print(
            "Nothing copied - all pack files already exist. "
            "Use --upgrade (preserves config) or --force to overwrite, or -t <dir> to target another folder."
        )
    else:
        if upgrade:
            _sync_existing_clients(target)
        _post_install_checklist(target)
    return 0


# ---------------------------------------------------------------------------
# Install from remote (curl / Invoke-RestMethod scenario)
# ---------------------------------------------------------------------------


def _download_tarball(url: str, dest: Path) -> None:
    print(f"Downloading {url} ...")
    with urllib.request.urlopen(url) as resp, open(dest, "wb") as f:  # noqa: S310
        shutil.copyfileobj(resp, f)


def _find_source_prefix(tf: tarfile.TarFile) -> str:
    """Return the top-level directory prefix inside the tarball."""
    names = tf.getnames()
    if names:
        return names[0].split("/")[0]
    return ""


def _install_remote(
    target: Path,
    tracker: str,
    force: bool,
    dry_run: bool,
    ref: str = "release",
    upgrade: bool = False,
    reset_config: bool = False,
) -> int:
    print("\nSDLCOrchestrAI bootstrap installer")
    print(f"Installing into: {target} (ref: {ref})\n")

    with tempfile.TemporaryDirectory() as tmp:
        tarball = Path(tmp) / "sdlc-orchestrai.tar.gz"
        _download_tarball(_tarball_url(ref), tarball)

        extract_dir = Path(tmp) / "extracted"
        with tarfile.open(tarball, "r:gz") as tf:
            prefix = _find_source_prefix(tf)
            tf.extractall(extract_dir)  # noqa: S202

        source = extract_dir / prefix
        return _install_local(
            source,
            target,
            tracker,
            force,
            dry_run=dry_run,
            upgrade=upgrade,
            reset_config=reset_config,
        )


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------


def _is_remote_execution() -> bool:
    """True when run via stdin pipe (`curl ... | python -`) or `python -c`.

    When executed as a real file, `__file__` points at this script, so we install
    from the local clone. When piped or eval'd, `__file__` is absent or a marker
    such as ``<stdin>`` / ``-c``, so we must download the pack instead.
    """
    file_ref = globals().get("__file__")
    if not file_ref:
        return True
    return file_ref in ("<stdin>", "-c", "<string>")


def run(
    target: str,
    tracker: str = "local",
    dry_run: bool = False,
    force: bool = False,
    remote: Optional[bool] = None,
    ref: str = "release",
    upgrade: bool = False,
    reset_config: bool = False,
) -> int:
    """Install the pack into *target*.

    Public entry point so both `install.py` and `sdlc.py install` share one
    implementation. ``remote=None`` auto-detects the execution mode.
    """
    target_path = Path(target).resolve()
    if remote is None:
        remote = _is_remote_execution()
    if remote:
        return _install_remote(
            target_path,
            tracker,
            force,
            dry_run,
            ref=ref,
            upgrade=upgrade,
            reset_config=reset_config,
        )
    source = Path(__file__).resolve().parent
    return _install_local(
        source=source,
        target=target_path,
        tracker=tracker,
        force=force,
        dry_run=dry_run,
        upgrade=upgrade,
        reset_config=reset_config,
    )


def main() -> int:
    parser = argparse.ArgumentParser(
        description="SDLCOrchestrAI bootstrap installer",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )
    parser.add_argument(
        "--target", "-t",
        default=os.getcwd(),
        help="Target repository directory (default: current directory)",
    )
    parser.add_argument(
        "--tracker",
        choices=["local", "github"],
        default="local",
        help="Tracker mode written to .sdlc/config.yaml (default: local - no auth required)",
    )
    parser.add_argument(
        "--ref",
        default="release",
        help="Git branch, tag, or commit SHA to download in remote mode (default: release)",
    )
    parser.add_argument(
        "--dry-run", "-n",
        action="store_true",
        help="Preview only; writes nothing (re-run without --dry-run to install)",
    )
    parser.add_argument(
        "--force", "-f",
        action="store_true",
        help="Overwrite existing files (default: skip existing)",
    )
    parser.add_argument(
        "--upgrade",
        action="store_true",
        help="Overwrite pack files while preserving .sdlc/config.yaml and re-syncing existing clients",
    )
    parser.add_argument(
        "--reset-config",
        action="store_true",
        help="Also overwrite .sdlc/config.yaml during --upgrade",
    )
    args = parser.parse_args()

    return run(
        target=args.target,
        tracker=args.tracker,
        dry_run=args.dry_run,
        force=args.force,
        ref=args.ref,
        upgrade=args.upgrade,
        reset_config=args.reset_config,
    )


if __name__ == "__main__":
    sys.exit(main())
