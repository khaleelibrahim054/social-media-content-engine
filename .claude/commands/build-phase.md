Build phase $ARGUMENTS of `docs/plan.md`, unattended.

1. Read `CLAUDE.md` (all of it — especially *Autopilot mode*), `docs/spec.md`, `docs/plan.md`, `docs/decisions.md`
   and the code that already exists. Check `git log --oneline` to see what earlier phases built.
2. Write a short checklist for this phase (TodoWrite): every item from the phase text and every acceptance item.
3. Build it. Follow the Stack layout and every rule; read each generated migration; add tests as you go — every
   business rule gets a service test. Use subagents for independent pieces (tell each one the contract-per-file
   rule and the layering rules) but integrate and test their work yourself.
4. Never ask questions. Unclear → most reasonable reading of `docs/spec.md`, logged in `docs/decisions.md` as
   `Autopilot assumption`. Missing tool or an impossible item → write `autopilot/BLOCKED.md` and stop.
5. Run `autopilot/verify.sh` until it is green. Fix the code, never the convention tests (only their settings
   block, logged).
6. Before ticking: start a **separate review subagent** with no context of your work. Give it the phase text, the
   acceptance items, `CLAUDE.md` and `git diff HEAD --stat` / the changed files, and ask it to list every acceptance
   item not met and every rule broken, with file paths. Fix what it finds, re-run verify.
7. When everything is met and verify is green: tick the phase (`- [x] **Phase N — …**`), fill its *Notes* (what was
   built, files/areas changed, assumptions, anything the owner must check on the VPS), update the *State* section of
   `CLAUDE.md`. Do not commit — the loop commits.
