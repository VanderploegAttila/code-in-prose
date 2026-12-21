"""Offline integration tests for the reviewed push workflow."""

from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

TOOL = Path(__file__).resolve().parents[1] / "tools" / "review_push.py"


class ReviewedPushTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.repo = Path(tmp.name) / "work"
        self.repo.mkdir()
        self.remote = Path(tmp.name) / "remote.git"
        self.git("init", "--bare", str(self.remote))
        self.git("init", "-b", "task/TASK-0001")
        self.git("config", "user.name", "Example")
        self.git("config", "user.email", "example@users.noreply.github.com")
        self.git("remote", "add", "origin", str(self.remote))
        (self.repo / ".gitignore").write_text("/.local-review/\n")
        self.commit("one")

    def git(self, *args):
        return subprocess.check_output(["git", *args], cwd=self.repo, text=True).strip()

    def commit(self, content):
        (self.repo / "sample.txt").write_text(content)
        self.git("add", ".")
        self.git("commit", "-m", content)

    def tool(self, *args, ok=True):
        result = subprocess.run([sys.executable, str(TOOL), *args], cwd=self.repo,
                                text=True, capture_output=True)
        self.assertEqual(result.returncode == 0, ok, result.stderr)
        return result.stdout

    def review(self):
        output = self.tool("review")
        digest = output.splitlines()[-1].split()[-1]
        file = self.repo / ".local-review" / f"{digest}.html"
        self.assertEqual(sha256(file.read_bytes()).hexdigest(), digest)
        return digest, file

    def test_exact_push_and_incremental_update(self):
        self.git("tag", "-a", "private-tag", "-m", "excluded")
        self.git("config", "push.followTags", "true")
        digest, file = self.review()
        listing = file.read_text(encoding="utf-8").split("</ul>")[0]
        self.assertIn("Added · <code>sample.txt</code>", listing)
        (self.repo / "sample.txt").write_text("pending-only")
        self.assertNotIn("pending-only", file.read_text(encoding="utf-8"))
        self.tool("push", "--approved-review", digest)
        self.assertEqual(self.git("ls-remote", "origin").split()[0], self.git("rev-parse", "HEAD"))
        self.assertEqual(self.git("ls-remote", "--tags", "origin"), "")
        self.commit("two")
        digest, file = self.review()
        listing = file.read_text(encoding="utf-8").split("</ul>")[0]
        self.assertIn("Modified · <code>sample.txt</code>", listing)
        self.assertNotIn(".gitignore", listing)
        self.assertIn("1 committed changes", file.read_text(encoding="utf-8"))
        self.tool("push", "--approved-review", digest)
        self.assertEqual(self.git("ls-remote", "origin").split()[0], self.git("rev-parse", "HEAD"))

    def test_net_changes_against_diverged_main(self):
        base = self.git("rev-parse", "HEAD")
        self.git("switch", "-c", "main")
        (self.repo / "main-only").write_text("upstream")
        self.git("add", "main-only")
        self.git("commit", "-m", "Advance main")
        self.git("push", "origin", "main")
        self.git("switch", "task/TASK-0001")
        (self.repo / "temporary").write_text("intermediate")
        self.commit("two")
        (self.repo / "temporary").unlink()
        self.commit("three")
        tip = self.git("rev-parse", "HEAD")
        self.review()
        path = self.repo / ".local-review" / "file-summaries.json"
        notes = {f"{base}..{tip}": {"sample.txt": "Changed <one> to three."}}
        path.write_text(json.dumps(notes))
        digest, file = self.review()
        page = file.read_text(encoding="utf-8")
        self.assertNotIn(f"<h2>{base[:12]}</h2>", page)
        self.assertIn("2 committed changes", page)
        self.assertIn("diff --git a/temporary b/temporary", page)
        listing = file.read_text(encoding="utf-8").split("</ul>")[0]
        self.assertEqual(listing.count("<li>"), 1)
        self.assertIn('Modified · <code>sample.txt</code><div class="file-summary">Changed &lt;one&gt; to three.', listing)
        notes[f"{base}..{tip}"]["sample.txt"] = "Changed the sample text."
        path.write_text(json.dumps(notes))
        self.tool("push", "--approved-review", digest, ok=False)
        notes[f"{base}..{tip}"]["sample.txt"] = "One\nTwo\nThree\nFour"
        path.write_text(json.dumps(notes))
        self.tool("review", ok=False)

    def transcript_fixture(self, choice="Include the reviewed transcript and timestamps."):
        directory = self.repo / "docs/tasks"
        directory.mkdir(parents=True)
        record = directory / "TASK-0003.md"
        record.write_text("## Conversation privacy\n\n" + choice + "\n")
        transcript = directory / "TASK-0003-chat-1.md"
        transcript.write_text("## Chat 1, turn 1\n\nFirst turn\n\n## Chat 1, turn 2\n\nEarlier text\n")
        self.commit("original transcript")
        return record, transcript

    def test_transcript_privacy_summary(self):
        record, transcript = self.transcript_fixture()
        first = self.git("rev-parse", "HEAD")
        transcript.write_text("## Chat 1, turn 1\n\nFirst turn\n\n## Chat 1, turn 2\n\nEdited text\n")
        self.commit("revised transcript")
        digest, page = self.review()
        self.assertIn("AI inspection incomplete", page.read_text(encoding="utf-8"))
        self.tool("push", "--approved-review", digest, ok=False)
        notes_file, = (self.repo / ".local-review").glob("transcript-review-*.json")
        notes = json.loads(notes_file.read_text())
        self.assertEqual(len(notes), 2)
        finding = {"turn": 2, "concern": "Comment about <employer>",
                   "recommendation": "Confirm before sharing", "status": "open"}
        for key, note in notes.items():
            note["reviewed"] = True
            if key.startswith(first + ":"):
                note["findings"].append(finding)
        notes_file.write_text(json.dumps(notes))
        digest, page = self.review()
        html = page.read_text(encoding="utf-8")
        summary = html.split('<section id="privacy">')[1].split("</section>")[0]
        self.assertIn("What might the user reasonably regret making public", summary)
        self.assertIn("Distinct numbered turns: 2", summary)
        self.assertIn("Outgoing versions: 2", summary)
        self.assertIn("Earlier versions: 1", summary)
        self.assertIn("Comment about &lt;employer&gt;", summary)
        self.assertIn('href="#passage-1"', summary)
        self.assertNotIn("Earlier text", summary)
        passage = html.split('id="passage-1">')[1].split("</section>")[0]
        self.assertIn("Earlier text", passage)
        self.assertNotIn("Edited text", passage)
        self.assertNotIn("First turn", passage)
        self.tool("push", "--approved-review", digest, ok=False)
        self.assertEqual(self.git("ls-remote", "origin"), "")
        finding["status"] = "accepted"
        notes_file.write_text(json.dumps(notes))
        self.tool("push", "--approved-review", digest, ok=False)
        digest, page = self.review()
        self.assertIn("AI review complete", page.read_text(encoding="utf-8"))
        self.assertEqual(self.git("status", "--porcelain"), "")
        allowed = record.read_text()
        record.write_text("## Conversation privacy\n\nKeep only timestamps. Do not export conversation text.\n")
        self.tool("push", "--approved-review", digest, ok=False)
        record.write_text(allowed)
        self.tool("push", "--approved-review", digest)
        self.assertEqual(self.git("ls-remote", "origin").split()[0], self.git("rev-parse", "HEAD"))

    def test_opt_out_blocks_transcript_deleted_before_review(self):
        record, transcript = self.transcript_fixture("Keep only timestamps. Do not export conversation text.")
        transcript.unlink()
        self.commit("remove current copy")
        record.write_text("## Conversation privacy\n\nInclude the reviewed transcript and timestamps.\n")
        self.review()
        notes_file, = (self.repo / ".local-review").glob("transcript-review-*.json")
        notes = json.loads(notes_file.read_text())
        self.assertEqual(len(notes), 1)
        for note in notes.values():
            note["reviewed"] = True
        notes_file.write_text(json.dumps(notes))
        digest, page = self.review()
        html = page.read_text(encoding="utf-8")
        self.assertIn("Earlier versions: 1", html)
        self.assertIn("Transcript export prohibited or unconfirmed", html)
        self.tool("push", "--approved-review", digest, ok=False)
        self.assertEqual(self.git("ls-remote", "origin"), "")

    def test_private_review_notes_in_earlier_commit(self):
        folder = self.repo / ".local-review"
        folder.mkdir()
        notes = folder / "transcript-review-example.json"
        notes.write_text("{}")
        self.git("add", "-f", "--", str(notes))
        self.commit("accidentally include review notes")
        notes.unlink()
        self.commit("remove review notes")
        self.tool("review", ok=False)
        self.assertEqual(self.git("ls-remote", "origin"), "")

    def test_changed_scope_and_tampering(self):
        # The tampering checks below also apply to bytes in the transcript appendix.
        task_dir = self.repo / "docs" / "tasks"
        task_dir.mkdir(parents=True)
        (task_dir / "TASK-0003.md").write_text("## Conversation privacy\n\nInclude the reviewed transcript and timestamps.\n")
        (task_dir / "TASK-0003-chat-1.md").write_text("Transcript fixture content")
        (task_dir / "TASK-0003-timing.json").write_text("{}")
        self.commit("with evidence")
        self.review()
        notes_file, = (self.repo / ".local-review").glob("transcript-review-*.json")
        notes = json.loads(notes_file.read_text())
        for note in notes.values():
            note["reviewed"] = True
        notes_file.write_text(json.dumps(notes))
        digest, file = self.review()
        self.assertIn("The AI flagged no concerns", file.read_text(encoding="utf-8"))
        page = file.read_text(encoding="utf-8")
        main, chats = page.split('<details id="chat-transcripts"><summary>Chat transcripts</summary>')
        self.assertNotIn("Transcript fixture content", main)
        self.assertNotIn("TASK-0003-chat-1.md", main)
        self.assertIn("TASK-0003-timing.json", main)
        self.assertIn("Transcript fixture content", chats)
        self.assertIn('download="TASK-0003-chat-1.md"', chats)
        self.assertTrue(chats.rstrip().endswith("</details></html>"))
        file.write_text("modified")
        self.tool("push", "--approved-review", digest, ok=False)
        self.review()
        self.commit("two")
        self.tool("push", "--approved-review", digest, ok=False)
        digest, _ = self.review()
        self.git("push", "origin", "HEAD^:refs/heads/task/TASK-0001")
        self.tool("push", "--approved-review", digest, ok=False)
        self.assertEqual(self.git("ls-remote", "origin").split()[0], self.git("rev-parse", "HEAD^"))
        digest, _ = self.review()
        other = self.remote.with_name("other.git")
        self.git("clone", "--bare", str(self.remote), str(other))
        self.git("remote", "set-url", "origin", str(other))
        self.tool("push", "--approved-review", digest, ok=False)


if __name__ == "__main__":
    unittest.main()
