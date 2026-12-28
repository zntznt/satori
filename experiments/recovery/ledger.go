// Linux experiment. Run only in isolated fixture directories.
package main

import (
	"fmt"
	"os"
	"strings"
	"syscall"
)

const header = "objective export v1 attempts=1\n"

func must(err error) {
	if err != nil {
		panic(err)
	}
}

func gate(at, point string) {
	if at == point {
		fmt.Println("ready")
		var b [1]byte
		_, err := os.Stdin.Read(b[:])
		must(err)
	}
}

func decide(log, action, who string) (string, bool) {
	if log == header {
		if action == "status" {
			return "open", false
		}
		if action == "claim" {
			return "grant", true
		}
		return "denied", false
	}
	for _, owner := range []string{"A", "B"} {
		claim := header + "claim " + owner + "\n"
		receipt := claim + "receipt " + owner + "\n"
		closed := receipt + "accept " + owner + "\n"
		state, ok := map[string]string{claim: "pending", receipt: "review", closed: "closed"}[log]
		if !ok {
			continue
		}
		if action == "status" {
			return state + " " + owner, false
		}
		if who != owner {
			return "denied", false
		}
		if strings.Contains(log, action+" "+owner+"\n") {
			return "replay", false
		}
		if action == "receipt" && log == claim {
			return "review", true
		}
		if action == "accept" && log == receipt {
			return "closed", true
		}
		return "denied", false
	}
	return "corrupt", false
}

func main() {
	if len(os.Args) != 4 {
		os.Exit(2)
	}
	action, who, at := os.Args[1], os.Args[2], os.Args[3]
	if (who != "A" && who != "B") || (action != "status" && action != "claim" && action != "receipt" && action != "accept") {
		os.Exit(2)
	}
	gate(at, "start")
	lock, err := os.OpenFile("lock", os.O_RDWR|os.O_CREATE, 0600)
	must(err)
	defer lock.Close()
	must(syscall.Flock(int(lock.Fd()), syscall.LOCK_EX))
	log, err := os.ReadFile("events")
	must(err)
	result, update := decide(string(log), action, who)
	if update {
		tmp, err := os.Create("new")
		must(err)
		_, err = tmp.WriteString(string(log) + action)
		must(err)
		gate(at, "partial")
		_, err = tmp.WriteString(" " + who + "\n")
		must(err)
		must(tmp.Sync())
		must(tmp.Close())
		gate(at, "prepared")
		must(os.Rename("new", "events"))
		dir, err := os.Open(".")
		must(err)
		must(dir.Sync())
		must(dir.Close())
		gate(at, "committed")
	}
	fmt.Println(result)
}
