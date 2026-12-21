"""Export Codex turns into private, local review drafts. Never stage or publish them."""

import argparse
from contextlib import contextmanager
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
import shutil
import stat
import subprocess
import sys
import tempfile
from threading import Event, Timer


TIMEOUT = 30
INCLUDE_TEXT = "Include the reviewed transcript and timestamps."
TIMING_ONLY = "Keep only timestamps. Do not export conversation text."


class ExportError(Exception):
    """A failed export leaves the previous snapshot in place."""


def server_command():
    cli = shutil.which("codex")
    if not cli:
        raise ExportError("Install the Codex CLI or put codex on PATH.")
    return [cli, "app-server", "--listen", "stdio://"]


@contextmanager
def app_server():
    """One read-only JSON-RPC session. Never echo server data in error messages."""
    with subprocess.Popen(server_command(), stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                          stderr=subprocess.DEVNULL) as process:
        def send(message):
            process.stdin.write(json.dumps(message).encode() + b"\n")
            process.stdin.flush()

        def request(number, method, params):
            expired = Event()

            def stop():
                expired.set()
                process.kill()

            timer = Timer(TIMEOUT, stop)
            timer.start()
            try:
                send({"id": number, "method": method, "params": params})
                for line in process.stdout:
                    reply = json.loads(line)
                    if "method" in reply and "id" not in reply:
                        continue  # Unrelated server notification.
                    if reply.get("id") != number:
                        raise ExportError("Unexpected App Server response ID.")
                    if "error" in reply:
                        raise ExportError(f"{method} failed. Check the CLI version, thread and local history access.")
                    if not isinstance(reply.get("result"), dict):
                        raise ExportError("Missing App Server result.")
                    return reply["result"]
                raise ExportError("App Server stopped before the export finished.")
            finally:
                timer.cancel()
                if expired.is_set():
                    raise ExportError(f"App Server timed out during {method}.")

        try:
            request(0, "initialize", {"clientInfo": {"name": "code_in_prose", "version": "2.0.0"}})
            send({"method": "initialized", "params": {}})
            yield request
        finally:
            process.stdin.close()
            try:
                process.wait(timeout=2)
            except subprocess.TimeoutExpired:
                process.kill()


def messages(items):
    """Only user text and visible assistant messages belong in a draft."""
    result = []
    for item in items:
        if item["type"] == "userMessage":
            parts = [part["text"] if part["type"] == "text" else "[Non-text input omitted]"
                     for part in item["content"]]
            result.append(["You", "\n".join(parts)])
        elif item["type"] == "agentMessage":
            label = "AI progress" if item.get("phase") == "commentary" else "AI"
            result.append([label, item["text"]])
    return result


def read_turns(thread_id: str, *, timing_only: bool) -> list[dict]:
    view = "notLoaded" if timing_only else "full"
    params = {"threadId": thread_id, "itemsView": view, "sortDirection": "asc", "limit": 50}
    turns, ids, cursors = [], set(), set()
    with app_server() as request:
        while True:
            page = request(len(cursors) + 1, "thread/turns/list", params)
            if not isinstance(page.get("data"), list) or not page["data"]:
                raise ExportError("Missing or empty history page. Check the selected thread.")
            for raw in page["data"]:
                key = raw["id"]
                if not isinstance(key, str) or not key or key in ids:
                    raise ExportError("Invalid or repeated turn in history.")
                ids.add(key)
                start, end = raw.get("startedAt"), raw.get("completedAt")
                if any(t is not None and type(t) is not int for t in (start, end)):
                    raise ExportError("Expected Unix timestamps in seconds.")
                if start is not None and end is not None and end < start:
                    raise ExportError("A turn ends before it starts.")
                if raw["status"] not in {"completed", "inProgress", "failed", "interrupted"}:
                    raise ExportError("Unknown turn status.")
                turn = {"id": key, "start": start, "end": end, "status": raw["status"]}
                if not timing_only:
                    if raw.get("itemsView", "full") != "full" or not isinstance(raw["items"], list):
                        raise ExportError("App Server did not return full turn data.")
                    turn["messages"] = messages(raw["items"])
                turns.append(turn)
            if "nextCursor" not in page:
                raise ExportError("Missing pagination information. Cannot confirm complete history.")
            cursor = page["nextCursor"]
            if cursor is None:
                return turns
            if not isinstance(cursor, str) or not cursor or cursor in cursors:
                raise ExportError("Invalid or repeated history cursor.")
            cursors.add(cursor)
            params["cursor"] = cursor


