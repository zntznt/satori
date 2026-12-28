// Linux experiment. Run only in isolated fixture directories.
use std::env;
use std::fs::{self, File};
use std::io::{self, Read, Write};

const HEADER: &str = "objective export v1 attempts=1\n";

fn gate(at: &str, point: &str) -> io::Result<()> {
    if at == point {
        println!("ready");
        io::stdin().read_exact(&mut [0])?;
    }
    Ok(())
}

fn decide(log: &str, action: &str, who: &str) -> (String, bool) {
    if log == HEADER {
        return match action {
            "status" => ("open".into(), false),
            "claim" => ("grant".into(), true),
            _ => ("denied".into(), false),
        };
    }
    for owner in ["A", "B"] {
        let claim = format!("{HEADER}claim {owner}\n");
        let receipt = format!("{claim}receipt {owner}\n");
        let closed = format!("{receipt}accept {owner}\n");
        let state = if log == claim { "pending" } else if log == receipt { "review" }
            else if log == closed { "closed" } else { continue };
        return match action {
            "status" => (format!("{state} {owner}"), false),
            _ if who != owner => ("denied".into(), false),
            _ if log.contains(&format!("{action} {owner}\n")) => ("replay".into(), false),
            "receipt" if log == claim => ("review".into(), true),
            "accept" if log == receipt => ("closed".into(), true),
            _ => ("denied".into(), false),
        };
    }
    ("corrupt".into(), false)
}

fn main() -> io::Result<()> {
    let args: Vec<_> = env::args().collect();
    let [_, action, who, at] = args.as_slice() else { std::process::exit(2) };
    if !matches!(who.as_str(), "A" | "B") ||
        !matches!(action.as_str(), "claim" | "receipt" | "accept" | "status") {
        std::process::exit(2);
    }
    gate(at, "start")?;
    let lock = File::options().create(true).append(true).open("lock")?;
    lock.lock()?;
    let log = fs::read_to_string("events")?;
    let (result, update) = decide(&log, action, who);
    if update {
        let mut tmp = File::create("new")?;
        write!(tmp, "{log}{action}")?;
        gate(at, "partial")?;
        writeln!(tmp, " {who}")?;
        tmp.sync_all()?;
        drop(tmp);
        gate(at, "prepared")?;
        fs::rename("new", "events")?;
        File::open(".")?.sync_all()?;
        gate(at, "committed")?;
    }
    println!("{result}");
    Ok(())
}
