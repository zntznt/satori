// Input is limited to trusted, well-formed benchmark fixtures.
use serde_json::Value;
use std::io::{self, BufRead};

fn corroborated(reports: &[&Vec<Value>]) -> bool {
    reports.iter().enumerate().any(|(i, left)| {
        reports[..i].iter().any(|right| {
            left.iter().all(|root| !right.contains(root))
        })
    })
}

fn assess(case: &Value) -> &'static str {
    let agreement = &case["agreement"];
    let required = agreement["requires"].as_object().unwrap();
    let corroborate = agreement["corroborate"].as_str();
    if required.is_empty() || corroborate.is_some_and(|key| !required.contains_key(key)) {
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
    let mut support = Vec::new();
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
                Some("pass") => {
                    pass = true;
                    if Some(criterion.as_str()) == corroborate {
                        if let Some(roots) = row["origins"].as_array() {
                            if !roots.is_empty() && roots.iter().all(|id| id.as_str().is_some_and(|s| !s.is_empty())) {
                                support.push(roots);
                            }
                        }
                    }
                }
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
    if incomplete || (corroborate.is_some() && !corroborated(&support)) {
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
