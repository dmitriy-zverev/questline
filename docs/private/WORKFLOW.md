# How we work on this repo

The project exists to make you interview-ready, not to reach feature parity with Habitica. That
means the **process** matters more than the code: you write it, you defend it, you explain it.

## The loop, per feature

1. **Plan (Monday, 20 min).** Turn the week's slice of the roadmap into 3–5 issues, each with
   acceptance criteria written as testable sentences ("replaying a rotated refresh token returns 401
   and revokes the family").
2. **Recall first (5 min).** Before opening an editor: explain last session's change out loud,
   without notes. If you can't, re-read the diff — that's the signal you didn't own it.
3. **Branch.** `feat/quest-templates`. One feature, one branch.
4. **Contract first.** Write the schema + test that must fail. Commit it (`test: ...`). A red commit
   is a checkpoint, not a mistake.
5. **Implement minimally.** Green, then refactor. No drive-by rewrites of unrelated code.
6. **`make ci` locally.** Ruff, pyright, pytest — all green before review. CI failing on a PR is a
   process bug, not a code bug.
7. **Open the PR** using the template: what / why / what I learned / one open question.
8. **Review.** I review as a senior engineer: blocking vs non-blocking comments, and at least one
   "why did you choose X over Y" question. **I do not write code in `src/` unless you are blocked
   for more than 45 minutes.** If I do, the PR records it as `pair-debugged` and you re-implement
   that piece next session without looking — that is the retry that makes it stick.
9. **Answer the review in the thread.** Written reasoning is the interview rehearsal; spoken
   reasoning is an extension of it.
10. **Merge (squash)** and append to `docs/learning-log.md`: date, what shipped, 3 things learned,
    1 thing still fuzzy.

## Non-negotiables

| Rule | Why |
|---|---|
| Every bug found gets a regression test in the same PR | Tests are the interview answer to "how do you know it works" |
| No snippet longer than ~10 lines from me | Copy-paste produces recognition, not recall |
| Each merged PR yields one interview question, answered in writing | Forces the "why" layer |
| Thursday: write 300 words explaining one thing you built into `docs/notes/` | If you can't write it, you don't know it |
| Sunday off | Burnout kills the 9-week plan, not bugs |

## Weekly rhythm (~14 h)

- **Mon** — plan, pick issues (0.5 h)
- **Tue–Fri** — 25 min algorithm warmup, then 90 min feature (≈7.5 h)
- **Sat** — 2 h SQL (sql-ex.ru), 1 h Fluent Python, 0.5 h review/cleanup
- **Fri** — 15 min: present the week's diff out loud as if to a hiring manager

## Every two weeks: mock interview (45 min, recorded)

10 min project deep-dive → 15 min SQL → 15 min Python internals → 5 min algorithm.
Recording exists so you can watch your own pauses. Watch it once, note three habits, move on.

## What "done" means for a feature

- Endpoint in the frozen contract, tested at HTTP level and at service level
- Migration + index if the schema changed
- Failure mode documented (what happens when Postgres / the LLM / the network is down)
- One line in the learning log
