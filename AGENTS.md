# AGENTS.md

Instructions for any agent working in this repository. It holds one PCB project, paddle-keyer, made and assembled by JLCPCB. It was split from the repository claude-pcb on 2026-11-13, where it was the folder `paddle-keyer/`; its history came with it.

## Before you start

1. Read `GUIDELINES.md` and `STYLE.md` in [nnamon/pcb](https://github.com/nnamon/pcb). They are binding: the process gates, the checks before ordering, naming, JLCPCB rules, bring-up, and how to write.
2. Read `README.md` and `NOTES.md` here. `NOTES.md` holds status per version, order records, bring-up results and lessons.
3. Install `pcb` (from nnamon/pcb) and run `pcb doctor` before any board work.

## Layout

This project predates `pcb new` and keeps the layout it was made with: `order/` (exactly what was sent to JLCPCB), `docs/`, `renders/`, `source/`, `design/` (scripts and check results), `firmware/`. It has no `pcb.toml`, and its review records are in the README's "Verification" section. A new MAJOR version may move to the layout `pcb new` writes; an ordered version's files never move.

## Hard rules

- Never order, or say the board is ready to order, until every check in GUIDELINES has passed or carries a written waiver in the README.
- Check the final Gerbers. After any change to exported files, read them back again.
- Gate 1 and Gate 2 reviewers are fresh agents given the files and the checks they own, not the design reasoning. Save their findings as written.
- Any change to `order/` bumps the version. An ordered version is frozen; the next change starts the next MAJOR.
- Check JLCPCB data; do not assume stock, Basic or Extended, or Economic eligibility.
- Mains, Li-ion charging, high current and RF transmit paths need review by a qualified person. Say so.

## Git

- Commit messages start with the version: `v1.0.1: widen R11 trace for 150 mA`.
- Tags are `v<x.y.z>` (firmware `fw-v<x.y.z>`), annotated, recorded in `TAGS.tsv`, never moved or deleted. In claude-pcb they were `paddle-keyer-v<x.y.z>`; documents written before the split use those names and claude-pcb's commit hashes.
- Work on a branch; merge to `main` when the stage's gate passes. Never force-push `main`.
