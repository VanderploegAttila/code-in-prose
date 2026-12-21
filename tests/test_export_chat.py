"""Offline tests. Only the Codex server is simulated. Git and the filesystem are real."""

import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

if __name__ == "__main__" and sys.argv[1:2] != ["--fake"]:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
if sys.argv[1:2] != ["--fake"]:
    from tools import export_chat as exporter


TASK = "TASK-0008"
THREAD = "private-thread-123"
ROOT = Path(".local/transcripts") / TASK
RECORD = Path("docs/tasks") / f"{TASK}.md"
ALLOW = "## Conversation privacy\n\nInclude the reviewed transcript and timestamps.\n"
OMIT = "## Conversation privacy\n\nKeep only timestamps. Do not export conversation text.\n"


def turn(n, *, pending=False):
    return {
        "id": f"private-turn-{n}", "startedAt": 1704067200 + n * 60,
        "completedAt": None if pending else 1704067220 + n * 60,
        "status": "interrupted" if pending else "completed",
        "itemsView": "full",
        "items": [
            {"type": "userMessage", "content": [{"type": "text", "text": f"Question {n}"}]},
            {"type": "reasoning", "text": "hidden fixture"},
            {"type": "agentMessage", "phase": "commentary", "text": f"Progress {n}"},
            {"type": "commandExecution", "aggregatedOutput": "tool fixture"},
            {"type": "agentMessage", "phase": "final_answer", "text": f"Answer {n}"},
        ],
    }


def fake_server(pages, view):
    """Serve one thread over stdio, checking the handshake and every cursor."""
    import time

    def receive():
        return json.loads(sys.stdin.readline())

    hello = receive()
    assert hello["method"] == "initialize"
    print(json.dumps({"id": hello["id"], "result": {}}), flush=True)
    assert receive()["method"] == "initialized"
    for index, page in enumerate(pages):
        request = receive()
        params = request["params"]
        assert request["method"] == "thread/turns/list"
        assert params["threadId"] in ("private-thread-123", "second-thread")
        assert params["sortDirection"] == "asc" and params["itemsView"] == view
        assert params.get("cursor") == (str(index) if index else None)
        if page == "stall":
            time.sleep(10)
        if page == "fail":
            reply = {"error": {"message": "private fixture"}}
        else:
            cursor = str(index + 1) if index + 1 < len(pages) else None
            reply = {"result": {"data": page, "nextCursor": cursor}}
        print(json.dumps({"method": "notification"}))
        print(json.dumps({"id": request["id"], **reply}), flush=True)


def fixture_command(*pages, timing=False):
    view = "notLoaded" if timing else "full"
    return [sys.executable, "-B", str(Path(__file__).resolve()), "--fake", json.dumps(pages), view]


def server(*pages, timing=False):
    command = fixture_command(*pages, timing=timing)
    return patch.object(exporter, "server_command", return_value=command)


class ExportTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.addCleanup(os.chdir, Path.cwd())
        os.chdir(tmp.name)
        subprocess.run(["git", "init", "-q", "-b", "main"], check=True)
        Path(".gitignore").write_text("/.local/\n")
        RECORD.parent.mkdir(parents=True)
        RECORD.write_text(ALLOW)
        previous = os.environ.get("CODEX_THREAD_ID")
        if previous is None:
            self.addCleanup(os.environ.pop, "CODEX_THREAD_ID", None)
        else:
            self.addCleanup(os.environ.__setitem__, "CODEX_THREAD_ID", previous)
        self.stdout = io.StringIO()
        self.stderr = io.StringIO()
        for name in ("stdout", "stderr"):
            capture = patch.object(sys, name, getattr(self, name))
            capture.start()
            self.addCleanup(capture.stop)

    def run_export(self, *options, thread=THREAD, chat=1):
        args = ["export_chat", "--task", TASK, "--chat", str(chat), *options]
        os.environ["CODEX_THREAD_ID"] = thread
        with patch.object(sys, "argv", args):
            exporter.main()

    def test_paged_conversation(self):
        last = turn(3)
        last["items"][0]["content"].append({"type": "localImage", "path": "private.jpg"})
        last["items"][-1]["text"] += " codex://threads/private-thread-123 private-turn-1"
        with server([turn(1), turn(2)], [last]):
            self.run_export()
        text = (ROOT / "1" / f"{TASK}-chat-1.md").read_text(encoding="utf-8")
        ordered = [f"{role} {n}" for n in (1, 2, 3) for role in ("Question", "Progress", "Answer")]
        for message in ordered:
            self.assertEqual(text.count(message), 1)
        offsets = [text.index(message) for message in ordered]
        self.assertEqual(offsets, sorted(offsets))
        self.assertIn("Non-text input omitted", text)
        public = text + (ROOT / "1" / f"{TASK}-timing.json").read_text()
        for private in ("private-thread", "private-turn", "private.jpg", "hidden fixture", "tool fixture"):
            self.assertNotIn(private, public)

    def test_recovery_and_publication_cutoff(self):
        with server([turn(1), turn(2), turn(3, pending=True)]):
            self.run_export()
        with server([turn(1), turn(3), turn(4, pending=True)]):
            self.run_export("--publication")
        draft = ROOT / "2"
        timing = json.loads((draft / f"{TASK}-timing.json").read_text())["chats"][0]
        self.assertEqual(timing["throughTurn"], 3)
        self.assertEqual(timing["gaps"], [2])
        self.assertIn("gaps", self.stderr.getvalue())
        self.assertEqual(timing["turns"][2]["completedAt"], "2024-01-01T00:03:20Z")
        text = (draft / f"{TASK}-chat-1.md").read_text(encoding="utf-8")
        self.assertEqual(text.count("Question 2"), 1)
        self.assertEqual(text.count("Question 3"), 1)
        self.assertNotIn("Question 4", text)
        self.assertIn("History gap", text)
        with server([turn(1), turn(2), turn(3), turn(4)]):
            self.run_export("--publication")
        repaired = json.loads((ROOT / "3" / f"{TASK}-timing.json").read_text())["chats"][0]
        self.assertEqual(repaired["gaps"], [])
        self.assertEqual(repaired["throughTurn"], 4)

    def test_timing_only_survives_handoff(self):
        RECORD.write_text(OMIT)
        # Even an unexpected text payload must be discarded in this mode.
        with server([turn(1)], timing=True):
            self.run_export("--timing-only")
        with server([turn(2, pending=True)], timing=True):
            self.run_export("--thread", "second-thread", chat=2)
        for file in ROOT.rglob("*.*"):
            self.assertEqual(file.suffix, ".json")
            self.assertNotIn("Question", file.read_text())
        text = (ROOT / "2" / f"{TASK}-timing.json").read_text()
        self.assertNotIn("private", text)
        first, second = json.loads(text)["chats"]
        self.assertEqual([first["chat"], second["chat"]], [1, 2])
        self.assertEqual(first["turns"][0]["startedAt"], "2024-01-01T00:01:00Z")
        self.assertIsNone(second["turns"][0]["completedAt"])
        commands = [fixture_command([turn(n)], timing=True) for n in (1, 2)]
        with patch.object(exporter, "server_command", side_effect=commands):
            self.run_export("--publication", "--thread", "second-thread", chat=2)
        latest = json.loads((ROOT / "3" / f"{TASK}-timing.json").read_text())
        self.assertEqual(latest["chats"][1]["turns"][0]["completedAt"], "2024-01-01T00:02:20Z")

    def test_no_clear_permission_never_requests_text(self):
        RECORD.unlink()
        for record in (None, "## Checkpoint\nUnspecified", ALLOW + OMIT, ALLOW + "No more exports.",
                       "~~~markdown\n" + ALLOW + "~~~\n", "## Conversation privacy\nAsk me first."):
            with self.subTest(record=record):
                if record is not None:
                    RECORD.write_text(record)
                with server([turn(1)], timing=True):
                    self.run_export()
                with patch.object(exporter, "server_command") as start:
                    with self.assertRaisesRegex(exporter.ExportError, "recorded opt-in"):
                        self.run_export("--with-text")
                    start.assert_not_called()
        self.assertFalse(list(ROOT.rglob("*.md")))
        self.assertIn("no clear privacy choice", self.stderr.getvalue())

    def test_record_overrides_old_drafts_and_flags(self):
        with server([turn(1)]):
            self.run_export()
        RECORD.write_text(OMIT)
        with patch.object(exporter, "server_command") as start:
            with self.assertRaisesRegex(exporter.ExportError, "recorded opt-in"):
                self.run_export("--with-text")
            start.assert_not_called()
        with server([turn(1)], timing=True):
            self.run_export()
        self.assertFalse(list((ROOT / "2").glob("*.md")))
        self.assertNotIn("Question", (ROOT / "2" / "private.json").read_text())
        RECORD.write_text(ALLOW)
        with server([turn(1)]):
            self.run_export("--with-text")
        self.assertTrue((ROOT / "3" / f"{TASK}-chat-1.md").exists())
        with server([turn(1)], timing=True):
            self.run_export("--timing-only")
        self.assertFalse(list((ROOT / "4").glob("*.md")))

    def test_fresh_clone_retains_privacy_and_prior_timeline(self):
        RECORD.write_text(f"# {TASK}\n\n{OMIT}\n## Checkpoint\nPaused.\n")
        with server([turn(1), turn(2)], timing=True):
            self.run_export("--publication")
        timing = RECORD.with_name(f"{TASK}-timing.json")
        timing.write_bytes((ROOT / "1" / timing.name).read_bytes())
        original = json.loads(timing.read_text())["chats"][0]
        subprocess.run(["git", "add", ".gitignore", "docs"], check=True)
        subprocess.run(["git", "-c", "user.name=Fixture", "-c", "user.email=test@example.invalid",
                        "-c", "commit.gpgSign=false", "commit", "-qm", "Recorded privacy"], check=True)
        subprocess.run(["git", "clone", "-q", ".", "fresh"], check=True)
        os.chdir("fresh")
        self.assertFalse(ROOT.exists())
        with server([turn(3)], timing=True):
            self.run_export("--publication", chat=2, thread="second-thread")
        draft = ROOT / "1"
        self.assertFalse(list(draft.glob("*.md")))
        first, second = json.loads((draft / timing.name).read_text())["chats"]
        self.assertEqual(first, original)
        self.assertEqual(second["chat"], 2)
        self.assertEqual(len(second["turns"]), 1)
        # Publication refreshes the locally registered chat 2 before the newly attached chat 1.
        commands = [fixture_command([turn(n)], timing=True) for n in (3, 1)]
        with patch.object(exporter, "server_command", side_effect=commands):
            with self.assertRaisesRegex(exporter.ExportError, "lose reviewed turns"):
                self.run_export("--publication", chat=1)
        self.assertFalse((ROOT / "2").exists())

    def test_file_isolation(self):
        original = Path("docs/tasks") / f"{TASK}-chat-1.md"
        original.write_text("Reviewed copy")
        subprocess.run(["git", "add", "--", str(original)], check=True)
        with patch.object(exporter, "read_turns") as read:
            with self.assertRaises(exporter.ExportError):
                exporter.export("../escape", 1, THREAD)
            Path(".gitignore").write_text("")
            with self.assertRaises(exporter.ExportError):
                self.run_export()
            read.assert_not_called()
        Path(".gitignore").write_text("/.local/\n")
        before = subprocess.check_output(["git", "status", "--porcelain"])
        with server([turn(1)]):
            self.run_export()
            snapshot = (ROOT / "1" / "private.json").read_bytes()
            self.run_export()
        self.assertEqual(subprocess.check_output(["git", "status", "--porcelain"]), before)
        self.assertEqual(original.read_text(), "Reviewed copy")
        self.assertEqual((ROOT / "1" / "private.json").read_bytes(), snapshot)
        with self.assertRaises(exporter.ExportError):
            self.run_export(thread="second-thread")
        with self.assertRaises(exporter.ExportError):
            self.run_export(chat=2)
        subprocess.run(["git", "add", "--force", "--", str(ROOT / "1" / "private.json")], check=True)
        with self.assertRaisesRegex(exporter.ExportError, "untracked"):
            self.run_export()

    def test_failed_refresh(self):
        with server([turn(1)]):
            self.run_export()
        original = (ROOT / "1" / "private.json").read_bytes()
        bad = turn(1)
        bad["completedAt"] += 4
        with server([bad]), self.assertRaisesRegex(exporter.ExportError, "Conflicting timestamp"):
            self.run_export()
        for bad_page, message in (("fail", "failed"), ("stall", "timed out"),
                                  ([], "empty"), ([turn(1)], "repeated")):
            with self.subTest(page=message), server([turn(1)], bad_page):
                with patch.object(exporter, "TIMEOUT", 2):
                    with self.assertRaisesRegex(exporter.ExportError, message):
                        self.run_export()
            self.assertEqual(list(ROOT.iterdir()), [ROOT / "1"])
            self.assertEqual((ROOT / "1" / "private.json").read_bytes(), original)


if __name__ == "__main__":
    if sys.argv[1:2] == ["--fake"]:
        fake_server(json.loads(sys.argv[2]), sys.argv[3])
    else:
        unittest.main()
