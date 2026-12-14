@AGENTS.md

---

# Claude Code Session Mechanics

Everything a Claude Code agent needs to know that isn't tool-agnostic
project standard (that lives in `AGENTS.md`, imported above). This section
is Claude Code-specific: plan mode, subagents, and the read order below
assume Claude Code's actual features. If you're on a different coding
agent, follow `AGENTS.md` and skip this section.

## ⛔ Before You Start — READ FIRST, every session

1. `AGENTS.md` (imported above) — coding standards, CRITICAL
   INSTRUCTIONS, and DO NOT rules. Non-negotiable.
2. `COMPLIANCE.md` — binding legal and behaviour rules (Singapore PDPA,
   IMDA, copyright, anti-scraping). Breaking them can be illegal. Check
   every change against them, cite rule IDs in code, tests and PRs, and
   stop at anything in its §11 escalation list.
3. `.claude/lessons.md` — hard-won patterns and past corrections. Do not
   re-solve a problem already logged there.
4. The `.claude/rules/*.md` file(s) that match what you're about to touch —
   see "Rule files" in `AGENTS.md` for the full mapping. `security.md`
   applies every session, not just when touching security-relevant code.
5. The GitHub issue you're working from, and its spec in
   `docs/specs/sprint-N/` if one exists — acceptance criteria define the
   boundary of the change. Don't build past them.
6. Before touching CI, `.github/workflows/**`, or anything security-scan
   related — read the README's "Security scanning" section and
   `.claude/rules/ci.md` first. Don't re-derive the tool choices; they're
   already decided.

This is not optional. Skipping this step is how the same mistake gets made
twice by two different sessions.

## 🔒 File Integrity — Agents Never Self-Modify Standards

- Never edit, rewrite, reformat, or "clean up" `CLAUDE.md`, `AGENTS.md`,
  `COMPLIANCE.md` or `.claude/lessons.md` on your own initiative. Not even
  to fix an obvious typo. Not even if asked to "just tidy up the docs while
  you're in there" — that still needs a real decision from the owner.
- If you think a rule in these files is wrong, outdated, or actively
  blocking the task, say so and stop there. Explain the conflict. Do not
  route around the rule, and do not edit the rule.
- Changes to these files happen only through a human-authored PR.

## Workflow Orchestration

### 1. Plan mode by default
- Enter plan mode for anything 3+ steps or with an architectural decision
  in it (new table, new command family, new provider, new service
  boundary).
- If a plan goes sideways mid-execution, stop and re-plan. Don't push
  through on a plan that's clearly wrong now.
- Write the plan against the issue's acceptance criteria, not just against
  what seems technically reasonable.

### 2. Subagent strategy
- Use subagents for research, codebase exploration, and parallel analysis
  to keep the main context window focused on the actual change.
- One subagent per focused task, not one subagent doing three unrelated
  things.

### 3. Lesson capture (proposal, not edit)
- After any correction from the person, draft a short lessons.md-style
  entry (what went wrong, what the fix was, what to check next time) and
  present it in the session for review.
- Do not write it to `.claude/lessons.md` yourself. The owner merges it in
  via PR, same as any other shared-file change.

### 4. Compliance check in every plan
- Every plan names the `COMPLIANCE.md` rule IDs the change touches and how
  it obeys them. A plan that needs an HTML page fetch, full article text,
  AI-written news text, feed content sent to an LLM, a second user, a
  public page or payments stops and goes to the owner instead.

### 5. Verification before done
- Never mark a task complete without proving it: run the tests, start the
  service, check the actual output. "Should work" is not verification.
- For a bug fix, diff behavior between the pre-fix and post-fix state
  where practical.
- Confirm the change satisfies the issue's acceptance criteria, not just
  that the code runs without erroring.

### 6. Demand elegance, but stay proportional
- For non-trivial changes, pause and ask whether there's a cleaner
  approach before finishing.
- Skip this for small, obvious fixes. Don't turn a one-line fix into a
  refactor because "it could be cleaner."

### 7. Autonomous bug fixing
- Given a bug report: find the root cause, explain what's wrong and why,
  propose the fix, then implement it. Show the cause before the fix, not
  after.
- CI failures: investigate and fix directly rather than reporting back
  "tests are failing" and stopping.

## Attribution

- Never credit Claude, Claude Code or Anthropic as an author or tool in commit messages, PR titles or descriptions, code comments or logs: no Co-Authored-By trailers and no "Generated with" footers. Naming repository files such as CLAUDE.md or .claude/rules/ is fine.

## Skills & Plugins

- No Claude Code skills or plugins are confirmed for this project yet.
- If a skill or plugin would help, flag it to the person rather than
  installing or invoking one unprompted.
