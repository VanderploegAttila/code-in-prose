"""Generate a content-addressed local Git review and publish an approved snapshot."""

import argparse
import base64
import json
from hashlib import sha256
from html import escape
from pathlib import Path
import re
import subprocess
import sys

if __package__:
    from .export_chat import INCLUDE_TEXT, ExportError, check_path, parse_privacy, task_privacy
else:
    from export_chat import INCLUDE_TEXT, ExportError, check_path, parse_privacy, task_privacy


def git(*args):
    result = subprocess.run(
        ["git", "--no-replace-objects", *args], stdin=subprocess.DEVNULL, capture_output=True, check=True
    )
    return result.stdout


def value(*args):
    return git(*args).decode().rstrip("\r\n")


def remote_tip(url, ref):
    rows = value("ls-remote", "--refs", url, ref).splitlines()
    if not rows:
        return ""
    oid, name = rows[0].split("\t")
    if len(rows) != 1 or name != ref:
        raise ValueError("Unexpected remote reference listing.")
    return oid


def display(data):
    return escape(data.decode("utf-8", errors="backslashreplace"))


def file_summary(notes, path, old_mode, new_mode, old, new):
    if path in notes:
        lines = notes[path].splitlines()
        if not 1 <= len(lines) <= 3 or not all(line.strip() for line in lines):
            raise ValueError(f"Expected one to three nonempty summary lines for {path}.")
        return "<br>".join(escape(line) for line in lines)
    if old == new:
        return f"Changed file mode from {old_mode.decode()} to {new_mode.decode()}."
    if b"160000" in (old_mode, new_mode):
        return f"Updated Git object reference to {new[:12].decode()}."
    if old_mode == b"000000":
        size = value("cat-file", "-s", new.decode())
        return f"Added a {size}-byte file."
    counts = value("diff", "--numstat", "--no-ext-diff", "--no-textconv",
                   old.decode(), new.decode()).split("\t", 2)
    if counts[0] == "-":
        return f"Replaced binary contents ({value('cat-file', '-s', new.decode())} bytes)."
    return f"Added {counts[0]} and removed {counts[1]} lines."


TRANSCRIPT_GLOB = "docs/tasks/TASK-*-chat-*.md"
PROJECT_FILES = ":(top,glob,exclude)" + TRANSCRIPT_GLOB
CHAT_FILES = ":(top,glob)" + TRANSCRIPT_GLOB


def attachments(commit, parent, changed_files, notes, pathspec, versions=None):
    args = ["diff-tree", "--no-commit-id", "--no-renames", "-r", "--raw",
            "--no-abbrev", "-z", "--root"]
    records = git(*args, *parent, commit, "--", pathspec).split(b"\0")[:-1]
    links = []
    for header, path in zip(records[::2], records[1::2], strict=True):
        old_mode, new_mode, old, new, status = header.split()
        labels = {b"A": "Added", b"M": "Modified", b"D": "Deleted", b"T": "Type changed"}
        if changed_files is not None:
            summary = ""
            if status in (b"A", b"M", b"T"):
                summary = file_summary(notes, path.decode(errors="surrogateescape"),
                                       old_mode.lstrip(b":"), new_mode, old, new)
            changed_files[path] = labels[status], summary
        for label, mode, oid in (("before", old_mode.lstrip(b":"), old),
                                 ("after", new_mode, new)):
            if mode in (b"000000", b"160000"):
                continue
            blob = git("cat-file", "blob", oid.decode())
            if versions is not None and label == "after" and new != old:
                versions[f"{commit}:{path.decode()}"] = (oid, blob)
            data = base64.b64encode(blob).decode()
            filename = display(path.split(b"/")[-1])
            links.append(f'<li>{display(path)} ({label}) '
                         f'<a download="{filename}" href="data:application/octet-stream;base64,{data}">'
                         f'Download exact file · {len(blob)} bytes</a></li>')
    return "<details><summary>Original file versions</summary><ul>" + "".join(links) + "</ul></details>"


PRIVACY_QUESTION = ("What might the user reasonably regret making public, "
                    "even if they were comfortable discussing it with an AI?")


def privacy_notes(directory, versions, create):
    """The reviewing AI supplies the assessment. Each key identifies immutable content."""
    scope = sha256(json.dumps(sorted(versions)).encode()).hexdigest()
    path = directory / f"transcript-review-{scope}.json"
    check_path(path)
    if create and not path.exists():
        template = {key: {"reviewed": False, "findings": []} for key in versions}
        with path.open("x", encoding="utf-8") as stream:
            json.dump(template, stream, indent=2)
            stream.write("\n")
    if create:
        print(f"Local AI review notes: {path}")
    notes = json.loads(path.read_text(encoding="utf-8-sig"))
    if not isinstance(notes, dict) or notes.keys() != versions.keys():
        raise ValueError("The local privacy notes must cover exactly the listed transcript versions.")
    return notes


