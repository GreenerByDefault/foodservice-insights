---
name: plan-adopt
description: Bring a Claude Code plan mode plan into `.claude/plans/` under a name that will still route correctly months later
argument-hint: "[source-path] [feature-name]"
allowed-tools: Bash(ls *), Bash(cat *), Bash(head *), Read, Write, Edit
---

Plan mode writes to `~/.claude/plans/` under a name generated from the opening words of the
prompt that started it — `i-want-to-implement-kind-lovelace.md`. That name cannot route:
`AGENTS.md` § Claude Code plans has agents pick plans by filename alone, so the name *is* the
index. This skill fixes the name, puts the plan in the shape `/plan-advance` edits, and brings
it into the repo.

## Find the source

`$ARGUMENTS` may be a source path, a feature name, both, or nothing.

- Path given → use it.
- Otherwise → the plan for the work in this conversation. If plan mode wrote it this session it
  is the most recently modified file in `~/.claude/plans/` (`ls -t ~/.claude/plans/ | head -5`).
  Confirm against its `# Title` and opening paragraph before copying, and ask rather than guess
  if the newest few are all plausible.
- If the plan exists only in this conversation and was never saved, write it out directly.

## Name it

Derive the filename from the plan's `# Title`, not from the prompt that produced it: kebab-case,
articles dropped — `# The report page` → `report-page.md`. The test is whether someone handed an
unrelated task can tell from the filename alone whether this plan bears on it. Prefer the
feature's name in the product over the mechanism that implements it, and drop `plan`, `new`, and
`implement` — every file in the directory is a plan for something that does not exist yet.

A collision with an existing plan usually means the two are the same work. Say so and ask; do
not resolve it by appending a number.

## Shape it, keeping every word that matters

`AGENTS.md` § Claude Code plans defines the shape. `/plan-advance` finds the next PR, and what to
carry forward, by those headings alone, so a plan in any other shape breaks the lifecycle on its
first fold. Plan mode writes in whatever shape its conversation suggested, so restructure; don't
rewrite. Move and retitle sections, but keep their prose, decisions and `*Rejected:*` lines as
written. Restructuring must never drop content, only rehome it.

- **PRs nested or labeled differently** (`### PR 1` under a `## The app changes` heading, `## Step
  2`, `### A. …`, an execution-order list) → each becomes a top-level `## PR N: <title>` in landing
  order. Fold an execution-order list into that order instead of keeping it as its own section.
- **Background spread across sections** (`## Product`, `## Facts established`, `## Architecture`)
  → `### ` subsections of `## Context`. Settled choices go under `## Decisions`.
- **No `## Context`** → lift the plan's own opening into one. Don't write rationale the plan
  doesn't give.
- **No PR breakdown** → if the work is one PR, it's `## PR 1`. If it is clearly several, but the
  plan doesn't say where they split, propose a split and ask before writing it. Never guess.
- **Several features in one plan** (often a `## Plan files to create` section) → adopt each as its
  own file, named by the rule above, with the shared background repeated only where each one needs
  it.
- **No `## Verification`** → leave it out, and say so. Don't invent steps.

Report the source path, the new path or paths, why each name will route, and every structural
change (old heading → new heading), so they can be checked against the source.
