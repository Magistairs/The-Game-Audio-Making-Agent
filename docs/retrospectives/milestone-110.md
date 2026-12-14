# Retrospective: milestone #110 (M2, adaptive music)

Scope: aligned layers and variants from one score, plus measurement, picture, lint and credits.

## What worked

- The core of the epic landed in small PRs: `LAYERS` grouping (#122), `--transpose` (#124),
  one loop per layer summing back to the full loop (#125), the `music-adaptive` process (#128)
  and its real-use test in an empty sample project (#181).
- No failed or blocked headless run in the last window: 24 runs on Claude, 0 failures, 0
  cross-review rejections, 0 quota stops or waits (parallelism 2).
- CI on Linux and Windows (#127) took plugin validation off the agents.
- The designer's sync PRs (#160, #175, #191) kept the design docs in step with merged work.

## What slowed the agents

- **Merge conflicts on shared docs.** The runner sent PRs back to `status:ready` three times
  for base conflicts: #179 on `docs/design/product.md` and `scripts/measure.py`, #185 on
  `docs/licence-manifest.md` and then on `docs/design/tests.md` (against sync PR #191).
  #188 kept feature PRs out of `product.md`; this gate extends that rule to `tests.md`
  (`docs/design/stack.md`, rules for the implementer).
- **Tickets that need Opus inline.** #140 and #148 (skills that talk with the user) cannot go
  to unattended Sonnet; the implementer stopped on #140 twice (#176, #183, both refused as
  routing gaps). They go back to the runner with `floor:top` (#140 now has PR #205).
- **Late review feedback.** PR #185 (rebuild.py, #154) came back from human review for its
  exit codes, then hit two base conflicts in a row.
- **Refused shell calls.** Each of the 3 playtester runs had a refused `git grep` with a
  double-quoted regex holding `|` or `(` and several paths; one ran `pytest -v` instead of
  the exact headless command. These come from the runner's allowlist and prompts, not from
  this repository, and cost a turn each.
- **Security sweep cost.** 54 turns on average (2 runs), twice any other role; worth
  watching on the next sweeps.

## Carry into the next milestone

- Keep shared design docs to the designer's sync; feature PRs document in the skill or in
  `docs/<name>.md`.
- Send skill-prose tickets to the runner with `floor:top`, never to Sonnet; keep a human-run
  session for tickets where the human must give something (a taste choice, a listening check).
