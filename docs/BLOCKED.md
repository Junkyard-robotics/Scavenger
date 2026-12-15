# Blocked

Nothing below stops the rest of the library.

## The preview site is not online
**Needs a person (PRD 12.1).** In the repository settings, open Pages and choose "GitHub Actions" as the source. Then add the repository variable `SCAVENGER_PAGES` with the value `on` and run the workflow "Site". Until then the site builds in CI and can be opened locally: `uv run scavenger build && cd web && pnpm install && pnpm dev`.

## The model stage of ingest has never run
**Needs a key (PRD 12.1, optional).** Set `SCAVENGER_LLM_KEY` and `SCAVENGER_LLM_MODEL`. Without them `ingest` reads structured data and tables only, and `identify` answers `not_evaluated`. Both paths are covered with a stand-in for the model, not with a real one.
