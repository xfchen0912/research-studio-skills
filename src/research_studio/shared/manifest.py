"""Check explicit panel references in a version 1 project manifest."""

import argparse
from pathlib import Path

import yaml


def require_list(value, location):
    if not isinstance(value, list) or not value:
        raise ValueError(f"{location} must be a nonempty list")
    return value


def require_name(record, key):
    value = record.get(key) if isinstance(record, dict) else None
    if not isinstance(value, str) or not value.strip() or value != value.strip():
        raise ValueError(f"Invalid {key} in {record!r}")
    return value


def panel_names(record, location):
    labels = require_list(record.get("panels"), location)
    seen = set()
    for label in labels:
        if not isinstance(label, str) or not label.strip() or label != label.strip():
            raise ValueError(f"Invalid panel in {location}")
        if label in seen:
            raise ValueError(f"Duplicate panel {location}.{label}")
        seen.add(label)
    return seen


def check_manifest(data):
    if not isinstance(data, dict) or data.get("schema_version") != 1:
        raise ValueError("Expected schema_version 1")
    figures = {}
    for figure in require_list(data.get("figures"), "figures"):
        name = require_name(figure, "id")
        if name in figures:
            raise ValueError(f"Duplicate figure {name}")
        figures[name] = panel_names(figure, name)

    manuscript = data.get("manuscript")
    if not isinstance(manuscript, dict):
        raise ValueError("Expected a manuscript mapping")
    callouts = require_list(manuscript.get("callouts"), "manuscript.callouts")
    for callout in callouts:
        section = require_name(callout, "section")
        name = require_name(callout, "figure")
        if name not in figures:
            raise ValueError(f"{section} cites missing figure {name}")
        missing = panel_names(callout, name) - figures[name]
        if missing:
            raise ValueError(f"{section} cites missing panels in {name}: {sorted(missing)}")
    return sum(len(labels) for labels in figures.values()), len(callouts)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    args = parser.parse_args()
    try:
        data = yaml.safe_load(args.manifest.read_text(encoding="utf-8"))
        panels, calls = check_manifest(data)
    except (OSError, ValueError, yaml.YAMLError) as exc:
        parser.error(str(exc))
    print(f"OK: {panels} declared panels, {calls} validated callouts")


if __name__ == "__main__":
    main()
