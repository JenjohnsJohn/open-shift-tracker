import json
import os
from pathlib import Path
import shlex
import sys
import tempfile


def save(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile("w", dir=path.parent, delete=False, encoding="utf-8") as file:
        json.dump(data, file, allow_nan=False, sort_keys=True)
    os.replace(file.name, path)


def run(folder, command):
    state = folder / STATE
    backup = folder / (STATE + ".backup")
    if command == "restore":
        data = json.loads(backup.read_text(encoding="utf-8"))
        if not isinstance(data, dict):
            raise ValueError("invalid backup")
        save(state, data)
        return data
    data = json.loads(state.read_text(encoding="utf-8")) if state.exists() else {}
    if command == "backup":
        save(backup, data)
        return "backup saved"
    if command == "show":
        return data
    args = shlex.split(command)
    if not args:
        raise ValueError("missing command")
    output = handle(data, *args)
    save(state, data)
    return output
STATE = "open-shift-tracker.json"

def handle(data, action, *args):
    shifts = data.setdefault("shifts", {})
    if action == "total" and not args:
        return sum(end-start for start,end in shifts.values())
    if action == "remove" and len(args) == 1:
        return shifts.pop(args[0])
    if action != "add" or len(args) != 3:
        raise ValueError("invalid command")
    key, raw_start, raw_end = args
    start, end = int(raw_start), int(raw_end)
    value = [start,end]
    if not key or start >= end:
        raise ValueError("invalid interval")
    if key in shifts:
        if shifts[key] != value:
            raise ValueError("conflicting replay")
        return value
    if any(start < current_end and end > current_start for current_start,current_end in shifts.values()):
        raise ValueError("overlap")
    shifts[key] = value
    return value


if __name__ == "__main__":
    print("open-shift-tracker")
    print("show | backup | restore | quit")
    for line in sys.stdin:
        if line.strip() == "quit":
            break
        try:
            print(json.dumps(run(Path.cwd(), line.strip()), ensure_ascii=True))
        except (ValueError, KeyError, TypeError, OSError, IndexError) as error:
            print("Check input or local data:", type(error).__name__)
