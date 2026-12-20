//! Reads a published list exactly as a Crumpet Fetch from before versioned lists
//! (0.10.0, 0.10.1) does, with that release's own code, and says which entries it
//! would refuse. `scripts/readers.sh` copies this into a checkout of such a release
//! as an example and runs it there: those releases carry no checker of their own.
//!
//! Usage: v1 recipes|run-recipes <list.json>
//! Fails when the release would not read the list at all, or would leave out any
//! entry in it: everything in a list such a release reads is meant for it.

use std::process::ExitCode;

fn main() -> ExitCode {
    let args: Vec<String> = std::env::args().skip(1).collect();
    let [kind, path] = args.as_slice() else {
        eprintln!("usage: v1 recipes|run-recipes <list.json>");
        return ExitCode::from(2);
    };
    let text = match std::fs::read_to_string(path) {
        Ok(text) => text,
        Err(e) => {
            eprintln!("{path}: {e}");
            return ExitCode::from(2);
        }
    };
    let entries: Vec<serde_json::Value> = serde_json::from_str::<serde_json::Value>(&text)
        .ok()
        .and_then(|list| list.get("recipes").and_then(|r| r.as_array()).cloned())
        .unwrap_or_default();
    // The release's own reading of the whole list: what a device does with it.
    let read: Option<Vec<String>> = match kind.as_str() {
        "recipes" => {
            crumpet_fetch::recipe::shelf(&text).map(|all| all.into_iter().map(|r| r.id).collect())
        }
        "run-recipes" => crumpet_fetch::runrecipe::shelf(&text)
            .map(|all| all.into_iter().map(|r| r.id).collect()),
        _ => {
            eprintln!("usage: v1 recipes|run-recipes <list.json>");
            return ExitCode::from(2);
        }
    };
    let Some(read) = read else {
        println!("✗ {path}: this release does not read it as a list at all");
        return ExitCode::FAILURE;
    };
    let mut refused = 0;
    for (at, entry) in entries.iter().enumerate() {
        let id = entry
            .get("id")
            .and_then(|id| id.as_str())
            .unwrap_or("?")
            .to_string();
        // Why, by the release's own code: not a recipe to it, or one it holds wrong.
        let why = match kind.as_str() {
            "recipes" => {
                match serde_json::from_value::<crumpet_fetch::recipe::Recipe>(entry.clone()) {
                    Err(e) => Some(format!("not a recipe to it: {e}")),
                    Ok(recipe) => recipe.problem(),
                }
            }
            _ => match serde_json::from_value::<crumpet_fetch::runrecipe::RunRecipe>(entry.clone())
            {
                Err(e) => Some(format!("not a run recipe to it: {e}")),
                Ok(recipe) => recipe.problem(),
            },
        };
        let first = entries[..at]
            .iter()
            .any(|before| before.get("id") == entry.get("id"));
        match why {
            Some(why) => {
                println!("✗ {id} (entry {}): refused: {why}", at + 1);
                refused += 1;
            }
            // Such a release keeps the first of an id and passes the rest by.
            None if first => {
                println!(
                    "✗ {id} (entry {}): a second entry of this id, which it passes by",
                    at + 1
                );
                refused += 1;
            }
            None if !read.contains(&id) => {
                println!("✗ {id} (entry {}): left out of the list", at + 1);
                refused += 1;
            }
            None => {}
        }
    }
    println!(
        "{} of {} entries read",
        entries.len() - refused,
        entries.len()
    );
    if refused > 0 {
        ExitCode::FAILURE
    } else {
        ExitCode::SUCCESS
    }
}
