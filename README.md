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

On every change to `main`, the recipes are put together as one file, `index.json`,
on the [`published`](../../tree/published) branch. That file is what Crumpet Store fetches.
Each release of Crumpet Store also carries the list as it stood that day, for a first start
with no internet.

## Licence

The recipes are facts about where software is published, and are given to the public
domain under [CC0 1.0](LICENSE). The apps they lead to belong to their makers and
come under their makers' own terms.
