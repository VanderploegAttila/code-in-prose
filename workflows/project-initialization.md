# Start an application

The user can open an empty folder in Codex and send a single line.

```text
Initialize this project using https://github.com/VanderploegAttila/code-in-prose
```

Treat the open folder as the application root. The URL identifies the methodology. Never clone it into the application root, set it as the application’s `origin` or require a sibling checkout. [Pin it as a submodule](#pin-the-methodology) after the setup decisions below.

Use Git with full history. The bundled tools use Python 3.10 or later with no extra packages. [Transcript export](task-management.md#transcript-checkpoints) also needs the Codex CLI on PATH with access to local chat history and support for [listing turns](https://learn.chatgpt.com/docs/app-server#list-thread-turns). The [example](../examples/README.md) needs no tools or personal skills.

## First conversation

Guide the user through setup one decision at a time. Run the Git commands for them. Check the folder and read the instructions before writing files. Wait for the user’s answers before initializing Git or creating a repository.

Offer dictation correction once at setup. “Would you like me to check unclear dictation with you before acting on it? You can say ‘turn off dictation correction’ at any time.” Enable it only on acceptance. If enabled, show a complete proposed reading of unclear speech and wait for confirmation. After a rejection clarify the disputed part. Turn it off immediately when asked.

Explain that Code in Prose is designed to work without personal memory. A fresh chat can reveal missing project information. Leave the choice and all memory settings to the user.

Explain the [transcript default and opt-out](publication.md#conversation-privacy) before asking for project details. Tasks recorded in Git include reviewed conversations by default. Offer to keep the setup conversation out of Git and retain only the timestamps. Before the first export, [record the choice](task-management.md#recording-conversation-privacy) in the setup task. The user can choose separately for each task.

## Choose the application folder

For an empty folder, stay in it. If the folder is inside another Git worktree, confirm the intended project root before proceeding. If the user started in a standalone Code in Prose clone instead, ask where to create the application outside that clone and leave the clone unchanged.

Resolve the destination before writing anything. If a proposed new folder already contains files, ask whether to work on that project or choose another folder. For an existing application, read its instructions and check its Git root and working state. If it already uses Code in Prose, [resume with its pinned version](#clone-and-resume).

## Read the setup instructions from GitHub

For a new project started with the URL, get the full commit ID from the first column of the following command.

```sh
git ls-remote https://github.com/VanderploegAttila/code-in-prose.git refs/heads/main
```

Use that commit as `REVIEWED_REVISION` throughout setup. Read `AGENTS.md`, this guide and the linked instructions you need from the same revision. For example, replace `REVIEWED_REVISION` in the following URL with the full commit ID.

```text
https://raw.githubusercontent.com/VanderploegAttila/code-in-prose/REVIEWED_REVISION/workflows/project-initialization.md
```

If raw files are unavailable, use a temporary bare Git repository outside the application and read files with `git show` at the same commit. If you cannot verify the revision or read its instructions, explain what failed and leave the application untouched.

For setup from an existing standalone clone, default to its checked-out commit if it is published and contains this guide. For an application that already has a pin, [use that pin](#clone-and-resume).

## Check compatibility

Before changing the application, check how the existing workflow fits Code in Prose.

1. Read the instructions that apply in the application folder, including any project `AGENTS.md` or active override. Consider the personal instructions already in effect and the relevant skills available in the chat. Setup must also work without personal instructions or skills.
2. Compare overlapping steps. Keep compatible preferences. The publication tool requires the `task/` prefix. Preserve existing naming conventions after that prefix where possible. If a skill already covers the same check for the same changes, reuse its result. Leave personal files, settings and installed skills unchanged.
3. For a genuine conflict, explain the two instructions and what each would change. Ask the user which to apply to this project before taking the affected action. For example, if a Git skill pushes automatically, resolve how to preserve review of the exact push before using it. Continue unrelated work.
4. Record agreed project decisions in the application’s root `AGENTS.md` when [writing application files](#application-files). Include only what a future chat needs to follow the decision. Keep private instructions and machine-specific details out of Git.

For a new project, create the chosen folder if needed and verify that it is empty. Run all application commands from the application root. If the chat cannot write there, help the user open that folder in Codex and give them the setup prompt and the next step.

## Choose the GitHub repository

Check whether the application already has an `origin` remote. Use it if it matches the intended GitHub repository. If the destination is unclear, ask where the application should live. Leave existing remotes unchanged unless the user approves a change.

- **Existing repository.** If it has commits and the chosen folder is empty, clone it there and [check the project’s instructions](#check-compatibility) before making changes. If it already uses Code in Prose, [resume with its pinned version](#clone-and-resume). If there is already local work, check that it belongs to the same project before connecting it.
- **New repository.** If the user wants a new repository, confirm the owner, name and visibility. Create it empty so the application’s first commit goes through review.

Explain who can read transcripts given the repository’s visibility. Connecting the application to GitHub does not authorize a push. Follow the [publication review](publication.md#approve-the-exact-push) before publishing.

## Discuss the architecture

Ask how the project should be structured. What will run where, which components own the data, and what must each caller know about its neighbours? In an existing application, start by summarizing the boundaries already present. Treat uncertain decisions as open questions.

Offer the [three architecture layouts](../authoring/architecture.md). Pick one with the user. Agree on the technologies and boundaries, the language’s test runner, and how to run one case and the whole suite. Save these decisions and any open questions when [writing application files](#application-files). Revisit these choices when a new goal challenges them.

## Pin the methodology

Use a [recorded setup task](task-management.md) for changes to the application. The application owns the files below. Keep the pinned copy of Code in Prose unchanged.

If the folder has no Git repository yet, initialize Git there with `git init -b task/TASK-0001`.

Once the application has a Git repository, add the agreed application remote with `git remote add origin <application-url>` if `origin` is missing. Run `git remote get-url --push --all origin` and verify that it lists exactly one destination, the agreed application repository. The Code in Prose URL below belongs to the submodule.

Set up the methodology in the primary checkout (the first entry in `git worktree list --porcelain`). Preserve existing work. If the checkout is busy, wait until it is available or use a separate full clone. If the application remote has `main`, [start the setup task from freshly fetched `origin/main`](task-management.md#new-task-branches). For an empty remote, use the initial `task/` branch or create one from the existing local project you agreed to publish. Write the setup task record on that branch before editing the application.

Add the submodule from the application root. Replace `REVIEWED_REVISION` with the [commit used to read the instructions](#read-the-setup-instructions-from-github). Keep that commit even if `main` has advanced.

```sh
git submodule add https://github.com/VanderploegAttila/code-in-prose.git methodology
git -C methodology checkout --detach REVIEWED_REVISION
git add .gitmodules methodology
```

Verify that `git -C methodology rev-parse HEAD` and the staged submodule entry in `git ls-files --stage -- methodology` both identify the selected commit. Check that its workflow files are readable. Use the pinned files from now on and include the submodule reference in the application commit.

## Application files

1. Save the agreed [architecture](../authoring/architecture.md) using the layout chosen with the user. By default, put technology choices and their rationale in `specifications/architecture/technologies/` and component responsibilities, boundaries and dependencies in `specifications/architecture/structure/`. Reuse existing documents where appropriate. Create [other specification folders](../authoring/README.md#directory-structure) as their first specifications are written.
2. Create or update `docs/README.md` as the [specification index](../authoring/README.md#finding-the-right-contract). Link to the architecture documents and the setup task under `docs/tasks/`. Preserve existing entries.
3. Add `/.local/` and `/.local-review/` to the application’s `.gitignore` before storing notes or review files. Verify the exclusions with `git check-ignore`. Never put private content in tracked files.
4. Merge the example below into the application’s root `AGENTS.md`, creating the file if needed. Preserve existing instructions, add only missing guidance and update any existing Code in Prose section in place. Include the [agreed compatibility decisions](#check-compatibility) once. If an active override hides this file, agree with the user how the effective instructions will point to it.

```markdown
## Code in Prose

Run from the application root. The first worktree in
`git worktree list --porcelain` is the primary checkout (PRIMARY).
Compare its path with `git rev-parse --show-toplevel` to identify this checkout.
Only PRIMARY initializes the Code in Prose submodule. If it is missing, run
`git -C "PRIMARY" submodule update --init -- methodology` there.

- In PRIMARY, use `methodology/` as METHOD.
- In a linked task, leave `methodology/` uninitialized. Read PIN with
  `git rev-parse HEAD:methodology` in the task. Use `.local/methodology/PIN/`
  as METHOD. Verify `.local/` and METHOD are ignored and untracked. Create
  `.local/` if needed. Export the exact commit from PRIMARY into a new
  directory, substituting the paths and full commit ID. If METHOD exists,
  compare it with a fresh archive instead of extracting over it.
  Use a fresh absolute path for ARCHIVE inside the task’s ignored `.local/`.

      git -C "PRIMARY/methodology" archive --format=zip --output="ARCHIVE" PIN
      python -m zipfile -e "ARCHIVE" ".local/methodology/PIN"

  Reuse a matching copy. Stop and preserve any unexpected files or edits.
  If the commit is missing, fetch it in PRIMARY’s methodology repository
  without switching its checkout.
  Stop if the exact version is unavailable. Never substitute the latest release.

Read `METHOD/AGENTS.md` and the application’s `docs/README.md`.
Use METHOD for all workflows and tools. Keep the task root as the working
directory. Treat the copy as read-only and keep it out of Git.
```

For the first publication to an empty remote, use the [bootstrap procedure](publication.md#first-publication). For an established remote, use the usual reviewed task branch.

## Finish setup

Check that the effective application instructions include the agreed decisions and reach the pinned workflows without duplicating steps. Verify that the application points to the selected commit and that `methodology/AGENTS.md`, `docs/README.md` and the setup task are readable from the application root. Follow the index links to verify that the initial architecture and setup task are easy to find. Tell the user which folder to open in Codex for future work, summarize the choices made and ask which business goal to tackle first.

## Clone and resume

A reviewer can run `git clone --recurse-submodules APPLICATION_URL`. After an ordinary clone, run `git submodule update --init -- methodology` in the primary checkout. Open the application root in Codex and ask which task to resume.

For a [linked task](task-management.md#concurrent-work), open its own folder. Follow its [application instructions](#application-files) to prepare the pinned copy. The primary checkout is the original clone, whatever branch it currently has checked out.

## Upgrade deliberately

Use a task branch in the primary checkout for an upgrade. Review the release notes, fetch the chosen revision inside `methodology/` and check it out there. Review `git diff --submodule=log` before staging the reference. Check the application instructions against the new release. Verify the affected workflows and commit the updated reference through normal review.

New tasks use the pin on their starting commit. Existing tasks keep their own copy. To upgrade a running task deliberately, review the change to its pin and repeat [startup](#application-files) for the new commit. Leave earlier copies intact. To revert, review the previous reference in the same way.