def merge_turns(previous: list[dict], incoming: list[dict]) -> list[dict]:
    """List position is the public turn number. Never renumber a saved turn."""
    merged = [dict(turn, gap=True) for turn in previous]
    positions = {turn["id"]: i for i, turn in enumerate(previous)}
    last = -1
    for turn in incoming:
        index = positions.get(turn["id"], len(merged))
        if index <= last:
            raise ExportError("History order changed. Check the last draft before retrying.")
        last = index
        if index == len(merged):
            if merged and turn["start"] is not None and merged[-1]["start"] is not None:
                if turn["start"] < merged[-1]["start"]:
                    raise ExportError("A new turn precedes an existing turn. Check the saved chat.")
            merged.append(turn.copy())
            continue
        old = previous[index]
        updated = turn.copy()
        for field in ("start", "end"):
            if old[field] is not None:
                if turn[field] not in (None, old[field]):
                    raise ExportError(f"Conflicting timestamp for turn {index + 1}.")
                updated[field] = old[field]
        if updated["start"] is not None and updated["end"] is not None and updated["start"] > updated["end"]:
            raise ExportError(f"Conflicting start and finish for turn {index + 1}.")
        if old["status"] == "completed":
            if turn["status"] != "completed":
                raise ExportError(f"Completed turn {index + 1} changed status.")
            if old.get("messages") and turn.get("messages") and old["messages"] != turn["messages"]:
                raise ExportError(f"Conflicting text for completed turn {index + 1}.")
        if old.get("messages") and "messages" in updated and not updated["messages"]:
            updated["messages"] = old["messages"]
            updated["gap"] = True
        merged[index] = updated
    return merged


def utc(seconds):
    if seconds is None:
        return None
    return datetime.fromtimestamp(seconds, timezone.utc).isoformat().replace("+00:00", "Z")


def render_transcript(turns: list[dict], task: str, chat: int) -> str:
    lines = [f"# {task} — Chat {chat}", "", f"Through turn {len(turns)}.", ""]
    for number, turn in enumerate(turns, 1):
        lines.extend([f"## Chat {chat}, turn {number}", "",
                      f"{utc(turn['start']) or 'Unknown'} to {utc(turn['end']) or 'unknown'}"
                      f" ({turn['status']})", ""])
        if turn.get("gap"):
            lines.extend(["[History gap. Earlier draft retained.]", ""])
        if not turn.get("messages"):
            lines.extend(["[No conversation text available.]", ""])
        for label, text in turn.get("messages", []):
            lines.extend([f"**{label}**", ""])
            # Indent literal messages so embedded HTML, images and links stay inert.
            lines.extend("    " + line if line else "" for line in
                         (text or "[No text available.]").splitlines())
            lines.append("")
    return "\n".join(lines)


def render_timing(chats: dict, task: str) -> dict:
    records = []
    for chat, turns in sorted(chats.items()):
        entries = [{"turn": n, "startedAt": utc(t["start"]), "completedAt": utc(t["end"])}
                   for n, t in enumerate(turns, 1)]
        gaps = [n for n, t in enumerate(turns, 1) if t.get("gap")]
        records.append({"chat": chat, "throughTurn": len(turns), "gaps": gaps, "turns": entries})
    return {"task": task, "chats": records}


def git(*args):
    return subprocess.check_output(["git", *args], stdin=subprocess.DEVNULL,
                                   stderr=subprocess.DEVNULL).decode().strip()


def check_path(path):
    """Reject redirected paths, including Windows junctions on Python 3.10."""
    try:
        info = path.lstat()
    except FileNotFoundError:
        return
    if stat.S_ISLNK(info.st_mode) or getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT:
        raise ExportError("A private export path is a link or junction.")


def snapshot_root(task):
    if not re.fullmatch(r"TASK-[0-9]{4,}", task):
        raise ExportError("Use a task ID such as TASK-0008.")
    if not Path.cwd().samefile(git("rev-parse", "--show-toplevel")):
        raise ExportError("Run from the application worktree root.")
    root = Path(".local") / "transcripts" / task
    for path in (Path(".local"), root.parent, root):
        check_path(path)
    ignored = subprocess.run(["git", "check-ignore", "-q", "--", ".local/"]).returncode == 0
    if not ignored or git("ls-files", "--", ".local"):
        raise ExportError("Keep .local/ ignored and untracked before exporting.")
    return root


