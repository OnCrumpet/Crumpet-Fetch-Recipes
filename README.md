# Crumpet Fetch recipes

[Crumpet Store](https://github.com/OnCrumpet/Crumpet-Store) is an app store that only shows what
runs on the device. Some apps are on no store: their maker puts a download on a
website and that is all. A **recipe** tells Crumpet Store how to get such an app, so that it
can be searched for, installed and updated like any other.

This repository is where recipes are shared. Each is one small file in
[`recipes/`](recipes). Every copy of Crumpet Store fetches the list published from here, so a recipe
added or mended here reaches people without a new version of Crumpet Store.

## What a recipe is

```json
{
  "format": 1,
  "id": "signal-android",
  "name": "Signal",
  "summary": "Private messages and calls. The version from Signal's own website, which updates without Google Play.",
  "author": "Signal Messenger",
  "homepage": "https://signal.org/android/apk/",
  "hosts": ["signal.org"],
  "version": { "json": "https://updates.signal.org/android/latest.json", "at": "versionName" },
  "files": [
    { "url":    { "json": "https://updates.signal.org/android/latest.json", "at": "url" },
      "sha256": { "json": "https://updates.signal.org/android/latest.json", "at": "sha256sum" } }
  ]
}
```

It says where the maker publishes the app, how to read which version is current,
and where the files are. A recipe is data, never a program. It can read a page and
pick something out with a pattern, see where a "latest" link leads, or take a value
from a JSON answer. It cannot run anything, and it cannot read or download from any
host but the ones it names.

The whole format is in
[Crumpet Fetch's docs/RECIPES.md](https://github.com/OnCrumpet/Crumpet-Fetch/blob/main/docs/RECIPES.md).

## Adding or mending a recipe

1. Write `recipes/<id>.json`. An existing recipe that looks things up the same way is
   the quickest start: `zoom.json` follows "latest" links, `vivaldi.json` reads a
   page, `cursor.json` and `signal-android.json` read JSON.
2. Try it with Crumpet Fetch's command-line program:

   ```sh
   crumpet-fetch recipe check recipes/<id>.json
   ```

   It downloads nothing. It prints the version and the files it found, and what it
   could not find and why. To use the recipe on your own device before sharing it,
   copy it into the `recipes` folder of Crumpet's settings folder
   (`~/.config/crumpet/recipes/` on Linux).
3. Open a pull request. `crumpet-fetch recipe share recipes/<id>.json` prints an address
   that opens one with the file filled in.

The checks on a pull request also read the lists with every supported release of
Crumpet Fetch (see below). To run them first, with Python and Rust installed:

```sh
python3 scripts/lists.py recipes lists && python3 scripts/tests.py tests lists && scripts/readers.sh lists
```

The checks here follow every recipe against the real website on each pull request.

## What is accepted

- **The hosts are the maker's own.** The website the maker itself points people to,
  and the places it serves its downloads from. Not a mirror, a download portal or a
  file-sharing site. A pull request that changes a recipe's `hosts` is looked at with
  particular care, and says why.
- **The maker gives the app away or sells it there.** No cracked, repacked or
  modified builds, and nothing whose maker forbids fetching it this way.
- **It adds something.** An app that publishes its files as releases on GitHub,
  GitLab or Codeberg is found there already and needs no recipe. Where a store that Crumpet Store
  reads has the app too, a recipe is still welcome when the maker's own package is
  what people ask for: the maker's `.deb` beside someone else's Flatpak, or an APK
  from the maker's website for phones without Google Play.
- **One recipe, one app, one version.** Where an app's phone and computer versions
  are numbered apart, each gets a recipe (`vivaldi`, `vivaldi-android`).
- **The summary is one plain sentence** saying what the app is for, without praise.
- **A checksum where the maker publishes one.** Crumpet Store then refuses a download that
  does not match.
- **A software source is said.** A maker's package that sets up the maker's own
  software source when it is installed (Chrome's adds `dl.google.com`) says so with
  `"adds_source"` on that file, one of the recipe's hosts. Crumpet Market asks the
  person first, and does not install a package that sets one up unannounced. A pull
  request that adds or changes it is looked at with particular care, as one that
  changes `hosts` is: from then on the person's system trusts that place for its
  updates.

## When a website changes

A recipe breaks when its website is rearranged. Every recipe is followed against the
real website once a day, and one that stops working gets an issue here. Mending it is
a pull request like any other.

## How the list is published

On every change to `main`, the recipes are put together (by `scripts/lists.py`) as
two files on the [`published`](../../tree/published) branch:

- `index-v2.json`, which Crumpet Fetch reads from 0.10.2 on: every recipe file as it is
  written;
- `index.json`, which the releases before 0.10.2 read: for each recipe only the copy
  for them. It keeps its form for as long as those releases are supported.

Each release also carries the list as it stood that day, for a first start with no
internet.

Beside them lie `tested.json`, the tests below, put together by `scripts/tests.py`, and
`reported-plugins.json`, checked by `scripts/reported.py`.

## Reported plugins

People share plugins for Crumpet Market from repositories of their own, and nobody checks them
first. [`reported-plugins.json`](reported-plugins.json) names the ones that were reported and
found to be `harmful`, to be somebody who only `pretends` to be another, or to share what they
have no `rights` to:

```json
{ "format": 1, "plugins": [ { "id": "owner/repository", "why": "harmful" } ] }
```

Crumpet Market doesn't show or add those, and tells whoever has one already. `owner/*` stands
for everything of that owner's. The list is empty until something is reported. To report a
plugin, or to object to an entry, open an issue here.

## Tests of apps

[`tests/`](tests) holds what Crumpet's own testers found when they tried an app: which
one, from which source, its version, on what device and system, the day, how it went,
and whether a person or an AI did it. Crumpet Market shows it on the app's tile and page
("Tested on Fedora Linux", "Did not work in our test"), and it counts a little in a
search. It is a trial of one copy on one device, and says no more than that.

A test is done like this, and otherwise not written down:

1. Install the app from the source the test names, on a system with nothing else changed
   for it: with Crumpet Market, or with what Crumpet Market would run (`flatpak install`,
   `winget install`, `adb install`).
2. Open it from the app menu, and do the thing it is for: load a page, play a file, write
   and save a note. Where the system has a copy of its own, see which of the two opened:
   only the one from the source counts.
3. Close it, open it again, and see that it still does.
4. Write down the version the app says it is, or its package:

   ```sh
   crumpet-fetch --as linux-x64-fedora tested new flathub:org.example.Notes \
     1.4.0 "Fedora Linux 43" works ai virtual
   ```

   `works` is for all three steps with nothing in the way. `works-with-notes` is for an app
   that works with something to know, and `fails` for one that does not get through them;
   both need a line that says what happened. A failure is tried twice before it is
   written down, and is kept like any other test.

`crumpet-fetch tested check tests/*.json` says whether a file is in shape. (Both commands
come with the first Crumpet Fetch after 0.11.0.)

- **A test is written once.** Once it is out, the checks refuse a change to it, and taking it away. One
  found to be wrong gets `"withdrawn"` with the reason, and then counts for nothing.
- **Nobody can pay for a test**, choose what is tested, or have a result changed. A maker
  who mended what failed is welcome to say so, and it is tried again.
- **An AI's test says so**, and so does one on a virtual machine: a graphics card, a
  touch screen or a remote control was then not part of it.

## Recipes for newer versions

Many copies of Crumpet Market never update themselves, so a recipe changed to use
something only a newer Crumpet Fetch reads must not take the app away from older
ones. Such a recipe gets a second file beside the first, `<id>@<word>.json`, and each
says which versions of Crumpet Fetch it is for, without overlapping:

```text
"fetch": "<0.12.0"      in google-chrome.json
"fetch": ">=0.12.0"     in google-chrome@0.12.json
```

Each copy of Crumpet Fetch uses the one for it. A recipe with no `fetch` is for every
version.

Before anything is published, every supported release reads the lists with its own
code, built from its tag (`scripts/readers.sh`), and a change that any of them would
refuse, where it is meant for that release, fails. The releases supported are the
latest two minor versions of Crumpet Fetch, every release of each (now every
0.10), and its `main`. A list only releases outside that window read is frozen,
and left where it is. The whole promise is in
[Crumpet Fetch's docs/VERSIONING.md](https://github.com/OnCrumpet/Crumpet-Fetch/blob/main/docs/VERSIONING.md).

## Licence

The recipes are facts about where software is published, the tests are what was seen when
trying it, and both are given to the public
domain under [CC0 1.0](LICENSE). The apps they lead to belong to their makers and
come under their makers' own terms.
