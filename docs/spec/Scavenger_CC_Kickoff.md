# Scavenger — Claude Code handoff

## 1. Files to give Claude Code (8)

Put all of them in the session, or commit them to `docs/spec/` in the repository first.

| Order to read | File | Role |
|---|---|---|
| 1 | `Scavenger_PRD.md` | The instructions. Overrides everything else |
| 2 | `Scavenger_01_Record_Schema.md` | Data model |
| 3 | `Scavenger_02_Robot_Role_Vocabulary.md` | Roles and their tests |
| 4 | `Scavenger_03_Port_Alignment.md` | Ports and the adapter generator |
| 5 | `Scavenger_04_Confidence_and_Gating_Policy.md` | What may be claimed |
| 6 | `Scavenger_05_Source_and_License_Audit.md` | What may be used and how |
| 7 | `Scavenger_06_Seed_Ingest_Brief.md` | The 30 objects |
| 8 | `Junkyard_Donor_Literature_Learnings.md` | Background only ("Donors" = Scavenger) |

## 2. Before you start (about 15 minutes)

- [ ] Claude Code has write access to `Junkyard-robotics/Scavenger` and `Junkyard-robotics/research`, and read access to `Junkyard-robotics/Junkyard-library`.
- [ ] It may merge its own pull requests when CI is green.
- [ ] GitHub Pages is enabled on `Scavenger`.
- [ ] Optional: a model API key stored as a repository secret, for the ingest model stage.

## 3. Prompt to paste

```text
You are building Scavenger, a Junkyard project, in the repository
https://github.com/Junkyard-robotics/Scavenger.

Read docs/spec/Scavenger_PRD.md first, in full, then the seven companion
documents it lists. The PRD overrides the companions where they differ.

Follow section 0 of the PRD exactly:
- Build the steps of section 10 in order. When a step's acceptance criteria
  pass, go to the next one without waiting for me.
- Never stop to ask. Take the default in the PRD, or the simplest option that
  keeps the invariants, and record it in docs/decisions/auto.md.
- Stop only for a broken invariant, missing credentials or permissions, or CI
  that cannot be made green after three distinct attempts. Then write
  docs/BLOCKED.md and continue with anything not blocked.
- Never write a dimension, mass, rating or standard value from memory. Read it
  from a source in this session and store its basis and source. If you cannot
  find a source, leave the value null and report it.
- Copy no third-party text, image, drawing, 3D model or CAD file.
- Discovery sources go to the private research repository only.

Start with step 0: inspect what the repository already contains, keep what is
useful, and set up the project. Then continue through step 10 and stop at the
review pack.

At the end of each step, post a short summary: what passed, what was deferred,
and any entry added to docs/decisions/auto.md.
```

## 4. What you will get back

- A preview site with the three hero objects first, then all 30.
- `docs/REVIEW_PACK.md` for one validation session at the end.
- `SEED_REPORT.md` showing, per object, how many values came from each kind of source and what stayed unknown.
- `docs/decisions/auto.md` listing every default taken and how to undo it.
