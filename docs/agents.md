# Scavenger for agents

Four ways to the same answers: MCP, command line with `--json`, Python, and static files.

```
uv sync && uv run scavenger build      # writes dist/
uv run scavenger mcp                   # MCP server over stdio
uv run scavenger find-for-role "spring arm" --json
```

```python
from scavenger.api import Library
Library().find_for_role("chassis_frame", {"payload_kg_min": 5}, ["lowest_cost"])
```

Add it to an MCP client:

```json
{"mcpServers": {"scavenger": {"command": "uv", "args": ["run", "--directory", "/path/to/Scavenger", "scavenger", "mcp"]}}}
```

## Tools

| Tool | Use it when |
|---|---|
| `find_for_role` | You know what the robot needs: a role id or plain words, plus constraints |
| `search_objects` | You hold an object, or look for one by name |
| `get_object` | You want the whole record: values, ports, zones, hazards, roles with their checks |
| `check_fit` | You want to join two ports |
| `make_adapter` | They do not fit and a printed part could join them |
| `log_gap` | Nothing passes |
| `ingest_url` | A product is missing: one page becomes a draft, outside the library |
| `identify_photo` | You have only photos. Needs a configured model; creates nothing |
| `list_vocabulary` | You need an id: roles, ports, archetypes, hazards, materials, robot side |

A port is written `<object>#<port>`, for example `inline_84mm#seat_left`.

## How to read an answer

- **`allowed_use`** is the most a part may be used for on the evidence in the record: `envelope` (shape and space only), `light_structural` (light loads, low speed), `structural`. `level_reasons` says why it is not higher. Pass both on.
- **`not_evaluated`** means the record lacks a fact, named in `missing`. It is not a yes.
- **`null`** is unknown. Do not fill it in. Ask for a measurement instead.
- **`basis`** ranks the evidence: manufacturer, standard, precedent, inferred. Computed values take the weakest basis of their inputs.
- **`geometry.illustrative`** lists what is only drawn. Take no size from it.
- `payload_kg_min` is compared with the published load divided by a provisional factor. The note shows both numbers.
- An empty result means nothing passes. Offer `log_gap`; do not present a weaker part as a match.

Every answer carries `scavenger_version`, `catalog_hash` and a disclaimer. Repeat the disclaimer. The same question on the same catalog gives the same answer, byte for byte.

## Static files

`catalog.json` (one line per object), `api/v1/objects/<id>.json` (equal to `get_object`), `md/<id>.md`, `roles.json`, `transformations.json`, `transplants.json`, `wanted.json`, `vocabulary.json`, `catalog.sqlite` (with full-text search), `llms.txt`.

## Measured

`uv run scavenger benchmark` scores 40 questions, half "what can this become", half "what can fill this role". Their expected answers were written before the first run. That run answered 38 rightly, and the two misses are kept:

- *camera tripod*: expected `mast` as well. The record has no base port, so the role fails.
- *a base to put two arms on*: the words lead to other roles than `chassis_frame`. Ask by role id when you know it.
