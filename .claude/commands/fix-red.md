`autopilot/verify.sh` is red after phase $ARGUMENTS. The full output is in `autopilot/logs/verify-latest.log`.

1. Read the log and find the root cause of every failure (not just the first).
2. Fix the code. Never weaken, skip or delete a test, never add `# type: ignore` / `eslint-disable` / `@ts-ignore`
   or a BASELINE entry to get green, never mark tests xfail. If a convention test's *settings block* is genuinely
   wrong for the layout in `CLAUDE.md`, change only that block and log it in `docs/decisions.md`.
3. Run `autopilot/verify.sh` until green. If it cannot be made green, write `autopilot/BLOCKED.md` (failure, cause,
   what you tried, what is needed) and stop.
4. If the phase was ticked and you un-did part of it, keep the tick only if all its acceptance items still hold.
