"""Guards for /gmail-sync's Gmail query semantics.

The command's stated intent is "skip sent/drafts - status signals come
from what employers send you". `in:inbox` does not mean that: it matches
only messages currently IN the inbox, so it also excludes every archived
message - and, self-defeatingly, the mail matched by the very
job-search label Step 3.1 hunts for, because the standard filter that
applies such a label also archives ("skip the inbox"). The correct
operators for the stated intent are `-in:sent -in:drafts` (review
finding F18, 2026-08-19). The failure mode is silent under-detection: a
missed rejection or interview invite just looks like "no updates".
"""
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
GMAIL_SYNC = REPO / ".claude" / "commands" / "gmail-sync.md"


class TestGmailQueryOperators(unittest.TestCase):
    def setUp(self):
        self.text = GMAIL_SYNC.read_text(encoding="utf-8")

    def test_query_excludes_sent_and_drafts_explicitly(self):
        self.assertIn(
            "-in:sent -in:drafts",
            self.text,
            "the query must exclude sent/drafts with negative operators, "
            "which keep archived and label-filtered mail in scope",
        )

    def test_query_never_restricts_to_the_inbox(self):
        self.assertNotIn(
            "in:inbox",
            self.text.replace("-in:sent", "").replace("-in:drafts", ""),
            "in:inbox silently drops archived mail and everything a "
            "label-and-archive filter routed past the inbox - exactly the "
            "mail the label search in Step 3.1 exists to find",
        )


class TestGmailLabelAndConnector(unittest.TestCase):
    """Two more silent under-detections, both visible in the Gmail connector's
    own tool documentation:

    - Step 3.1 kept the job-search label's `id` and Step 3.3 queried
      `label:<id>`, but search_threads matches `label:` against the label's
      display name - "Label IDs such as `Label_123` match nothing". Gmail ANDs
      bare terms, so the label search that F18 above protects either matched
      nothing or zeroed the whole query.
    - Step 0 required the tools under one prefix (`mcp__claude_ai_Gmail__*`);
      hosts expose the same connector as `mcp__Gmail__*`, where the command
      stopped with "connect Gmail" on a connected mailbox.
    """

    def setUp(self):
        self.text = GMAIL_SYNC.read_text(encoding="utf-8")

    def test_label_term_uses_the_display_name_not_the_id(self):
        self.assertNotIn("label:<id>", self.text)
        self.assertNotIn("Note its `id`", self.text)
        self.assertIn("label:<name>", self.text)

    def test_example_label_term_sits_inside_the_or_group(self):
        examples = [
            line for line in self.text.splitlines() if "newer_than:30d" in line and "label:" in line
        ]
        self.assertTrue(examples, "no example query shows where the label term goes")
        for line in examples:
            self.assertRegex(line, r'\(label:"[^"]+" OR \{')

    def test_connector_check_is_not_tied_to_one_tool_prefix(self):
        step0 = self.text.split("## Step 0", 1)[1].split("## Step 1", 1)[0]
        for needle in ("search_threads", "get_thread", "list_labels", "mcp__claude_ai_Gmail__", "mcp__Gmail__"):
            self.assertIn(needle, step0)


if __name__ == "__main__":
    unittest.main()
