#!/usr/bin/env python3
"""Check the list of reported plugins, and put it beside the other lists.

    scripts/reported.py reported-plugins.json <folder>

Crumpet Fetch passes over an entry it cannot read, so a slip of the keyboard here would leave
a harmful plugin on show without a word. This refuses it instead.
"""

import json
import os
import re
import sys

WHY = ("harmful", "pretends", "rights")
# A repository as GitHub names one, or everything of its owner's.
ID = re.compile(r"[A-Za-z0-9-]+/(?:\*|[A-Za-z0-9._-]+)")


def wrong_with(text):
    try:
        whole = json.loads(text)
    except ValueError as e:
        return [f"it is not JSON ({e})"]
    if not isinstance(whole, dict) or whole.get("format") != 1 or not isinstance(whole.get("plugins"), list):
        return ['it should be { "format": 1, "plugins": [ … ] }']
    wrong, seen = [], set()
    for n, entry in enumerate(whole["plugins"], 1):
        if not isinstance(entry, dict) or set(entry) != {"id", "why"}:
            wrong.append(f"entry {n}: it should have an id and a why, and nothing else")
        elif not isinstance(entry["id"], str) or not ID.fullmatch(entry["id"]):
            wrong.append(f"entry {n}: its id should be owner/repository or owner/*")
        elif entry["why"] not in WHY:
            wrong.append(f"{entry['id']}: its why should be one of {', '.join(WHY)}")
        elif entry["id"].lower() in seen:
            wrong.append(f"{entry['id']}: it is there twice")
        else:
            seen.add(entry["id"].lower())
    return wrong


def main(source, folder):
    with open(source, encoding="utf-8") as file:
        text = file.read()
    wrong = wrong_with(text)
    if wrong:
        sys.exit("\n".join(f"{source}: {what}" for what in wrong))
    os.makedirs(folder, exist_ok=True)
    with open(os.path.join(folder, "reported-plugins.json"), "w", encoding="utf-8") as file:
        file.write(text)
    print(f"{len(json.loads(text)['plugins'])} reported plugins")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    main(*sys.argv[1:])
