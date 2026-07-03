# miniworlds-robot-worlds

This repository is only a collection of JSON worlds for `miniworlds-robot`.
It is intentionally not a Python package and contains no loader code.

Load a world directly from its GitHub URL:

```python
from miniworlds_robot import load_robot, load_world

world = load_world(
    "https://github.com/USER/miniworlds-robot-worlds/blob/main/worlds/04-loops/loops_03_square.json"
)
robot = load_robot(world=world, position=(1, 1))
```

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

Each JSON world may include `start_position` metadata. The core
`miniworlds_robot` loader ignores this field, but task runners can use it to
place the robot consistently.
