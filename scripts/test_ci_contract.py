#!/usr/bin/env python3
"""Guard the repository's own canonical, stdlib-only CI entrypoint."""
from pathlib import Path
import re
import unittest

ROOT=Path(__file__).resolve().parents[1]

class CIContract(unittest.TestCase):
    def setUp(self):
        self.workflow=(ROOT/".github/workflows/checks.yml").read_text()
        self.run_lines=re.findall(r"^\s*run:\s+([^\n]+)$",self.workflow,re.M)

    def test_full_quality_gate_required(self):
        self.assertIn("python3 scripts/run_quality_gate.py",self.run_lines)
        self.assertFalse(any("run_quality_gate.py" in line and "--skip" in line
                             for line in self.run_lines))
    def test_routing_and_behavior_strict_required(self):
        self.assertIn("python3 scripts/test_routing_schema.py",self.run_lines)
        self.assertIn("python3 scripts/test_behavior_eval_guards.py",self.run_lines)
        self.assertIn("python3 scripts/score_behavior_eval.py --transcripts evals/transcripts --require-all",self.run_lines)
    def test_read_only_permission_and_pr_main_triggers(self):
        self.assertRegex(self.workflow,r"(?m)^permissions:\s*\n\s+contents: read\s*$")
        self.assertRegex(self.workflow,r"(?m)^\s+pull_request:\s*$")
        self.assertRegex(self.workflow,r"(?m)^\s+branches: \[main\]\s*$")
        self.assertNotRegex(self.workflow,r"(?m)^\s+contents: write\s*$")

    def test_incremental_scope_cannot_bypass_material_change_gate(self):
        contract=(ROOT/"AGENTS.md").read_text()
        self.assertIn("If new evidence materially changes the core thesis",contract)
        self.assertIn("the relevant full research and verification workflow",contract)
        self.assertIn("Incremental updates never weaken the evidence or risk gates",contract)
        skill=(ROOT/"skills/research-report-interpretation/SKILL.md").read_text()
        self.assertIn("material-change gate in AGENTS.md",skill)

    def test_compact_entry_retains_live_time_and_source_guards(self):
        document=(ROOT/"docs/chatgpt-conversation-instructions.md").read_text()
        for required in ("market_briefing for scheduled", "target market's timezone",
                         "quote/publish time", "model summaries are processing artifacts",
                         "rerun the relevant full research workflow", "do not access private account data"):
            with self.subTest(required=required):
                self.assertIn(required,document)

if __name__=="__main__":unittest.main(verbosity=2)