def permits_text(root, tip, task):
    # A local opt-out must take effect even before it has been committed.
    record = f"docs/tasks/{task}.md"
    if task_privacy(task, root) != INCLUDE_TEXT or not git("ls-tree", tip, "--", record):
        return False
    content = git("cat-file", "blob", f"{tip}:{record}").decode("utf-8-sig")
    return parse_privacy(content) == INCLUDE_TEXT


def transcript_summary(root, tip, versions, create):
    if not versions:
        return "<p>No new transcript content in this push.</p>", [], True

    notes = privacy_notes(root / ".local-review", versions, create)
    tasks, turns, paths = {}, set(), set()
    rows, passages = [], []
    pending = earlier = unresolved = 0
    for key, (oid, blob) in versions.items():
        commit, path = key.split(":", 1)
        paths.add(path)
        entry = git("ls-tree", "-z", tip, "--", path).partition(b"\t")[0].split()
        historical = not entry or entry[-1] != oid
        earlier += int(historical)
        match = re.fullmatch(r"docs/tasks/(TASK-[0-9]{4,})-chat-([1-9][0-9]*)\.md", path)
        if match:
            task, chat = match.groups()
            if task not in tasks:
                tasks[task] = permits_text(root, tip, task)
            label = f"{task} · Chat {chat}"
        else:
            tasks["Unrecognized transcript path"] = False
            label = "Unknown chat"
        text = blob.decode("utf-8", errors="replace")
        headings = list(re.finditer(r"(?m)^## Chat ([0-9]+), turn ([0-9]+)[ \t]*\r?$", text))
        by_turn = {}
        for i, heading in enumerate(headings):
            end = headings[i + 1].start() if i + 1 < len(headings) else len(text)
            number = int(heading[2])
            if number in by_turn or (match and heading[1] != chat):
                raise ValueError("Conflicting transcript turn labels. Check the outgoing versions.")
            by_turn[number] = text[heading.start():end]
            turns.add((path, number))

        note = notes[key]
        if not isinstance(note, dict) or not isinstance(note.get("findings"), list):
            raise ValueError("Each transcript review needs a findings list.")
        pending += int(note.get("reviewed") is not True)
        for item in note["findings"]:
            if not isinstance(item, dict) or not all(
                isinstance(item.get(field), str) and item[field].strip()
                for field in ("concern", "recommendation")
            ):
                raise ValueError("Each finding needs a short concern and recommendation.")
            status = item.get("status")
            if status not in ("open", "redacted", "accepted"):
                raise ValueError("Mark each finding open, redacted or accepted.")
            unresolved += int(status == "open")
            turn = item.get("turn")
            if turn is not None and (type(turn) is not int or turn not in by_turn):
                raise ValueError("A finding refers to a turn missing from that transcript version.")
            location = label + (f", turn {turn}" if turn is not None else "")
            location += f" · {commit[:12]}" + (" · earlier version" if historical else "")
            anchor = f"passage-{len(rows) + 1}"
            rows.append(f'<tr><td>{escape(item["concern"])}</td>'
                        f'<td><a href="#{anchor}">{location}</a></td>'
                        f'<td>{escape(item["recommendation"])}</td><td>{status.capitalize()}</td></tr>')
            passages.append(f'<section class="passage" id="{anchor}"><h2>{location}</h2>'
                            f'<pre>{escape(by_turn.get(turn, text))}</pre>'
                            '<a href="#privacy">Back to privacy summary</a></section>')

    blocked = [task for task, allowed in tasks.items() if not allowed]
    ready = not (blocked or pending or unresolved)
    summary = ['<section id="privacy"><h2>AI transcript privacy review</h2>',
               f'<p>{PRIVACY_QUESTION}</p>',
               f'<p>Chats: {len(paths)} · Distinct numbered turns: {len(turns)} · '
               f'Outgoing versions: {len(versions)} · Earlier versions: {earlier}</p>']
    if blocked:
        summary.append(f'<p class="warning">Transcript export prohibited or unconfirmed for '
                       f'{", ".join(blocked)}. Check the local and committed task records.</p>')
    if pending:
        summary.append(f'<p class="warning">AI inspection incomplete. Versions awaiting review: {pending}.</p>')
    if rows:
        summary.extend(['<table><thead><tr><th>Potential concern</th><th>Location</th>'
                        '<th>Recommendation</th><th>Status</th></tr></thead><tbody>',
                        *rows, '</tbody></table>'])
    elif ready:
        summary.append('<p>The AI flagged no concerns in these versions.</p>')
    if unresolved:
        summary.append(f'<p class="warning">Push blocked. Findings awaiting your decision: {unresolved}.</p>')
    elif not ready:
        summary.append('<p class="warning">Push blocked until the privacy review is complete.</p>')
    else:
        summary.append('<p>AI review complete. No outstanding findings. Push approval still required.</p>')
    summary.append('<a href="#chat-transcripts">Inspect transcript history</a></section>')
    return "".join(summary), passages, ready


