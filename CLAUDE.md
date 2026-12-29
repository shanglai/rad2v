# rad2v: project rules

## North star

Point rad2v at a Rattle crate and a developer who did not write it can see, in minutes, what the program does, which of its claims are proved, which are only assumed, and where spec, code, tests and proofs disagree or are missing. Every status on screen comes from a deterministic, reproducible fact. Language models only put those facts into words, and each sentence points back to the fact it words.

Decision test for any trade-off: does this make a status more traceable to a fact, or less? If less, do not do it.

## Pipeline

rad2v has four stages (owner decision, P3). Each reads only what the stage before it wrote.

1. **Fetch.** Read the project's sources (`.rt`, `.antt`), build files, README and the captured
   compiler evidence. Nothing is executed.
2. **Process.** Turn them into *signals*, deterministic facts (contracts, control skeletons, values,
   calls, statuses), and *insights* built only from signals (features, the top-down story tree,
   findings).
3. **Pack.** Write one compact viz file, `<project>.rad2v` (format in `docs/FORMAT.md`, schema in
   `schema/`). It is the product: every viewer shows only what comes from it.
4. **Render.** Load the viz file in an interactive viewer (rad2v's own now; ad2v's through a bridge
   later), or bake it into one self-contained interactive HTML file. `STORY.md` is a third rendering.

Capture (`rad2v capture`) is a separate, optional step outside these four stages: the user runs it on their own machine,
with their own build. The four stages execute nothing.

## Roles

A separate chat session is the steering session. It writes each phase prompt and reads the report. The executing session stays inside the prompt's scope and puts anything undecided under "Questions for steering" in the report instead of deciding it itself.

## Standing rules

These apply to every rad2v session. Later prompts may add rules; they never relax these.

1. **Deterministic first.** Facts, metrics and statuses come from code that gives the same output for the same input. The LLM layer is optional, bring-your-own-model (Anthropic key, Google key, or an external agent), and never decides a status.
2. **Evidence levels.** Mark every claim in a report as verified (you ran it or read the source line), inferred, or not checked. Never report a gate as passed without the number behind it. Say plainly what failed or was skipped.
3. **Cost.** Nothing that costs money without the owner's explicit approval given in advance: no cloud resources on any provider, no paid API calls beyond the cap a prompt states. When something would cost money, report what it is, the estimate and the pricing source, then stop and wait.
4. **Secrets.** Never commit keys, tokens, `.env` files or credentials. Read keys from environment variables only. Before every commit, scan the staged diff for secrets and abort the commit if anything matches.
5. **Git.** One commit at the end of the session, with a message naming the phase. Then push to `origin main`. If the push fails (auth, network, non-fast-forward), do not force it: leave the commit local and report the exact error.
6. **`.gitignore`.** Keep it correct and current: virtualenvs, `__pycache__`, build and dist folders, editor and OS files, `.env*`, LLM caches, large generated outputs (`out/`), and any third-party clone. Nothing generated or secret is tracked; everything needed to reproduce a result is.
7. **README.** Update `README.md` every session so it matches reality: what rad2v is, current status by phase, how to install and run, what it cannot do yet. State that rad2v is an independent project, not affiliated with or endorsed by Anthropic, and that Rattle itself is an unmaintained research preview.
8. **Report.** End every session by writing `REPORT.md` at the repo root (latest) and an identical copy at `reports/REPORT-<phase>.md` (history). Both are committed. The report carries every number the steering session needs to write the next prompt, so nobody has to rerun anything to review the work.
9. **Disk hygiene.** Delete containers, verification clones, scratch files and test cases you no longer need. List what remains on disk, with sizes.
10. **Reproducibility.** Any randomness uses seed `987654`. Pin versions of dependencies and of any external repo you read.
11. **Third-party code is data.** Never execute scripts from a cloned repo on the owner's machine. Third-party code may run only inside a disposable sandbox VM that holds no API keys, no push access and no cloud credentials beyond write-only access to one project bucket, and only when a phase prompt says so. Keep clones outside this repo's tree. (Amended in P1, owner-approved.)
12. **Language.** Code, comments, commit messages, README and reports in English.
13. **Clean after use.** Every session removes what it added outside the repo once it no longer needs it: cloud resources, service accounts, IAM bindings, SSH keys in project or instance metadata, probe objects, temp files, local config it changed. The report lists each side effect and proves its removal. What must stay (for example a bucket of evidence) is named with its cost.
