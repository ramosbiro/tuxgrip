"""Reads and writes the settings a profile lists, and nothing else."""
import os
import re

from .devices import read

_SAFE = re.compile(r"[A-Za-z0-9_. -]{1,40}")


class Refused(Exception):
    """The value or the setting is not one the profile allows."""


def path_of(profile, name):
    return os.path.join(profile["root"], profile["settings"][name]["path"])


def check(profile, name, value):
    """Returns the value as the driver wants it, or raises Refused."""
    setting, value = profile["settings"].get(name), str(value).strip()
    if not setting or not _SAFE.fullmatch(value):
        raise Refused(name)
    kind = setting["kind"]
    if kind == "switch":
        good = value in ("true", "false")
    elif kind == "calibration":
        good = value in ("start", "stop")
    elif kind == "range":
        good = value.isdigit() and int(value) <= setting["max"]
    elif kind == "color":
        good = bool(re.fullmatch(r"\d{1,3} \d{1,3} \d{1,3}", value)) and all(int(part) <= 100 for part in value.split())
    else:
        good = value in (read(os.path.join(profile["root"], setting["options"])) or "").split()
    if not good:
        raise Refused(f"{name}={value}")
    return value


def write(profile, name, value):
    value = check(profile, name, value)
    with open(path_of(profile, name), "w", encoding="ascii") as file:
        file.write(value)


def state(profile):
    """Everything the page shows. A setting this kernel does not offer comes as None."""
    root, found = profile["root"], {}
    for name, setting in profile["settings"].items():
        entry = {"kind": setting["kind"], "value": read(path_of(profile, name))}
        if "options" in setting:
            entry["options"] = (read(os.path.join(root, setting["options"])) or "").split()
        if "status" in setting:
            entry["value"] = read(os.path.join(root, setting["status"]))
        found[name] = entry
    return {"connected": os.path.isdir(root), "settings": found, "facts": {name: read(os.path.join(root, path)) for name, path in profile["facts"].items()}}
