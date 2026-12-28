// Decision exercise on trusted, well-formed cases; not an authorization service.
package main

import (
	"bufio"
	"encoding/json"
	"fmt"
	"log"
	"os"
)

type Target struct{ Objective, Terms, Subject string }
type Agreement struct {
	Target
	Packet, Owner string
	Requires      map[string]string
}
type Record struct {
	Target
	Criterion, Source, Verdict string
	Current                    bool
}
type Vote struct {
	Target
	Packet, Actor, Choice string
}
type Case struct {
	Agreement Agreement
	Evidence  []Record
	Decision  *Vote
	Pending   bool
}

func assess(c Case) string {
	a := c.Agreement
	if len(a.Requires) == 0 {
		return "invalid"
	}
	if c.Pending {
		return "reconcile"
	}
	failed, incomplete := false, false
	for key, source := range a.Requires {
		pass, fail, unsure := false, false, false
		for _, r := range c.Evidence {
			if !r.Current || r.Target != a.Target || r.Criterion != key || r.Source != source {
				continue
			}
			switch r.Verdict {
			case "pass":
				pass = true
			case "fail":
				fail = true
			default:
				unsure = true
			}
		}
		if pass && fail {
			return "conflict"
		}
		failed = failed || fail
		incomplete = incomplete || !pass || unsure
	}
	if failed {
		return "failed"
	}
	if incomplete {
		return "incomplete"
	}
	v := c.Decision
	if v != nil && v.Target == a.Target && v.Packet == a.Packet && v.Actor == a.Owner {
		switch v.Choice {
		case "accept":
			return "close"
		case "reject":
			return "rejected"
		}
	}
	return "review"
}

func main() {
	input := bufio.NewScanner(os.Stdin)
	for input.Scan() {
		var c Case
		if err := json.Unmarshal(input.Bytes(), &c); err != nil {
			log.Fatal(err)
		}
		fmt.Println(assess(c))
	}
	if err := input.Err(); err != nil {
		log.Fatal(err)
	}
}