def review_page(url, ref, old, tip, notes, root, create):
    if old == tip:
        raise ValueError("The destination already points to this commit.")
    main_tip = remote_tip(url, "refs/heads/main")
    if main_tip:
        try:
            git("cat-file", "-e", f"{main_tip}^{{commit}}")
        except subprocess.CalledProcessError as exc:
            raise ValueError("The latest main commit is missing locally. Run 'git fetch origin main', "
                             "then generate a fresh review for approval.") from exc
    published = [f"^{oid}" for oid in (old, main_tip) if oid]
    commits = value("rev-list", "--reverse", "--topo-order", tip, *published).splitlines()
    if git("rev-list", "--full-history", "-1", tip, *published, "--", ":(top).local-review"):
        raise ValueError("Outgoing history contains private .local-review files. Check earlier commits.")
    parts = ['<!doctype html><html lang="en"><meta charset="utf-8"><title>Task push review</title>',
             '<meta name="viewport" content="width=device-width,initial-scale=1">',
             '<style>body{font:16px/1.5 system-ui;max-width:1100px;margin:2rem auto;padding:0 1rem;'
             'color:#1b2b38;overflow-wrap:anywhere}a{color:#075985}summary{cursor:pointer}'
             'h1,h2{line-height:1.2}code{background:#eef3f8;padding:.1rem .3rem;border-radius:4px}'
             'pre{white-space:pre-wrap;overflow-wrap:anywhere;background:#f5f6f7;padding:1rem}'
             '.add{background:#dff4e3}.del{background:#ffe4e3}details{margin:1rem 0}'
             '#privacy,.passage{padding:1rem;border:1px solid #bccbd5;border-radius:8px;margin:1rem 0}'
             '#privacy h2{margin-top:0}#privacy>p:first-of-type{font-style:italic}'
             'table{width:100%;border-collapse:collapse;text-align:left}'
             '@media(max-width:640px){table{font-size:.9rem}#privacy{padding:.6rem}'
             '#privacy td,#privacy th{padding:.3rem}}'
             'th,td{padding:.6rem;border-bottom:1px solid #d4dce4;vertical-align:top;overflow-wrap:anywhere}'
             'th{background:#eef3f8}.warning{color:#922b19;font-weight:bold}'
             '.passage{display:none}.passage:target{display:block}</style>',
             '<h1>Task push review</h1>', f'<p>Destination <code>{escape(url)}</code> · '
             f'Branch <code>{escape(ref)}</code></p>']
    versions = {}
    summary_position = len(parts)
    if main_tip:
        # The comparison uses the same common ancestor as a pull request.
        base = value("merge-base", main_tip, tip)
    else:
        base = old or value("hash-object", "-w", "-t", "tree", "--stdin")
    heading = "Changes against main" if main_tip else "Changes before main is published"
    transcripts = []
    for section, pathspec in ((parts, PROJECT_FILES), (transcripts, CHAT_FILES)):
        changed_files = {}
        files = attachments(tip, [base], changed_files, notes.get(f"{base}..{tip}", {}), pathspec)
        if not changed_files and section is transcripts:
            continue
        section.append(f"<h2>{heading}</h2><ul>")
        for path, (label, summary) in sorted(changed_files.items()):
            section.append(f"<li>{label} · <code>{display(path)}</code>")
            if summary:
                section.append(f'<div class="file-summary">{summary}</div>')
            section.append("</li>")
        section.append("</ul>")
        net_diff = git("diff", "--no-color", "--no-ext-diff", "--no-textconv", "--no-renames",
                       "--full-index", base, tip, "--", pathspec)
        section.extend(["<details><summary>View combined diff</summary><pre>", display(net_diff),
                        "</pre></details>", files])
    if main_tip:
        parts.append(f"<p>Target main {main_tip} · Common ancestor {base}</p>")

    details = ['<p>Destination and branch</p>',
             f'<pre>{escape(url)}\n{escape(ref)}</pre><p>Expected previous commit → reviewed commit</p>',
             f'<pre>{old or "(branch absent)"} → {tip}</pre>',
             f'<p>{len(commits)} committed changes. Working-tree edits are outside this review.</p>']
    for commit in commits:
        parents = value("rev-list", "--parents", "-1", commit).split()[1:2]
        details.extend([f'<h2>{commit[:12]}</h2><pre>', display(git("cat-file", "commit", commit)),
                        '</pre>'])
        for section, pathspec in ((details, PROJECT_FILES), (transcripts, CHAT_FILES)):
            diff = git("diff-tree", "--no-commit-id", "--root", "-r", "-p", "--no-color",
                       "--no-ext-diff", "--no-textconv", "--no-renames", "--full-index",
                       *parents, commit, "--", pathspec)
            if not diff:
                continue
            if section is transcripts:
                section.append(f"<details><summary>Transcript history · {commit[:12]}</summary>")
            section.append("<pre>")
            for line in diff.splitlines(keepends=True):
                style = "add" if line.startswith(b"+") else "del" if line.startswith(b"-") else ""
                section.append(f'<span class="{style}">{display(line)}</span>')
            section.extend(["</pre>", attachments(commit, parents, None, {}, pathspec,
                                                   versions if section is transcripts else None)])
            if section is transcripts:
                section.append("</details>")
    summary, passages, ready = transcript_summary(root, tip, versions, create)
    parts.insert(summary_position, summary)
    parts.append("<details><summary>Publication history and privacy inspection</summary>")
    parts.extend(details)
    parts.append("</details>")
    if transcripts:
        parts.append('<details id="chat-transcripts"><summary>Chat transcripts</summary>')
        parts.extend(transcripts)
        parts.append("</details>")
    parts.extend(passages)
    return "".join(parts).encode("utf-8") + b"</html>\n", ready


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    commands.add_parser("review")
    push = commands.add_parser("push")
    push.add_argument("--approved-review", required=True, metavar="SHA256")
    args = parser.parse_args()
    root = Path(value("rev-parse", "--show-toplevel"))
    ref = value("symbolic-ref", "HEAD")
    if not ref.startswith("refs/heads/task/"):
        raise ValueError("Check out a local branch starting with task/ before reviewing or pushing.")
    if value("rev-parse", "--is-shallow-repository") == "true":
        raise ValueError("A full clone is required to review reachable history.")
    if Path(value("rev-parse", "--git-path", "info/grafts")).exists():
        raise ValueError("Review requires the original parent history.")
    tip = value("rev-parse", "--verify", "HEAD^{commit}")
    urls = value("remote", "get-url", "--push", "--all", "origin").splitlines()
    if len(urls) != 1:
        raise ValueError("A reviewed push requires exactly one destination.")
    url = urls[0]
    old = remote_tip(url, ref)
    if old:
        git("merge-base", "--is-ancestor", old, tip)
    directory = root / ".local-review"
    check_path(directory)
    git("-C", str(root), "check-ignore", "-q", "--", ".local-review/")
    if git("-C", str(root), "ls-files", "--", ".local-review"):
        raise ValueError("Keep .local-review/ private and untracked.")
    if args.action == "review":
        directory.mkdir(mode=0o700, exist_ok=True)
    notes_file = directory / "file-summaries.json"
    notes = json.loads(notes_file.read_text(encoding="utf-8-sig")) if notes_file.exists() else {}
    page, ready = review_page(url, ref, old, tip, notes, root, args.action == "review")
    digest = sha256(page).hexdigest()
    output = directory / f"{digest}.html"
    check_path(output)
    if args.action == "review":
        git("-C", str(root), "check-ignore", "--", f".local-review/{output.name}")
        output.write_bytes(page)
        if not ready:
            print("Push blocked. Resolve the transcript privacy review first.")
        print(f"Review file: {output}\nReview SHA-256: {digest}")
        return
    if not re.fullmatch("[a-f0-9]{64}", args.approved_review) or digest != args.approved_review:
        raise ValueError("The current review differs from the approved review. Generate a fresh review.")
    if output.read_bytes() != page:
        raise ValueError("The saved review has changed. Generate a fresh review.")
    if not ready:
        raise ValueError("Push blocked. Resolve the transcript privacy review first.")
    git("push", "--no-follow-tags", "--recurse-submodules=no",
        f"--force-with-lease={ref}:{old}", url, f"{tip}:{ref}")
    actual = remote_tip(url, ref)
    print(f"Approved: {tip}\nRemote:   {actual or '(branch absent)'}")
    if actual != tip:
        raise ValueError("Push sent, but remote verification differs. Inspect the destination.")


if __name__ == "__main__":
    try:
        main()
    except subprocess.CalledProcessError as exc:
        sys.exit(exc.stderr.decode(errors="replace").strip() or "Git check failed. Verify branch ancestry and Git exclusions.")
    except (OSError, ValueError, ExportError) as exc:
        sys.exit(str(exc))
