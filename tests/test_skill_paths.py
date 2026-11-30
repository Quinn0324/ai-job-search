"""Shared state must resolve to the repository root, whoever opens it.

The job-scraper and upskill skills name their shared state with bare relative
paths, and a skill's relative paths are read against the skill's own
directory. .gitignore and security_guards.py both record that seen_jobs.json
was observed landing under .claude/skills/job-scraper/job_scraper/ - where
tools/rank_state.py, which /rank depends on, never looks, so /rank answered
"not found - run /scrape first" however often /scrape ran.
"""

import importlib.util
import re
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
SCRAPER_SKILL = REPO / ".claude" / "skills" / "job-scraper" / "SKILL.md"
UPSKILL_SKILL = REPO / ".claude" / "skills" / "upskill" / "SKILL.md"


def load_tool(name):
    spec = importlib.util.spec_from_file_location(f"_{name}", REPO / "tools" / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class TestSharedStateIsAnchoredAtTheRepoRoot(unittest.TestCase):
    # The whole paragraph that opens with the bold "Paths in this skill" lead-in.
    PATHS_NOTE = re.compile(r"^\*\*Paths in this skill\.?\*\*[^\n]*$", re.MULTILINE)

    def paths_note(self, skill):
        match = self.PATHS_NOTE.search(skill.read_text(encoding="utf-8"))
        self.assertIsNotNone(
            match, f"{skill.relative_to(REPO)} must say where its relative paths resolve"
        )
        self.assertIn("**repository root**", match.group(0))
        return match.group(0)

    def test_tools_read_the_state_file_from_the_repo_root(self):
        expected = REPO / "job_scraper" / "seen_jobs.json"
        self.assertEqual(load_tool("rank_state").STATE, expected)
        self.assertEqual(load_tool("job_key").STATE, expected)

    def test_scraper_skill_anchors_its_state_paths_at_the_repo_root(self):
        note = self.paths_note(SCRAPER_SKILL)
        for path in ("job_scraper/seen_jobs.json", "job_search_tracker.csv"):
            self.assertIn(path, note)

    def test_scraper_skill_recovers_a_state_file_stranded_in_its_directory(self):
        text = SCRAPER_SKILL.read_text(encoding="utf-8")
        self.assertIn(".claude/skills/job-scraper/job_scraper/seen_jobs.json", text)

    def test_upskill_skill_anchors_its_paths_at_the_repo_root(self):
        note = self.paths_note(UPSKILL_SKILL)
        for path in ("job_search_tracker.csv", "job_scraper/seen_jobs.json", "upskill/"):
            self.assertIn(path, note)


if __name__ == "__main__":
    unittest.main()
