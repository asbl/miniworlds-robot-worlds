# miniworlds-robot-worlds

This repository is only a collection of JSON worlds for `miniworlds-robot`.
It is intentionally not a Python package and contains no loader code.

Load a world directly from its GitHub URL:

```python
from miniworlds_robot import load

world, robot = load(
    "https://github.com/asbl/miniworlds-robot-worlds/blob/main/worlds/04-loops/loops_03_square.json"
)
```

`load()` places the robot on the world's `start_position`. Use
`load_world(...)` plus `load_robot(world=world, position=(1, 1))` if you want to
choose the start tile yourself.

`miniworlds_robot.load_world(...)` accepts GitHub `blob` URLs and converts them
to raw URLs internally.

## Structure

Worlds are grouped by programming concept:

| Folder | Concept | Worlds |
|---|---:|---:|
| `01-sequences` | statements in order | 10 |
| `02-variables` | distances and reusable values | 10 |
| `03-functions` | reusable command groups | 10 |
| `04-loops` | counted repetition | 10 |
| `05-nested-loops` | repeated repetition patterns | 10 |
| `06-if-statements` | conditional leaf checks | 10 |
| `07-while-loops` | repeat-until patterns | 10 |
| `08-boolean-logic` | `and`, `or`, `not`, range checks | 10 |

Each JSON world carries `start_position`; `miniworlds_robot.load()` uses it to
place the robot, so worlds are playable straight from their URL.

## World format

The format is documented in the `miniworlds-robot` README and machine-readable
in [`schema/world.schema.json`](schema/world.schema.json), which editors pick up
for autocomplete and inline validation.

`validate.py` additionally checks what a schema cannot express:

- the file name matches the world's `name`, and `concept` matches the folder
  without its numeric prefix (`"loops"` for `04-loops/`)
- `start_position` and `target.robot_position` lie inside the grid and are not
  blocked by a tree or mushroom
- `target.robot_steps` is at least the distance from `start_position` to
  `target.robot_position`, so the target is reachable at all
- no two objects share a tile, and `target` is not empty
- `index.json` agrees with the folders on disk

## Validating worlds

```bash
pip install -r requirements-dev.txt
python validate.py          # --strict turns warnings into errors
```

The validator parses every world with
`miniworlds_robot.world_config_from_json()`, so it fails on exactly the worlds
that would fail in a learner's program. CI runs `python validate.py --strict` on
every push and pull request.

`index.json` is not generated; update the counts when you add or remove a world,
or the validation fails.
