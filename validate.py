#!/usr/bin/env python3
"""Validate every JSON world in this repository.

``miniworlds_robot.world_config_from_json`` is the authoritative schema, so this
script fails on exactly the worlds that would fail in a learner's program.
``schema/world.schema.json`` is checked as well, to keep the editor schema in
sync with the data.

Usage:
    pip install -r requirements-dev.txt
    python validate.py
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any, Iterable

REPO_ROOT = Path(__file__).resolve().parent
DEFAULT_WORLDS_DIR = REPO_ROOT / "worlds"
SCHEMA_PATH = REPO_ROOT / "schema" / "world.schema.json"

FOLDER_PATTERN = re.compile(r"^\d\d-(?P<concept>[a-z-]+)$")
BLOCKING_KINDS = frozenset({"tree", "mushroom"})
MAX_GRID_SIZE = 64

try:
    from miniworlds_robot import world_config_from_json
except ImportError:  # pragma: no cover - environment problem, not a data problem
    sys.exit("miniworlds-robot is required: pip install -r requirements-dev.txt")

try:
    import jsonschema
except ImportError:  # pragma: no cover - optional, CI installs it
    jsonschema = None


class Report:
    """Collect validation findings without stopping at the first one."""

    def __init__(self) -> None:
        self.errors: list[tuple[Path, str]] = []
        self.warnings: list[tuple[Path, str]] = []

    def error(self, path: Path, message: str) -> None:
        self.errors.append((path, message))

    def warning(self, path: Path, message: str) -> None:
        self.warnings.append((path, message))


def manhattan(a: tuple[int, int], b: tuple[int, int]) -> int:
    return abs(a[0] - b[0]) + abs(a[1] - b[1])


def is_inside(position: tuple[int, int], columns: int, rows: int) -> bool:
    return 0 <= position[0] < columns and 0 <= position[1] < rows


def check_geometry(path: Path, config, report: Report) -> None:
    """Check the invariants that make a world playable."""
    if not 1 <= config.columns <= MAX_GRID_SIZE:
        report.error(path, f"columns={config.columns} is outside 1..{MAX_GRID_SIZE}")
    if not 1 <= config.rows <= MAX_GRID_SIZE:
        report.error(path, f"rows={config.rows} is outside 1..{MAX_GRID_SIZE}")

    blocked = {obj.position for obj in config.objects if obj.kind in BLOCKING_KINDS}
    occupied = [obj.position for obj in config.objects]

    for position in sorted({p for p in occupied if occupied.count(p) > 1}):
        report.error(path, f"several objects share the tile {list(position)}")

    for obj in config.objects:
        if not is_inside(obj.position, config.columns, config.rows):
            report.error(
                path,
                f"object {obj.kind!r} at {list(obj.position)} "
                f"is outside the {config.columns}x{config.rows} grid",
            )

    start = config.start_position
    if start is None:
        report.error(path, "start_position is missing")
    elif not is_inside(start, config.columns, config.rows):
        report.error(
            path,
            f"start_position {list(start)} is outside the "
            f"{config.columns}x{config.rows} grid",
        )
    elif start in blocked:
        report.error(path, f"start_position {list(start)} is blocked by an object")

    target = config.target
    if (
        target.robot_position is None
        and target.robot_direction is None
        and target.robot_steps is None
        and target.objects is None
    ):
        report.error(path, "target is empty, so is_solved() would always return True")
        return

    if target.robot_position is not None:
        if not is_inside(target.robot_position, config.columns, config.rows):
            report.error(
                path,
                f"target.robot_position {list(target.robot_position)} is outside the "
                f"{config.columns}x{config.rows} grid",
            )
        elif target.robot_position in blocked:
            report.error(
                path,
                f"target.robot_position {list(target.robot_position)} "
                f"is blocked by an object",
            )
        elif start is not None and is_inside(start, config.columns, config.rows):
            required = manhattan(start, target.robot_position)
            if target.robot_steps is not None and target.robot_steps < required:
                report.error(
                    path,
                    f"target.robot_steps={target.robot_steps} is unreachable: "
                    f"the target is at least {required} steps away",
                )

    for obj in target.objects or ():
        if not is_inside(obj.position, config.columns, config.rows):
            report.error(
                path,
                f"target object {obj.kind!r} at {list(obj.position)} "
                f"is outside the {config.columns}x{config.rows} grid",
            )

    check_abilities(path, config, report)


def check_abilities(path: Path, config, report: Report) -> None:
    """Report abilities that cannot be used in this world."""
    leaves = [obj for obj in config.objects if obj.kind == "leaf"]
    abilities = config.robot_abilities
    leaf_abilities = {"on_leaf", "remove_leaf"} & abilities

    if leaves and not leaf_abilities:
        report.warning(
            path,
            f"{len(leaves)} leaf/leaves placed, but no leaf ability is enabled",
        )
    if "remove_leaf" in abilities and not leaves:
        report.warning(path, "remove_leaf is enabled, but the world has no leaves")
    if "position" in abilities and config.target.robot_position is None:
        report.warning(path, "position is enabled, but the target has no robot_position")


def check_schema(path: Path, data: Any, schema: Any, report: Report) -> None:
    """Check the file against the editor schema, when jsonschema is installed."""
    if jsonschema is None or schema is None:
        return
    try:
        jsonschema.validate(data, schema)
    except jsonschema.ValidationError as exc:
        location = "/".join(str(part) for part in exc.absolute_path) or "<root>"
        report.error(path, f"schema violation at {location}: {exc.message}")


def validate_worlds(worlds_dir: Path, report: Report) -> list[Path]:
    """Validate every world file and return the validated paths."""
    paths = sorted(worlds_dir.glob("*/*.json"))
    if not paths:
        report.error(worlds_dir, "no world files found")
        return []

    schema = None
    if SCHEMA_PATH.exists():
        schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
    else:
        report.warning(SCHEMA_PATH, "schema file is missing, editor schema unchecked")

    for path in paths:
        relative = path.relative_to(worlds_dir)
        try:
            raw = path.read_text(encoding="utf-8")
            data = json.loads(raw)
        except json.JSONDecodeError as exc:
            report.error(relative, f"invalid JSON: {exc}")
            continue

        check_schema(relative, data, schema, report)

        try:
            config = world_config_from_json(raw)
        except ValueError as exc:
            report.error(relative, f"rejected by the loader: {exc}")
            continue

        if path.stem != config.name:
            report.error(
                relative, f"file name {path.stem!r} does not match name {config.name!r}"
            )

        match = FOLDER_PATTERN.match(relative.parent.name)
        if match is None:
            report.error(
                relative,
                f"folder {relative.parent.name!r} does not match NN-concept",
            )
        elif config.concept != match.group("concept"):
            report.error(
                relative,
                f"concept {config.concept!r} does not match folder "
                f"{relative.parent.name!r}",
            )

        check_geometry(relative, config, report)

    return paths


def check_index(worlds_dir: Path, paths: Iterable[Path], report: Report) -> None:
    """Check that index.json agrees with the files on disk."""
    index_path = worlds_dir / "index.json"
    if not index_path.exists():
        report.error(worlds_dir / "index.json", "index file is missing")
        return

    try:
        index = json.loads(index_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        report.error(worlds_dir / "index.json", f"invalid JSON: {exc}")
        return

    counts: dict[str, int] = {}
    for path in paths:
        counts[path.parent.name] = counts.get(path.parent.name, 0) + 1

    declared = {entry["name"]: entry["count"] for entry in index.get("concepts", [])}
    if declared != counts:
        report.error(
            worlds_dir / "index.json",
            f"concept counts are out of date: declared {declared}, actual {counts}",
        )
    if index.get("total_worlds") != len(list(paths)):
        report.error(
            worlds_dir / "index.json",
            f"total_worlds={index.get('total_worlds')} does not match "
            f"{len(list(paths))} files",
        )


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--worlds-dir",
        type=Path,
        default=DEFAULT_WORLDS_DIR,
        help="directory holding the concept folders",
    )
    parser.add_argument(
        "--strict",
        action="store_true",
        help="treat warnings as errors",
    )
    arguments = parser.parse_args()

    report = Report()
    paths = validate_worlds(arguments.worlds_dir, report)

    names: dict[str, Path] = {}
    for path in paths:
        try:
            name = json.loads(path.read_text(encoding="utf-8")).get("name")
        except json.JSONDecodeError:
            continue
        if name in names:
            report.error(
                path.relative_to(arguments.worlds_dir),
                f"duplicate world name {name!r}, also used by "
                f"{names[name].relative_to(arguments.worlds_dir)}",
            )
        elif isinstance(name, str):
            names[name] = path

    check_index(arguments.worlds_dir, paths, report)

    for path, message in report.errors:
        print(f"ERROR   {path}: {message}")
    for path, message in report.warnings:
        print(f"WARNING {path}: {message}")

    print()
    print(
        f"{len(paths)} worlds, {len(report.errors)} errors, "
        f"{len(report.warnings)} warnings"
    )
    if report.errors:
        return 1
    if report.warnings and arguments.strict:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
