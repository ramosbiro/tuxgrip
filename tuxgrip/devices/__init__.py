"""Which handheld is this? One JSON file describes each supported model."""
import json
import os

FOLDER = os.path.dirname(os.path.abspath(__file__))
DMI = "/sys/class/dmi/id"


def read(path):
    try:
        with open(path, encoding="utf-8", errors="replace") as file:
            return file.read().strip()
    except OSError:
        return None


def profiles():
    for name in sorted(os.listdir(FOLDER)):
        if name.endswith(".json"):
            with open(os.path.join(FOLDER, name), encoding="utf-8") as file:
                yield dict(json.load(file), id=name[:-5])


def computer(dmi=DMI):
    """What the firmware says about this machine."""
    return {key: read(os.path.join(dmi, key)) or "" for key in ("sys_vendor", "product_name", "product_version", "product_family", "board_name")}


def detect(dmi=DMI):
    here = computer(dmi)
    for profile in profiles():
        match = profile["match"]
        if here["sys_vendor"] == match["sys_vendor"] and here["product_name"] in match["product_name"]:
            return profile
    return None
