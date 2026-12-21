# Manage a task

A task groups work around one outcome. A verified fact is a valid outcome. One task may span several chats. A goal can motivate several tasks.

## Create or resume

Compare the request with the current outcome. Keep necessary steps together. For a separate outcome, suggest a new task and let the user decide. Preserve the current task.

**Resume an existing task.** If several tasks fit, ask which to use. For a Git task, return to its existing branch and worktree. Verify the checkout, preserve local edits and follow its [application instructions](project-initialization.md#application-files) to select the task’s methodology. Read the record, linked specifications and current approval scope. Check the [conversation privacy choice](#recording-conversation-privacy) before requesting history. Continue at the recorded phase. Never infer permission to implement from an approved design.

**Start a new task.**

1. Choose an unused ID such as `TASK-0008`. Check task records, local and remote branches and active worktrees. For work recorded in Git, [create the task branch](#new-task-branches) first.
2. Record the outcome and checks before other task edits. If the work changes code or specifications, include the record in Git. Otherwise the user may keep it local or publish the investigation and its evidence.
3. Use a fresh chat with the ID, checkout, record and next step. Link it to the user. When automatic creation is unavailable, supply those handoff details and say that a fresh chat still needs to be opened.

For a recorded task, use `docs/tasks/TASK-0008.md`. A short record can look like this.

```markdown
# TASK-0008 — Retrieve a material by UUID

**Status** — Open

## Outcome

Retrieve an item by its stable identifier after an application restart.

## Checks

- [ ] The same known identifier returns the expected item in both application lifetimes.

## Checkpoint

Specification. The rule is agreed. Review the service contract and test cases next.

## Conversation privacy

Include the reviewed transcript and timestamps.
```

Link relevant specifications, results, transcripts, timestamps and the PR as they become available. Keep the current rules in their own documents. A fact-finding task can finish with a question, finding and evidence.

## Recording conversation privacy

When creating a task, explain the [publication default](publication.md#conversation-privacy). Under `## Conversation privacy` in the task record, write exactly one of these choices on its own line.

- Default for a new task — `Include the reviewed transcript and timestamps.`
- Opt-out — `Keep only timestamps. Do not export conversation text.`

Read the record before every export. Keep the choice across pauses, handoffs and fresh checkouts. Only replace an opt-out after the user explicitly opts back in. For an older or unclear record, keep timestamps only until the user confirms their choice.

## New task branches

Start each independent task from the latest `origin/main`, even if the previous task just merged. For an empty remote, follow [first publication](publication.md#first-publication) instead.

Inspect `git status` and `git worktree list`. If another task is active or the checkout has local changes, use a [separate worktree](#concurrent-work). In either case, stop if the fetch fails. For a clean, available checkout, run these commands in order.

```sh
git fetch origin main
git switch --no-track -c task/TASK-0008 origin/main
```

Verify the task branch and confirm that `HEAD` matches the fetched commit before writing the task record.

## Concurrent work

Create the branch and its worktree together outside the main project folder. Apply the [same starting checks](#new-task-branches) and leave the current checkout in place.

```sh
git fetch origin main
git -c submodule.recurse=false worktree add --no-track -b task/TASK-0008 ../TASK-0008 origin/main
```

Use the host’s designated worktree location when required. In the new root, follow the [application’s AGENTS.md](project-initialization.md#application-files) before editing or running tests. Each task gets ordinary files under `.local/methodology/<commit>/` from the primary checkout’s submodule. Never initialize the methodology submodule inside a linked task. Keep the task’s copy out of commits and use it through review.

Isolate test databases, ports and output locations if needed. When review is requested, open that working directory in a new VS Code window, for example `code --new-window ../TASK-0008`. If unavailable, give the user the folder path. Leave the main folder and other tasks undisturbed.

## Worktree cleanup

Confirm the [merge](publication.md#closure), the task path and that no later work is pending. Check for unsaved editor changes, staged or unstaged edits and untracked files. Inspect ignored files separately. Preserve private drafts and any other evidence worth keeping outside the task folder. Only an unchanged methodology copy and its temporary archive are disposable by default.

From another checkout, run `git worktree remove TASK_PATH` using the verified task path. Confirm removal with `git worktree list`. If a check is uncertain or Git refuses, keep the worktree and report its location and the reason. Never force removal. This also applies to older worktrees with an initialized submodule.

## Pause and hand off

Use **Open** for active or available work and **Paused** for a deliberate stop. Record completed checks, the current phase and authority, unresolved decisions and the next action. On handoff save the evidence, checkpoint the intended changes locally and provide the task ID, path and next action. A new chat should be able to continue from the checkout alone. For merged and completed work follow [closure](publication.md#closure).

## Transcript checkpoints

The AI refreshes the local transcript draft and timestamps at three checkpoints.

- **Pause** — You deliberately pause the task.
- **Handoff** — Work on the task moves to another chat.
- **Publication** — The AI prepares for each [publication review](publication.md#conversation-privacy), including revisions to an open PR.

From the application worktree root, check the task’s privacy choice and run the [exporter](../tools/export_chat.py) with the task ID and chat number. Replace `METHOD` with the [directory selected at startup](project-initialization.md#application-files), either `methodology` in the primary checkout or `.local/methodology/<commit>` in a linked task.

```sh
python -B "METHOD/tools/export_chat.py" --task TASK-0008 --chat 1
```

Use the same number when resuming a chat. Give each new chat for this task the next number. The script uses `CODEX_THREAD_ID` unless you supply `--thread` with the selected local thread ID. Check that the chat belongs to this task.

- **Privacy.** The exporter independently checks `docs/tasks/TASK-0008.md` using the actual task ID. An opt-out, missing record or ambiguous choice limits retrieval to timestamps. `--timing-only` can further restrict one run. `--with-text` cannot override the record.
- **Publication.** Add `--publication` to refresh all chats registered for this task in this worktree through the [publication cutoff](publication.md#conversation-privacy). The timing draft retains reviewed timestamps for chats unavailable in this checkout. It stops if a refresh would remove reviewed turns or change known times. Nothing is uploaded.

Each successful run creates a new folder under `.local/transcripts/TASK-0008/`. Keep `private.json` local. It links private IDs to stable turn numbers and can contain unreviewed text. Earlier drafts stay local even after an opt-out. If a refresh fails, report the gap and preserve the last draft. Never treat a partial record as complete.

## Timestamps

The exporter records start and finish times in UTC. A missing time is `null` in the timing file. Use stable labels such as “Chat 1, turn 4” and keep private chat IDs out of shared records. Mark missing timestamps as unknown.

## Feedback

When the user says “Note this for the methodology,” append one bullet in their words to `.local/annoyances.md` in the application’s main checkout. Include the task and pinned version when available. Confirm the file is ignored there. All worktrees share this file. Keep the current task, the pinned submodule and published transcripts free of private feedback.
