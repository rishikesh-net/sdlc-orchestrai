"""Regression and contract tests for README loopholes & hardening fixes.

Run: python -m unittest discover -s scripts/tests -v
"""

import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

import install  # noqa: E402
import sdlc  # noqa: E402
import sdlc_common  # noqa: E402


class TestYamlListParsing(unittest.TestCase):
    def test_parse_simple_yaml_reads_lists(self):
        with tempfile.TemporaryDirectory() as tmp:
            cfg = Path(tmp) / "config.yaml"
            cfg.write_text(
                "tracker: local\n"
                "security:\n"
                "  strict: false\n"
                "  exclude_paths:\n"
                "    - node_modules\n"
                "    - dist\n"
                "  scanners:\n"
                "    trivy: auto\n",
                encoding="utf-8",
            )
            for parser in (sdlc_common.parse_simple_yaml, sdlc.parse_simple_yaml):
                parsed = parser(cfg)
                self.assertEqual(parsed["tracker"], "local")
                self.assertEqual(parsed["security"]["exclude_paths"], ["node_modules", "dist"])
                self.assertEqual(parsed["security"]["scanners"]["trivy"], "auto")


class TestInstallGitignoreAndRef(unittest.TestCase):
    def test_tarball_url_supports_pinned_ref(self):
        self.assertEqual(install._tarball_url("release"), install.GITHUB_RELEASE_TARBALL)
        self.assertEqual(
            install._tarball_url("v0.1.0"),
            f"https://github.com/{install.GITHUB_REPO}/archive/v0.1.0.tar.gz",
        )

    def test_install_creates_and_preserves_gitignore_idempotently(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "app"
            target.mkdir()
            (target / ".gitignore").write_text("*.log\n", encoding="utf-8")

            rc = install.run(target=str(target), dry_run=False, remote=False)
            self.assertEqual(rc, 0)
            gi = (target / ".gitignore").read_text(encoding="utf-8")
            self.assertIn("*.log", gi)
            for entry in install.GITIGNORE_ENTRIES:
                self.assertIn(entry, gi)

            buf = io.StringIO()
            with redirect_stdout(buf):
                rc2 = install.run(target=str(target), dry_run=False, remote=False)
            self.assertEqual(rc2, 0)
            self.assertIn("Nothing copied", buf.getvalue())

    def test_upgrade_preserves_config_unless_reset_config(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "app"
            self.assertEqual(install.run(target=str(target), tracker="github", dry_run=False, remote=False), 0)
            cfg = target / ".sdlc" / "config.yaml"
            cfg.write_text("tracker: github\ngithub:\n  repo: acme/my-service\n", encoding="utf-8")

            rc = install.run(target=str(target), tracker="local", dry_run=False, remote=False, upgrade=True)
            self.assertEqual(rc, 0)
            self.assertIn("acme/my-service", cfg.read_text(encoding="utf-8"))

            rc_reset = install.run(
                target=str(target), tracker="local", dry_run=False, remote=False, upgrade=True, reset_config=True
            )
            self.assertEqual(rc_reset, 0)
            self.assertIn("tracker: local", cfg.read_text(encoding="utf-8"))


class TestPackAndSecurityGates(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="sdlc-hardening-"))
        (self.tmp / ".sdlc").mkdir()
        (self.tmp / "docs" / "requirements" / "pay" / "slices").mkdir(parents=True)
        (self.tmp / "docs" / "design" / "pay").mkdir(parents=True)
        (self.tmp / "docs" / "backlog" / "pay").mkdir(parents=True)
        (self.tmp / "docs" / "security" / "pay").mkdir(parents=True)
        (self.tmp / ".sdlc" / "config.yaml").write_text("tracker: local\n", encoding="utf-8")
        subprocess.run(["git", "init", "-q", str(self.tmp)], check=True)

        self._orig_root = sdlc.ROOT
        self._orig_sdlc_dir = sdlc.SDLC_DIR
        self._orig_config = sdlc.CONFIG_FILE
        self._orig_state = sdlc.STATE_FILE
        self._orig_handoff = sdlc.HANDOFF_FILE
        self._orig_memory = sdlc.MEMORY_DIR
        self._orig_map = sdlc.CODEBASE_MAP
        sdlc.ROOT = self.tmp
        sdlc.SDLC_DIR = self.tmp / ".sdlc"
        sdlc.CONFIG_FILE = self.tmp / ".sdlc" / "config.yaml"
        sdlc.STATE_FILE = self.tmp / ".sdlc" / "state.json"
        sdlc.HANDOFF_FILE = self.tmp / ".sdlc" / "HANDOFF.md"
        sdlc.MEMORY_DIR = self.tmp / ".sdlc" / "memory"
        sdlc.CODEBASE_MAP = self.tmp / ".sdlc" / "memory" / "codebase-map.md"

    def tearDown(self):
        sdlc.ROOT = self._orig_root
        sdlc.SDLC_DIR = self._orig_sdlc_dir
        sdlc.CONFIG_FILE = self._orig_config
        sdlc.STATE_FILE = self._orig_state
        sdlc.HANDOFF_FILE = self._orig_handoff
        sdlc.MEMORY_DIR = self._orig_memory
        sdlc.CODEBASE_MAP = self._orig_map
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_pack_mode_verify_design_and_backlog_coverage(self):
        (self.tmp / "docs" / "requirements" / "pay" / "00-index.md").write_text("# Pay\n", encoding="utf-8")
        (self.tmp / "docs" / "requirements" / "pay" / "slices" / "01-checkout.md").write_text(
            "### REQ-PAY-001\nCheckout.\n\n### REQ-PAY-002\nRefund.\n",
            encoding="utf-8",
        )
        (self.tmp / "docs" / "design" / "pay" / "00-overview.md").write_text(
            "# Architecture\n## Data Model\n## Risks\nCovers REQ-PAY-001.\n",
            encoding="utf-8",
        )
        (self.tmp / "docs" / "backlog" / "pay" / "checkout-backlog.json").write_text(
            json.dumps({
                "schema_version": 1,
                "feature": "pay",
                "items": [
                    {
                        "id": "E1-S1",
                        "type": "story",
                        "title": "Checkout",
                        "acceptance_criteria": ["Given X, When Y, Then Z"],
                        "req_refs": ["REQ-PAY-001"],
                    }
                ],
            }),
            encoding="utf-8",
        )

        # Missing REQ-PAY-002 in design and backlog must fail
        self.assertEqual(sdlc.verify_gate(gate="design", feature="pay", json_output=False), 1)
        self.assertEqual(sdlc.verify_gate(gate="backlog", feature="pay", json_output=False), 1)

        # Cover REQ-PAY-002 in slice design and slice backlog
        (self.tmp / "docs" / "design" / "pay" / "checkout.md").write_text(
            "## Component\nImplements REQ-PAY-002.\n",
            encoding="utf-8",
        )
        (self.tmp / "docs" / "backlog" / "pay" / "refund-backlog.json").write_text(
            json.dumps({
                "schema_version": 1,
                "feature": "pay",
                "items": [
                    {
                        "id": "E2-S1",
                        "type": "story",
                        "title": "Refund",
                        "acceptance_criteria": ["Given A, When B, Then C"],
                        "req_refs": ["REQ-PAY-002"],
                    }
                ],
            }),
            encoding="utf-8",
        )

        self.assertEqual(sdlc.verify_gate(gate="requirements", feature="pay"), 0)
        self.assertEqual(sdlc.verify_gate(gate="design", feature="pay"), 0)
        self.assertEqual(sdlc.verify_gate(gate="backlog", feature="pay"), 0)

    def test_security_gates_and_empty_gate_fail_when_missing(self):
        self.assertEqual(sdlc.verify_gate(gate="threat-model", feature="pay"), 1)
        self.assertEqual(sdlc.verify_gate(gate="security-review", feature="pay"), 1)
        self.assertEqual(sdlc.verify_gate(gate="design"), 1)

        (self.tmp / "docs" / "security" / "pay-threats.md").write_text(
            "# Threats\n### T-001 Spoofing\nControl: JWT\n",
            encoding="utf-8",
        )
        (self.tmp / "docs" / "security" / "pay-review.md").write_text(
            "# Security review: pay\nVerdict: Clean\n",
            encoding="utf-8",
        )
        self.assertEqual(sdlc.verify_gate(gate="threat-model", feature="pay"), 0)
        self.assertEqual(sdlc.verify_gate(gate="security-review", feature="pay"), 0)

    def test_find_story_does_not_fallback_to_example_by_default(self):
        ex_dst = self.tmp / "skills" / "sdlc-backlog-breakdown" / "templates" / "backlog.example.json"
        ex_dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(ROOT / "skills" / "sdlc-backlog-breakdown" / "templates" / "backlog.example.json", ex_dst)
        old_val = os.environ.pop("SDLC_ALLOW_EXAMPLE", None)
        try:
            story, _feat, _path = sdlc.find_story("E1-S1")
            self.assertIsNone(story)
            os.environ["SDLC_ALLOW_EXAMPLE"] = "1"
            story_ex, feat_ex, _path_ex = sdlc.find_story("E1-S1")
            self.assertIsNotNone(story_ex)
            self.assertEqual(feat_ex, "notification-preferences")
        finally:
            if old_val is None:
                os.environ.pop("SDLC_ALLOW_EXAMPLE", None)
            else:
                os.environ["SDLC_ALLOW_EXAMPLE"] = old_val

    def test_find_story_rejects_multi_feature_ambiguity(self):
        (self.tmp / "docs" / "backlog" / "alpha-backlog.json").write_text(
            json.dumps({"schema_version": 1, "feature": "alpha", "items": [{"id": "E1-S1", "type": "story", "title": "Alpha"}]}),
            encoding="utf-8",
        )
        (self.tmp / "docs" / "backlog" / "beta-backlog.json").write_text(
            json.dumps({"schema_version": 1, "feature": "beta", "items": [{"id": "E1-S1", "type": "story", "title": "Beta"}]}),
            encoding="utf-8",
        )
        story, _feat, _path = sdlc.find_story("E1-S1")
        self.assertIsNone(story)
        story_b, feat_b, _path_b = sdlc.find_story("E1-S1", feature="beta")
        self.assertIsNotNone(story_b)
        self.assertEqual(feat_b, "beta")

    def test_story_start_respects_opt_in_handoff_and_pr_body_unchecked(self):
        (self.tmp / "docs" / "backlog" / "alpha-backlog.json").write_text(
            json.dumps({
                "schema_version": 1,
                "feature": "alpha",
                "items": [{
                    "id": "E1-S1",
                    "type": "story",
                    "title": "Alpha story",
                    "acceptance_criteria": ["Given A, When B, Then C"],
                }],
            }),
            encoding="utf-8",
        )
        self.assertFalse(sdlc.STATE_FILE.exists())
        self.assertEqual(sdlc.cmd_story_start("E1-S1", feature="alpha"), 0)
        self.assertFalse(sdlc.STATE_FILE.exists())

        # When state.json exists, story start checkpoints with phase="implementation"
        sdlc.cmd_init()
        self.assertEqual(sdlc.cmd_story_start("E1-S1", feature="alpha"), 0)
        state = json.loads(sdlc.STATE_FILE.read_text(encoding="utf-8"))
        self.assertEqual(state["features"]["alpha"]["phase"], "implementation")

        # pr-body emits unchecked boxes
        buf = io.StringIO()
        with redirect_stdout(buf):
            rc = sdlc.cmd_story_pr_body("E1-S1", feature="alpha")
        self.assertEqual(rc, 0)
        self.assertIn("- [ ] Given A, When B, Then C", buf.getvalue())
        self.assertNotIn("- [x]", buf.getvalue())

    def test_verify_strict_fails_on_warnings_and_validate_warns_missing_artifact(self):
        (self.tmp / "docs" / "requirements" / "alpha.md").write_text("No IDs yet.\n", encoding="utf-8")
        self.assertEqual(sdlc.verify_gate(gate="requirements", feature="alpha", strict=False), 0)
        self.assertEqual(sdlc.verify_gate(gate="requirements", feature="alpha", strict=True), 1)

        sdlc.STATE_FILE.write_text(
            json.dumps({
                "schema_version": 1,
                "features": {
                    "alpha": {
                        "phase": "design",
                        "gates": {"design": "in-review"},
                        "artifacts": ["docs/design/missing.md"],
                    }
                },
            }),
            encoding="utf-8",
        )
        buf = io.StringIO()
        with redirect_stdout(buf):
            rc = sdlc.cmd_validate()
        self.assertEqual(rc, 0)
        self.assertIn("missing artifact", buf.getvalue())

    def test_github_adapter_infers_repo_from_git_origin(self):
        sys.path.insert(0, str(ROOT / "skills" / "sdlc-backlog-breakdown" / "scripts"))
        import backlog as backlog_mod  # noqa: E402

        subprocess.run(
            ["git", "-C", str(self.tmp), "remote", "add", "origin", "https://github.com/acme/demo-app.git"],
            check=True,
        )
        adapter = backlog_mod.GitHubAdapter(
            self.tmp,
            {"github": {"repo": "your-org/your-repo"}},
            dry=True,
        )
        self.assertEqual(adapter.repo, "acme/demo-app")
        self.assertEqual(adapter.owner, "acme")


class TestSkillSyncAndSubcommands(unittest.TestCase):
    def test_sync_skills_client_filter(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            shutil.copytree(ROOT / "skills", root / "skills")
            orig_root = sdlc.ROOT
            sdlc.ROOT = root
            try:
                rc = sdlc.cmd_sync_skills(check=False, clients=["claude"])
                self.assertEqual(rc, 0)
                self.assertTrue((root / ".claude" / "skills").is_dir())
                self.assertFalse((root / ".opencode" / "skills").exists())
                self.assertFalse((root / ".cursor" / "rules").exists())
                self.assertEqual(sdlc.cmd_sync_skills(check=True, clients=["claude"]), 0)
                skill_dirs = sorted(p for p in (root / "skills").iterdir() if p.is_dir())
                stale_skill = skill_dirs[0] / "SKILL.md"
                generated_skill = root / ".claude" / "skills" / skill_dirs[0].name / "SKILL.md"
                generated_skill.write_text(generated_skill.read_text(encoding="utf-8") + "\nlocal edit\n", encoding="utf-8")
                self.assertEqual(sdlc.cmd_sync_skills(check=True, clients=["claude"]), 1)
                generated_skill.write_text(stale_skill.read_text(encoding="utf-8"), encoding="utf-8")
                (root / ".claude" / "skills" / skill_dirs[-1].name).rename(root / ".claude" / "skills" / "missing-skill")
                self.assertEqual(sdlc.cmd_sync_skills(check=True, clients=["claude"]), 1)
            finally:
                sdlc.ROOT = orig_root

    def test_skill_docs_only_cite_existing_sdlc_subcommands(self):
        sdlc_text = (ROOT / "scripts" / "sdlc.py").read_text(encoding="utf-8")
        # Extract subparsers.add_parser("...") names + check-env aliases
        valid_cmds = set(re.findall(r'subparsers\.add_parser\(\s*"([a-z-]+)"', sdlc_text))
        valid_cmds.update({"check-env", "check", "doctor", "preflight", "soundcheck"})

        cited_re = re.compile(r"python\s+scripts/sdlc\.py\s+([a-z-]+)")
        bad = []
        for skill_md in sorted((ROOT / "skills").glob("*/SKILL.md")):
            text = skill_md.read_text(encoding="utf-8")
            for match in cited_re.finditer(text):
                cmd = match.group(1)
                if cmd not in valid_cmds:
                    bad.append(f"{skill_md.relative_to(ROOT)}: {cmd}")
        self.assertEqual(bad, [], "Unknown sdlc.py subcommands in SKILL.md:\n" + "\n".join(bad))


if __name__ == "__main__":
    unittest.main()