def task_privacy(task, root=Path(".")):
    """Only one unambiguous Markdown section can authorize conversation text."""
    path = root / "docs/tasks" / f"{task}.md"
    for part in (path.parent.parent, path.parent, path):
        check_path(part)
    try:
        record = path.read_text(encoding="utf-8-sig")
    except (FileNotFoundError, UnicodeDecodeError):
        return None

    return parse_privacy(record)


def parse_privacy(record):
    # An example inside a fenced block is not a privacy decision.
    sections = []
    current = None
    fence = None
    for line in record.splitlines():
        if fence:
            if line.strip().startswith(fence) and not line.strip().strip(fence[0]):
                fence = None
            continue
        marker = re.match(r" {0,3}(`{3,}|~{3,})", line)
        if marker:
            fence = marker[1]
            if current is not None:
                return None
        elif re.match(r"^#{1,2}\s", line):
            current = None
            if line.rstrip() == "## Conversation privacy":
                current = []
                sections.append(current)
        elif current is not None and line.strip():
            current.append(line.strip())
    if len(sections) != 1:
        return None
    if sections[0] == [TIMING_ONLY]:
        return TIMING_ONLY
    conflicts = (TIMING_ONLY, "Keep only timestamps and omit conversation text from Git.", "<<<<<<<", ">>>>>>>")
    if sections[0] == [INCLUDE_TEXT] and not any(item in record for item in conflicts):
        return INCLUDE_TEXT
    return None


def export_mode(task, requested):
    choice = task_privacy(task)
    if choice != INCLUDE_TEXT:
        if requested is False:
            raise ExportError("--with-text requires a recorded opt-in under '## Conversation privacy'.")
        if choice is None:
            print(f"{task} has no clear privacy choice. Using timestamps only.", file=sys.stderr)
        return True
    return bool(requested)


def load_state(root):
    versions = [int(p.name) for p in root.iterdir() if p.name.isdecimal()] if root.exists() else []
    if not versions:
        return 1, {"chats": {}, "timingOnly": False}
    latest = root / str(max(versions))
    mapping = latest / "private.json"
    check_path(latest)
    check_path(mapping)
    return max(versions) + 1, json.loads(mapping.read_text(encoding="utf-8"))


def preserve_timing(timing):
    """Carry reviewed timelines across clones without importing private state."""
    task = timing["task"]
    path = Path("docs/tasks") / f"{task}-timing.json"
    check_path(path)
    if not path.exists():
        return
    saved = json.loads(path.read_text(encoding="utf-8-sig"))
    if saved["task"] != task:
        raise ExportError("The reviewed timing file belongs to another task.")
    current = {entry["chat"]: entry for entry in timing["chats"]}
    seen = set()
    for prior in saved["chats"]:
        number = prior["chat"]
        turns = prior["turns"]
        if type(number) is not int or number < 1 or number in seen or prior["throughTurn"] != len(turns):
            raise ExportError("Inconsistent chat numbers or coverage in the reviewed timing file.")
        seen.add(number)
        # Admit only public turn numbers and UTC timestamps into the draft.
        gaps = prior["gaps"]
        if not all(type(n) is int and 1 <= n <= len(turns) for n in gaps):
            raise ExportError("Invalid gaps in the reviewed timing file.")
        entries = []
        for index, turn in enumerate(turns, 1):
            if turn["turn"] != index:
                raise ExportError("Inconsistent turn numbering in the reviewed timing file.")
            entry = {"turn": index}
            for key in ("startedAt", "completedAt"):
                value = turn[key]
                if value is not None:
                    datetime.strptime(value, "%Y-%m-%dT%H:%M:%SZ")
                entry[key] = value
            entries.append(entry)
        if number not in current:
            timing["chats"].append({"chat": number, "throughTurn": len(entries),
                                    "gaps": gaps, "turns": entries})
            print(f"Chat {number}: retained reviewed timestamps. No local history for this chat.")
            continue
        fresh = current[number]["turns"]
        if len(fresh) < len(entries):
            raise ExportError(f"Chat {number} would lose reviewed turns. Check the chat assignment.")
        for old, new in zip(entries, fresh):
            for key in ("startedAt", "completedAt"):
                if old[key] is not None and old[key] != new[key]:
                    raise ExportError(f"Chat {number} would change a reviewed timestamp. Check the chat assignment.")
    timing["chats"].sort(key=lambda entry: entry["chat"])


