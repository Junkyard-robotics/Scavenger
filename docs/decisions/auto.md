# Decisions taken without asking

Defaults taken during the build (PRD section 0.2): what, why, how to undo.

## A1 — The literature study is not in this repository
**What.** The PRD lists `Junkyard_Donor_Literature_Learnings.md` as a companion to copy into `docs/spec/`. The file supplied was a literature study under another name. It is kept in the private research repository instead.
**Why.** It links to the places where hacks were discovered, which invariant S10 keeps out of this repository. It is background only.
**Undo.** Remove those links and add the file to `docs/spec/`.
