---
name: firstmate-core
description: Reference files only, never a task. Tracker-neutral helpers every firstmate script may import (firstmate_core) - finding a skill by name, loading a script file, the ~/firstmate output folders, atomic JSON writes, and timestamps. Not for direct use.
disable-model-invocation: true
user-invocable: false
---

# firstmate-core

A library skill: shared code, no workflow. Other skills' scripts find it by
name from their own real location; nothing loads this file as a task.

- `scripts/firstmate_core.py`: `skill_dir(name)` for finding another skill
  or library, `load_script(path)` for importing a script with no `.py`
  extension, `output_dir(name)` for a skill's folder under `~/firstmate/`
  (`$FIRSTMATE_HOME` moves the root), `write_json(path, data)` (atomic),
  and `now()`. Standard library only; names no tracker.

Used by: pickup-loop and every pickup connector's scripts. A bucket's
client library may re-export it for its own callers.
