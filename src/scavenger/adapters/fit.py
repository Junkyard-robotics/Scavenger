"""Do two ports mate? The rules are data in vocab/ports.yaml."""

from __future__ import annotations

from typing import Any

from scavenger.models import Port, Value

LENGTH_MATCH_MM = 0.1


def port_view(port: Port) -> dict[str, Any]:
    """A port as the plain dictionary used by the fit rules, the tools and ``dist/``."""
    return port.model_dump(mode="json")


def _param(port: dict, name: str) -> Value:
    raw = (port.get("params") or {}).get(name)
    return Value() if raw is None else raw if isinstance(raw, Value) else Value.model_validate(raw)


def _mates(spec: dict) -> list[str]:
    mates = spec.get("mates_with", spec["type"])
    return [mates] if isinstance(mates, str) else list(mates)


def _genders(rule: str, a: str, b: str) -> bool:
    if rule == "any" or "neutral" in (a, b):
        return True
    return (a != b) if rule == "opposite" else (a == b)


def check_fit(
    a: dict, b: dict, ports: dict[str, dict], pairs: set[tuple[str, str]]
) -> dict[str, Any]:
    """``fits``, ``no_fit``, ``not_evaluated`` or ``adapter_needed``, with the reasons."""
    spec_a, spec_b = ports[a["type"]], ports[b["type"]]
    direct = b["type"] in _mates(spec_a) or a["type"] in _mates(spec_b)
    if direct and _genders(spec_a["gender_rule"], a["gender"], b["gender"]):
        reasons, missing = [], []
        compared = [(k, k) for k in spec_a.get("match_keys", []) if k in (spec_b["params"] or {})]
        for key, other in compared:
            va, vb = _param(a, key), _param(b, other)
            if va.value is None or vb.value is None:
                missing.append(key)
            elif isinstance(va.value, str) or isinstance(vb.value, str):
                if va.value != vb.value:
                    reasons.append(f"{key}: {va.value} and {vb.value}")
            elif va.high + LENGTH_MATCH_MM < vb.low or vb.high + LENGTH_MATCH_MM < va.low:
                reasons.append(f"{key}: {va.value} and {vb.value}")
        for holder, held in ((a, b), (b, a)):
            for key, span in ports[holder["type"]].get("range_key", {}).items():
                size, reach = _param(held, key), _param(holder, span)
                if size.value is None or reach.value is None:
                    missing.append(key)
                elif size.low < reach.low or size.high > reach.high:
                    reasons.append(f"{key} {size.value} is outside {span} {reach.value}")
        if a["type"] == "flat_face" or b["type"] == "flat_face":
            missing.append("a made port in the flat face")
        if reasons:
            return {"result": "no_fit", "reasons": reasons, "missing": missing}
        if missing:
            return {"result": "not_evaluated", "reasons": [], "missing": sorted(set(missing))}
        if not compared and not any(ports[p["type"]].get("range_key") for p in (a, b)):
            return {
                "result": "not_evaluated",
                "reasons": ["The types mate; no dimension decides the fit. Compare them yourself."],
                "missing": [],
            }
        return {"result": "fits", "reasons": ["Types, gender and dimensions agree."], "missing": []}
    if (a["type"], b["type"]) in pairs or (b["type"], a["type"]) in pairs:
        return {
            "result": "adapter_needed",
            "reasons": [f"An adapter from {a['type']} to {b['type']} can be generated."],
            "missing": [],
        }
    return {
        "result": "no_fit",
        "reasons": [f"{a['type']} does not mate with {b['type']}, and no adapter pair covers it."],
        "missing": [],
    }
