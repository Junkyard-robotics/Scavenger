# CLAUDE.md

Guidance for coding agents. The specification is `docs/spec/Scavenger_PRD.md`;
it overrides documents 01 to 06 beside it. Defaults taken since then are in
`docs/decisions/auto.md`.

## Hard rules

1. **Never write a number from memory.** Every dimension, mass, rating or
   standard value is read from a source in the session and stored with its
   `basis` and `source`. No source: the value is `null`, and that is fine.
2. **Copy nothing**: no third-party text, image, drawing, 3D model or CAD file.
   Views are rendered from Scavenger's own geometry.
3. **No discovery sources here** (S10). Where an object or hack was found goes
   to the private research repository. Product pages, standards, papers and a
   builder's own repository are public sources.
4. **Wording** (doc 04 section 6): never describe an object or role as tested,
   proven, validated, verified, safe or certified.
5. Choices: take the simplest option that keeps the invariants and record it
   in `docs/decisions/auto.md`.
6. Policy constants live in `config/policy.yaml` only (S14).
