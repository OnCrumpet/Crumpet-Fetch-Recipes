#!/usr/bin/env python3
"""Put the recipes together as the lists Crumpet Fetch reads.

    scripts/lists.py recipes <folder>                 # index.json and index-v2.json
    scripts/lists.py recipes <folder> --for 0.10.1    # each recipe for that version, as <id>.json

Two lists are published (see Crumpet Fetch's docs/VERSIONING.md):

* `index-v2.json`, read from Crumpet Fetch 0.10.2 on: every recipe file as it is
  written. A recipe may have copies for different versions of Crumpet Fetch, each
  saying which with `"fetch"` (`tide.json` and `tide@0.12.json`); each reader takes
  the one for it.
* `index.json`, read by the releases before 0.10.2 (BEFORE), which know nothing of
  `"fetch"` and take the first entry of an id they can read: for each id only the
  copy for every one of them, without `"fetch"`.

Nothing here decides whether a recipe is good: `scripts/readers.sh` asks the reading
code of every supported release. This only puts files together, and refuses a
folder it cannot put together honestly (a misnamed file, an id twice for the same
release, a range it cannot read).
"""

import json
import os
import re
import sys

# The releases that read index.json. Once they leave the support window, the file is
# frozen: stop publishing it, and leave the last one where it is.
BEFORE = ["0.10.0", "0.10.1"]

OPS = [">=", "<=", ">", "<", "="]


def version(text):
    """Three numbers, as Crumpet Fetch reads a version in a range; None if it is not one."""
    core = re.split(r"[-+]", text.strip().lstrip("v"), maxsplit=1)[0]
    parts = core.split(".")
    if not core or len(parts) > 3 or not all(part.isdigit() for part in parts):
        return None
    return tuple(int(part) for part in parts) + (0,) * (3 - len(parts))


def parse(text):
    """A range as [(op, version)], [] for every version, None if it cannot be read.
    The same as Crumpet Fetch's `published::Range` (its checks confirm the two agree)."""
    if text is None or text.strip() == "*":
        return []
    if not isinstance(text, str):
        return None
    out = []
    for part in text.split(","):
        part = part.strip()
        op = next((op for op in OPS if part.startswith(op)), None)
        at = version(part[len(op):]) if op else None
        if at is None:
            return None
        out.append((op, at))
    return out


def fits(rule, at):
    at = version(at)
    checks = {">=": lambda v: at >= v, ">": lambda v: at > v, "<=": lambda v: at <= v, "<": lambda v: at < v, "=": lambda v: at == v}
    return all(checks[op](v) for op, v in rule)


def read(folder):
    """Every recipe file, by file name, with its id and range. Stops at what is wrong."""
    entries, wrong = [], []
    for name in sorted(os.listdir(folder)):
        if not name.endswith(".json"):
            continue
        path = os.path.join(folder, name)
        try:
            entry = json.load(open(path, encoding="utf-8"))
        except (OSError, ValueError) as e:
            wrong.append(f"{name}: it is not JSON ({e})")
            continue
        recipe_id = entry.get("id") if isinstance(entry, dict) else None
        stem = name[: -len(".json")]
        named, _, word = stem.partition("@")
        if not isinstance(recipe_id, str) or named != recipe_id or ("@" in stem and not re.fullmatch(r"[A-Za-z0-9.-]+", word)):
            wrong.append(f"{name}: it should be named after its id, {recipe_id}.json, or {recipe_id}@<word>.json for another copy")
            continue
        rule = parse(entry.get("fetch"))
        if rule is None:
            wrong.append(f"{name}: its \"fetch\" is not a range such as \">=0.11.0\"")
            continue
        entries.append((name, recipe_id, rule, entry))
    return entries, wrong


def for_version(entries, at):
    """The copy of each recipe a reader of version `at` takes. Two copies for one version
    are a mistake (the reading code's own check names it too)."""
    chosen, wrong = {}, []
    for name, recipe_id, rule, entry in entries:
        if fits(rule, at):
            if recipe_id in chosen:
                wrong.append(f"{name}: {chosen[recipe_id][0]} is for Crumpet Fetch {at} as well")
            else:
                chosen[recipe_id] = (name, entry)
    return chosen, wrong


def write(path, text):
    with open(path + ".part", "w", encoding="utf-8") as out:
        out.write(text)
    os.replace(path + ".part", path)


def main():
    args = sys.argv[1:]
    at = None
    if "--for" in args:
        where = args.index("--for")
        at = args[where + 1] if where + 1 < len(args) else None
        del args[where : where + 2]
        if at is None or version(at) is None:
            raise SystemExit("--for needs a version, such as 0.10.1")
    if len(args) != 2:
        raise SystemExit(__doc__.strip().split("\n\n")[1])
    folder, out = args
    entries, wrong = read(folder)
    os.makedirs(out, exist_ok=True)
    if at is not None:
        chosen, more = for_version(entries, at)
        for problem in wrong + more:
            print(problem)
        if wrong or more:
            raise SystemExit(1)
        for recipe_id, (_, entry) in chosen.items():
            write(os.path.join(out, recipe_id + ".json"), json.dumps(entry, ensure_ascii=False, indent=2) + "\n")
        print(f"{len(chosen)} recipes for Crumpet Fetch {at}")
        return
    # What releases before 0.10.2 read: one copy of each id, for every one of them alike,
    # since they cannot tell themselves apart by it.
    older = {}
    for name, recipe_id, rule, entry in entries:
        those = [fits(rule, before) for before in BEFORE]
        if any(those) and not all(those):
            wrong.append(f"{name}: it is for some of {', '.join(BEFORE)} and not others, which index.json cannot say")
    for before in BEFORE:
        chosen, more = for_version(entries, before)
        wrong += [problem for problem in more if problem not in wrong]
        for recipe_id, (name, entry) in chosen.items():
            older.setdefault(recipe_id, {key: value for key, value in entry.items() if key != "fetch"})
    for problem in wrong:
        print(problem)
    if wrong:
        raise SystemExit(f"{len(wrong)} problem(s): nothing was put together")
    newer = {"format": 2, "recipes": [entry for _, _, _, entry in entries]}
    # In the order those releases put it together themselves, by file name
    # (`mullvad-vpn-android.json` before `mullvad-vpn.json`), so that the file they
    # read changes only where a recipe does.
    by_file = sorted(older, key=lambda recipe_id: recipe_id + ".json")
    before = {"format": 1, "recipes": [older[recipe_id] for recipe_id in by_file]}
    write(os.path.join(out, "index-v2.json"), json.dumps(newer, ensure_ascii=False, indent=2) + "\n")
    write(os.path.join(out, "index.json"), json.dumps(before, ensure_ascii=False, indent=2) + "\n")
    print(f"index-v2.json: {len(newer['recipes'])} entries; index.json: {len(before['recipes'])}, for {', '.join(BEFORE)}")


if __name__ == "__main__":
    main()
