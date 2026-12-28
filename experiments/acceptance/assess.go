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
	Corroborate   *string
}
type Record struct {
	Target
	Criterion, Source, Verdict string
	Current                    bool
	Origins                    []string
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

func corroborated(reports [][]string) bool {
	for i, left := range reports {
		if len(left) == 0 {
			continue
		}
		roots := make(map[string]bool)
		for _, id := range left {
			roots[id] = true
		}
		if roots[""] {
			continue
		}
		for _, right := range reports[:i] {
			independent := len(right) > 0
			for _, id := range right {
				if id == "" || roots[id] {
					independent = false
					break
				}
			}
			if independent {
				return true
			}
		}
	}
	return false
}

func assess(c Case) string {
	a := c.Agreement
	if len(a.Requires) == 0 {
		return "invalid"
	}
	if a.Corroborate != nil {
		if _, ok := a.Requires[*a.Corroborate]; !ok {
			return "invalid"
		}
	}
	if c.Pending {
		return "reconcile"
	}
	var support [][]string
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
				if a.Corroborate != nil && key == *a.Corroborate {
					support = append(support, r.Origins)
				}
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
	if incomplete || (a.Corroborate != nil && !corroborated(support)) {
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
