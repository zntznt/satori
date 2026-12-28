// Input is limited to trusted, well-formed benchmark fixtures.
use serde_json::Value;
use std::io::{self, BufRead};

fn assess(case: &Value) -> &'static str {
    let agreement = &case["agreement"];
    let required = agreement["requires"].as_object().unwrap();
    if required.is_empty() {
        return "invalid";
    }
    if case["pending"] == true {
        return "reconcile";
    }
    let matches = |item: &Value| {
        ["objective", "terms", "subject"]
            .iter()
            .all(|&key| item[key] == agreement[key])
    };
    let mut failed = false;
    let mut incomplete = false;
    for (criterion, source) in required {
        let mut pass = false;
        let mut fail = false;
        for row in case["evidence"].as_array().unwrap() {
            if row["current"] != true || !matches(row)
                || row["criterion"] != criterion.as_str() || &row["source"] != source
            {
                continue;
            }
            match row["verdict"].as_str() {
                Some("pass") => pass = true,
                Some("fail") => fail = true,
                _ => incomplete = true,
            }
        }
        if pass && fail {
            return "conflict";
        }
        failed |= fail;
        incomplete |= !pass;
    }
    if failed {
        return "failed";
    }
    if incomplete {
        return "incomplete";
    }
    let vote = &case["decision"];
    if matches(vote) && vote["packet"] == agreement["packet"] && vote["actor"] == agreement["owner"] {
        match vote["choice"].as_str() {
            Some("accept") => return "close",
            Some("reject") => return "rejected",
            _ => (),
        }
    }
    "review"
}

fn main() -> Result<(), Box<dyn std::error::Error>> {
    for line in io::stdin().lock().lines() {
        let case = serde_json::from_str(&line?)?;
        println!("{}", assess(&case));
    }
    Ok(())
}
