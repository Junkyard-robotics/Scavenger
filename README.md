# Scavenger

Scavenger is an open library and engine that turns everyday objects into robot parts.

It records what an object is, what its maker publishes about it, where something can be mounted on it, and which robot roles its parts can fill. It also works in reverse: ask for a role and it returns matching objects.

Every value states where it came from. Unknown stays unknown.

> Digital record. Nothing here has been physically tested. Check fit and strength on your own unit before relying on it.

## Start

```sh
uv sync
uv run scavenger build                       # writes dist/
uv run scavenger find-for-role drive_wheel
uv run scavenger get obj.wheel.inline_84mm
uv run scavenger mcp                         # tools for an agent
cd web && pnpm install && pnpm dev           # the website
```

Guides: [for agents](docs/agents.md), [confidence and allowed use](docs/confidence.md), [adding an object](docs/contributing-an-object.md). Review status: [review pack](docs/REVIEW_PACK.md).

The specification is in [`docs/spec/`](docs/spec/Scavenger_PRD.md).

Code: Apache-2.0. Data and text: CC BY 4.0. Product names only say what an object is; no maker endorses this project.
