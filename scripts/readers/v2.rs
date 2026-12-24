//! Reads the published lists as a Crumpet Fetch with versioned lists (0.10.2 on, and
//! `main`) does, with that copy's own code, and says what it would refuse.
//! `scripts/readers.sh` copies this into a checkout of such a copy as an example.
//!
//! Usage: v2 <index-v2.json> <index.json> <version>... [--before <version>...]
//!
//! For each version, every entry of index-v2.json for it must be one it reads, and
//! no two copies of a recipe may be for the same version. index.json must hold, for
//! each id, exactly the copy this code would choose for the releases `--before` it
//! (which read that file and know nothing of ranges), so that what
//! `scripts/lists.py` put there agrees with how ranges are read here.

use crumpet_fetch::published;
use std::process::ExitCode;

fn main() -> ExitCode {
    let args: Vec<String> = std::env::args().skip(1).collect();
    let split = args
        .iter()
        .position(|arg| arg == "--before")
        .unwrap_or(args.len());
    let (given, before) = (&args[..split], args.get(split + 1..).unwrap_or(&[]));
    let [newer, older, versions @ ..] = given else {
        eprintln!("usage: v2 <index-v2.json> <index.json> <version>... [--before <version>...]");
        return ExitCode::from(2);
    };
    let read = |path: &str| std::fs::read_to_string(path).map_err(|e| format!("{path}: {e}"));
    let (newer_text, older_text) = match (read(newer), read(older)) {
        (Ok(a), Ok(b)) => (a, b),
        (Err(e), _) | (_, Err(e)) => {
            eprintln!("{e}");
            return ExitCode::from(2);
        }
    };
    let mut wrong = 0;
    for version in versions {
        let said = crumpet_fetch::recipe::list_problems(&newer_text, version);
        for one in &said {
            println!("✗ index-v2.json: {one}");
        }
        wrong += said.len();
        let listed = crumpet_fetch::recipe::listed(&newer_text, version);
        let count = listed.map(|listed| listed.chosen.len()).unwrap_or(0);
        println!("Crumpet Fetch {version} reads {count} recipes from index-v2.json");
    }
    // index.json, as the releases before read it: for each of them, what this code
    // chooses from index-v2.json, without the range they do not know.
    let entries = published::entries(&newer_text, "recipes").unwrap_or_default();
    let older_entries = published::entries(&older_text, "recipes").unwrap_or_default();
    for version in before {
        let mut chosen = published::choose(entries.clone(), version, |mut entry| {
            entry.as_object_mut()?.remove("fetch");
            Some(entry)
        })
        .chosen;
        let mut had = older_entries.clone();
        let id = |entry: &serde_json::Value| {
            entry
                .get("id")
                .and_then(|id| id.as_str())
                .unwrap_or("")
                .to_string()
        };
        chosen.sort_by_key(id);
        had.sort_by_key(id);
        if chosen != had {
            let ids = |all: &[serde_json::Value]| all.iter().map(id).collect::<Vec<_>>().join(", ");
            println!(
                "✗ index.json is not what Crumpet Fetch {version} should read.\n  It holds: {}\n  It should: {}",
                ids(&had),
                ids(&chosen)
            );
            wrong += 1;
        }
    }
    if wrong > 0 {
        ExitCode::FAILURE
    } else {
        ExitCode::SUCCESS
    }
}
