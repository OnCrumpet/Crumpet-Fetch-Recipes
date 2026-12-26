//! Reads the tests of apps, and the list `scripts/tests.py` made of them, with the code
//! of a Crumpet Fetch that knows them (after 0.11.0), and says what it would refuse.
//! `scripts/readers.sh` copies this into a checkout of such a copy as an example.
//!
//! Usage: tested <folder of tests> <tested.json>

use crumpet_fetch::published::{range_of, VERSION};
use crumpet_fetch::tested::{as_list, read_folder, Known};
use std::process::ExitCode;

fn main() -> ExitCode {
    let args: Vec<String> = std::env::args().skip(1).collect();
    let [folder, list] = args.as_slice() else {
        eprintln!("usage: tested <folder of tests> <tested.json>");
        return ExitCode::from(2);
    };
    let now = crumpet_fetch::library::now_unix();
    let (tests, mut bad) = match read_folder(std::path::Path::new(folder), now) {
        Ok(read) => read,
        // (No folder is no tests: git keeps none that is empty.)
        Err(e) if e.kind() == std::io::ErrorKind::NotFound => (Vec::new(), Vec::new()),
        Err(e) => {
            eprintln!("{folder}: {e}");
            return ExitCode::from(2);
        }
    };
    // One for newer copies says so in "fetch": this one leaves it out, as it should.
    let all = bad.len();
    bad.retain(|(path, _)| {
        let text = std::fs::read_to_string(path).unwrap_or_default();
        let test = serde_json::from_str::<serde_json::Value>(&text).ok();
        test.and_then(|test| range_of(&test)).is_none_or(|range| range.fits(VERSION))
    });
    let left_out = all - bad.len();
    for (path, why) in &bad {
        println!("✗ {}: {why}", path.display());
    }
    let text = std::fs::read_to_string(list).unwrap_or_default();
    let value = |text: &str| serde_json::from_str::<serde_json::Value>(text).ok();
    // (A test nobody could read is told above; the list then differs for that alone.)
    let same = !bad.is_empty() || left_out > 0 || value(&text) == value(&as_list(&tests));
    if !same {
        println!("✗ {list} does not hold the tests as they are written");
    }
    let read = Known::parse(&text).is_some();
    if !read {
        println!("✗ {list} is no list of tests to it, or longer than it reads");
    }
    println!("it reads {} tests, and leaves out {left_out} for newer copies", tests.len());
    match bad.is_empty() && same && read {
        true => ExitCode::SUCCESS,
        false => ExitCode::FAILURE,
    }
}