def save_snapshot(destination, files):
    """Make a complete draft visible at once and leave older directories intact."""
    root = destination.parent
    root.mkdir(parents=True, exist_ok=True, mode=0o700)
    with tempfile.TemporaryDirectory(dir=root) as tmp:
        draft = Path(tmp) / "draft"
        draft.mkdir(mode=0o700)
        for name, content in files.items():
            (draft / name).write_text(content, encoding="utf-8", newline="\n")
        draft.rename(destination)


def encode(data):
    return json.dumps(data, ensure_ascii=False, indent=2) + "\n"


def export(task, chat, thread_id, *, timing_only=None, publication=False):
    if chat < 1 or not thread_id or not thread_id.strip():
        raise ExportError("Supply a positive chat number and a thread ID via CODEX_THREAD_ID or --thread.")
    root = snapshot_root(task)
    version, state = load_state(root)
    chats = state["chats"]
    for label, saved in chats.items():
        if int(label) == chat and saved["thread"] != thread_id:
            raise ExportError("That chat number belongs to another thread. Check the task and chat.")
        if saved["thread"] == thread_id and int(label) != chat:
            raise ExportError(f"This thread is already registered as chat {int(label)}.")
    chats.setdefault(str(chat), {"thread": thread_id, "turns": []})
    timing_only = export_mode(task, timing_only)
    refresh_all = publication or (state["timingOnly"] and not timing_only)
    state["timingOnly"] = timing_only
    visible = {}
    for label, saved in chats.items():
        number = int(label)
        turns = saved["turns"]
        if timing_only:
            for turn in turns:
                turn.pop("messages", None)
        if refresh_all or number == chat:
            incoming = read_turns(saved["thread"], timing_only=timing_only)
            turns = saved["turns"] = merge_turns(turns, incoming)
        cutoff = len(turns)
        if publication:
            while cutoff and turns[cutoff - 1]["status"] != "completed":
                cutoff -= 1
        visible[number] = turns[:cutoff]

    timing = render_timing(visible, task)
    if publication:
        preserve_timing(timing)
    files = {"private.json": encode(state), f"{task}-timing.json": encode(timing)}
    if not timing_only:
        identifiers = {s["thread"] for s in chats.values()}
        identifiers.update(t["id"] for s in chats.values() for t in s["turns"])
        private = re.compile(r"codex://threads/[^\s)>]+" + "|" +
                             "|".join(map(re.escape, sorted(identifiers, key=len, reverse=True))))
        for number, turns in visible.items():
            text = render_transcript(turns, task, number)
            files[f"{task}-chat-{number}.md"] = private.sub("[private ID]", text)
    target = root / str(version)
    save_snapshot(target, files)
    print(f"Local draft: {target} ({'timestamps only' if timing_only else 'transcripts and timestamps'})")
    for entry in timing["chats"]:
        print(f"Chat {entry['chat']} through turn {entry['throughTurn']}.")
        if entry["gaps"]:
            print(f"History gaps at turns {entry['gaps']}. Review retained evidence.", file=sys.stderr)
    print("Review before copying. Keep private.json local.")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--task", required=True, help="e.g. TASK-0008")
    parser.add_argument("--chat", required=True, type=int, help="Stable chat number, starting at 1")
    parser.add_argument("--thread", default=os.getenv("CODEX_THREAD_ID"), help="Defaults to CODEX_THREAD_ID")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--timing-only", action="store_true", help="Restrict this export to timestamps regardless of the task record")
    mode.add_argument("--with-text", action="store_false", dest="timing_only",
                      help="Require a task record that explicitly allows conversation text")
    parser.set_defaults(timing_only=None)
    parser.add_argument("--publication", action="store_true",
                        help="Refresh all known chats through their last completed turn for local review")
    args = parser.parse_args()
    export(args.task, args.chat, args.thread, timing_only=args.timing_only, publication=args.publication)


if __name__ == "__main__":
    try:
        main()
    except ExportError as exc:
        sys.exit(str(exc))
    except subprocess.CalledProcessError:
        sys.exit("Check the application Git root and make sure /.local/ is ignored.")
    except OSError:
        sys.exit("Cannot access the Codex CLI or local draft files. Check permissions and retry.")
    except (ValueError, KeyError, TypeError, AttributeError, OverflowError):
        sys.exit("Invalid App Server response or private draft. Previous snapshots are unchanged.")
