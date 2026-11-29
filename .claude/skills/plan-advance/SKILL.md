---
name: plan-advance
description: Fold a landed precursor PR back into its plan file, so the plan reads fresh for what's left
argument-hint: "<plan-file-path> [merged-commit-sha]"
# merged-commit-sha is only for the rare case of folding in a precursor PR that's already
# squash-merged to origin/main. Normally omit it and this runs against the current branch
# (committed and uncommitted changes alike) relative to origin/main.
allowed-tools: Bash(git fetch *), Bash(git diff *), Bash(git show *), Bash(git merge-base *), Bash(git log *), Bash(git status), Bash(git rm *), Read, Edit, Write
---

`$ARGUMENTS` is `<plan-file-path> [merged-commit-sha]`.

This usually runs at the end of a long session, so every turn re-reads a large context. That
re-reading, not the work, is most of what this skill costs. Batch independent calls into one
turn, and don't re-fetch what's already in context.

## Scope the diff

- `merged-commit-sha` given → that precursor already squash-merged to `origin/main`. Diff is
  `git show <sha>` (plus `git show --stat <sha>` for the file list).
- Omitted (the common case) → the current branch relative to `origin/main`, whatever state it's
  in: landed commits, staged changes, unstaged changes, or any mix. Run `git fetch origin main`
  first — the local `main` is often behind, and diffing against a stale merge-base can make an
  already-landed change look unlanded. Diff is `git diff $(git merge-base origin/main HEAD)` (no
  `...HEAD` — that would drop anything not yet committed). Run `git status` too, so you know
  whether you're looking at a clean branch, a dirty one, or a mix, and say so in the report.

Do all of that in one turn: a single Bash call chaining fetch, `git status --short` and
`git diff --stat`, with the plan's `Read` beside it.

Then know the full diff, not just the stat. A follow-up commit or an uncommitted edit is where a
rename, a signature change, or a reversed decision actually happened, and the stat won't show
you that. If this conversation wrote the change and the edits are still in context (not
compacted away), you already know those hunks. Fetch only the files you didn't edit here, or
whose edits you no longer see. Leave lockfiles, snapshots and binary files out of the fetch.

## Find the seam

Match the diff's file list against the plan's first `## PR N` section, which is the next one to
land. That's almost always the one this diff implements. If the diff spans two PR sections or
only partially covers one, say so before doing anything else; don't guess silently.

A plan not in the shape `AGENTS.md` § Claude Code plans defines (PRs nested under a grouping
heading, say) is still foldable. Fold it, and say in the report that `/plan-adopt` would have
reshaped it.

## Rewrite, don't annotate

The output is a plan that reads as if freshly written for what remains — not a diff, not a
changelog, not the old plan with strikethrough. Concretely:

1. **Delete the landed PR's own section wholesale.** Its task list, its "Tests" and file-by-file
   detail — that's an instruction for work that's done. None of it belongs in a plan whose
   audience is the next PR's implementer.
2. **Carry forward only what's load-bearing.** If a decision, invariant, or rationale from that
   section still constrains a *later* PR, fold it into `## Context` or `## Decisions` — in the
   plan's own voice, not quoted from the deleted section. If nothing later depends on it, let it
   go; it's in the PR's own commit history if anyone needs it.
3. **Reconcile every reference against what actually shipped, not what was planned.** Walk
   `Context`, `Decisions`, and every remaining `## PR N` section for filenames, function names,
   types, and API shapes the diff changed — a rename, a signature that grew a parameter, a
   decision that was reversed mid-review. Check the current code before asserting a reference
   still matches; the plan is very often stale here even on small precursors. List every
   reference first, then check them all in one call, with one `grep -n` across the named
   symbols and paths, rather than one `Read` per file. Read a whole file only when the grep
   can't settle a shape.
   A follow-up commit that changed course between PR 1 and its own last commit is what future PRs
   need to see reflected — not the first-draft version.
4. **Renumber what's left starting at PR 1.** The reader implementing the next PR shouldn't have
   to know three PRs used to precede it.
5. **Keep the plan's existing density and prose style** — this file is closer to a design doc than
   a checklist (see how `## Decisions` reads: `*Rejected: ...*`, `Considered, not done: ...`). Match
   that register in whatever you add or reword; don't flatten it into bullet-point terseness.
6. **Update `## Verification`** if it named steps specific to the landed PR (e.g. a manual QA step
   for UI that PR built) — drop what's now covered by the merged PR's own tests, keep what still
   applies to what's left.

## Write it in place

"Rewrite" describes how the result reads, not how it's written. Writing the whole file back
outputs every unchanged line, and output tokens are the costly kind. So delete the landed
section by its heading range, renumber the `PR N` headings and cross-references in one scripted
pass, and `Edit` only the prose that changes. Write the whole file only when most of it changes.

## When that was the last PR

If folding this PR in leaves no `## PR N` section behind, the feature is done and so is the
plan. `git rm` the file in this same PR's diff rather than writing back a plan that is all
`Context` and no remaining work.

This is what lets plans live in the repo at all: the PR that finishes a feature is the PR that
deletes its plan, so a plan on `main` always means unfinished work. Do not archive it and do not
keep it as a record of what was built — the merged PRs are that record.

The one case worth pausing on is a plan whose follow-ups section names work someone actually
intends to do. Say so and ask. The answer is usually still to delete the plan and file those
follow-ups where work is tracked, rather than keep a husk around to hold them.

## Report

Before writing, summarize: which PR section was folded in, what got promoted into Context/Decisions
(and why it's load-bearing), and every reference you changed because the code diverged from the
plan (old → new). Then write the file and note the new PR numbering. Keep it to those items, one
line each where one line will do, and don't restate the plan's content.
