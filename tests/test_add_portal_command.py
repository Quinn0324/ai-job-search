"""Guards for /add-portal against the portal skills it is meant to clone.

/add-portal told the generator to declare
`allowed-tools: Bash(bun run skills/<name>/cli/src/cli.ts *)`, while every
shipped portal skill declares `.agents/skills/<name>/...` - the command /scrape
actually runs. lint_skills.py accepts both spellings (it also resolves targets
under `.agents/`), so only a comparison against the shipped skills catches it.
The same step never mentioned that pre-approving the new CLI takes an entry in
both .claude/settings.json and tools/security_guards.py, and CI fails a
settings entry the guard does not list.

The expected values are derived from the shipped skills and the guard, never
copied, so a deliberate change to the convention moves both sides together.
"""

import importlib.util
import re
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
ADD_PORTAL = REPO / ".claude" / "commands" / "add-portal.md"
PORTAL_SKILLS = sorted((REPO / ".agents" / "skills").glob("*/SKILL.md"))

ALLOWED_TOOLS_LINE = re.compile(r"^allowed-tools:\s*(?P<value>.+)$", re.MULTILINE)


def load_tool(name):
    spec = importlib.util.spec_from_file_location(f"_{name}", REPO / "tools" / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def shipped_allowed_tools_templates():
    """Each shipped portal's allowed-tools value with its own name replaced by <name>."""
    templates = {}
    for skill in PORTAL_SKILLS:
        name = skill.parent.name
        match = ALLOWED_TOOLS_LINE.search(skill.read_text(encoding="utf-8"))
        if match is None:
            raise AssertionError(f"{skill.relative_to(REPO)} declares no allowed-tools")
        templates[name] = match.group("value").strip().replace(name, "<name>")
    return templates


class TestAddPortalMatchesShippedSkills(unittest.TestCase):
    def test_shipped_portal_skills_share_one_allowed_tools_shape(self):
        templates = shipped_allowed_tools_templates()
        self.assertGreaterEqual(len(templates), 2, "no portal skills found - glob is stale")
        self.assertEqual(
            len(set(templates.values())), 1, f"shipped portal skills disagree: {templates}"
        )

    def test_add_portal_generates_the_shipped_allowed_tools_shape(self):
        template = next(iter(set(shipped_allowed_tools_templates().values())))
        spec = ADD_PORTAL.read_text(encoding="utf-8")
        self.assertIn(
            f"`allowed-tools: {template}`",
            spec,
            "/add-portal must generate the allowed-tools value every shipped portal skill uses",
        )

    def test_add_portal_names_the_permission_entry_the_guard_expects(self):
        guards = load_tool("security_guards")
        shipped = sorted(
            entry for entry in guards.ALLOWED_PERMISSIONS if ".agents/skills/" in entry
        )
        self.assertTrue(shipped, "security_guards lists no portal CLI permissions")
        name = re.search(r"\.agents/skills/([^/]+)/", shipped[0]).group(1)
        entry = shipped[0].replace(name, "<name>")
        spec = ADD_PORTAL.read_text(encoding="utf-8")
        self.assertIn(f"`{entry}`", spec)
        self.assertIn(".claude/settings.json", spec)
        self.assertIn("ALLOWED_PERMISSIONS", spec)
        self.assertIn("tools/security_guards.py", spec)


if __name__ == "__main__":
    unittest.main()
