#!/usr/bin/env python3
"""Put the tests of apps together as the one list Crumpet Fetch reads.

    scripts/tests.py tests <folder>             # writes <folder>/tested.json
    scripts/tests.py tests --since <commit>     # no test that is out was changed

A test is written once (see the README). What may be done to one later is to add
`withdrawn`, which says why it no longer holds: `--since` refuses any other change, and
a test taken away. It compares with the `tested.json` of that commit, which is one of the
`published` branch: what people have been given. A test that never got that far may still
be mended.

Whether a test is in shape is Crumpet Fetch's to say (`scripts/readers.sh` asks it). This
only puts files together, and refuses a folder it cannot put together honestly.
"""

import json
import os
import subprocess
import sys


def read(folder):
    """Every test by its id, and what is wrong."""
    tests, wrong, seen = {}, [], set()
    # (No folder is no tests: git keeps none that is empty.)
    for name in sorted(os.listdir(folder)) if os.path.isdir(folder) else []:
        try:
            with open(os.path.join(folder, name), encoding="utf-8") as file:
                test = json.load(file)
        except (OSError, ValueError) as e:
            wrong.append(f"{name}: it is not a file of JSON ({e})")
            continue
        if not isinstance(test, dict) or f"{test.get('id')}.json" != name:
            wrong.append(f"{name}: it should be named after its id")
        elif name.lower() in seen:
            wrong.append(f"{name}: there is another of that name, but for the size of its letters")
        else:
            seen.add(name.lower())
            tests[test["id"]] = test
    return tests, wrong


def git(*args):
    done = subprocess.run(["git", *args], capture_output=True, text=True, encoding="utf-8")
    if done.returncode != 0:
        raise SystemExit(f"git {' '.join(args)}: {done.stderr.strip()}")
    return done.stdout


def published(commit):
    """The tests in the list of that commit; none where it holds no such list."""
    if not git("ls-tree", "--name-only", commit, "--", ":/tested.json").strip():
        return []
    return json.loads(git("show", f"{commit}:tested.json"))["tests"]


def changed(tests, before):
    """What was done to the tests that are out that may not be."""
    wrong = []
    for old in before:
        name, new = old["id"], tests.get(old["id"])
        if new is None:
            wrong.append(f'{name}: a test is not taken away. Say why it no longer holds, in "withdrawn"')
        elif {**new, "withdrawn": None} != {**old, "withdrawn": None}:
            wrong.append(f"{name}: a test is not changed. Withdraw it, and write a new one")
        elif "withdrawn" in old and old["withdrawn"] != new.get("withdrawn"):
            wrong.append(f"{name}: what was withdrawn stays so, with its reason")
    return wrong


def main():
    args = sys.argv[1:]
    since = len(args) == 3 and args[1] == "--since"
    if not since and len(args) != 2:
        raise SystemExit(__doc__.strip().split("\n\n")[1])
    folder = args[0]
    tests, wrong = read(folder)
    if since:
        wrong += changed(tests, published(args[2]))
    if wrong:
        print("\n".join(wrong))
        raise SystemExit(1)
    if since:
        print(f"{len(tests)} tests, and none that is out was changed")
        return
    os.makedirs(args[1], exist_ok=True)
    path = os.path.join(args[1], "tested.json")
    with open(path + ".part", "w", encoding="utf-8") as out:
        json.dump({"format": 2, "tests": list(tests.values())}, out, ensure_ascii=False, indent=2)
        out.write("\n")
    os.replace(path + ".part", path)
    print(f"tested.json: {len(tests)} tests")


if __name__ == "__main__":
    main()
