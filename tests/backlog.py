"""Live schedule selection with disposable local peers only."""
import json
import unittest
import work_batch


class Backlog(unittest.TestCase):
    def setUp(self):
        f = self.f = work_batch.Batch()
        self.addCleanup(f.doCleanups)
        f.setUp()
        p = self.p = f.p
        folder = p.tmp / "owner workspace.schedules"
        folder.mkdir(mode=0o700)
        self.path = folder / "queue.json"

    def create(self, *ids):
        for name in ids:
            (self.p.base / (name + ".js")).write_text("draft")
            self.assertIn("Saved " + name, self.p.drive(self.p.create.replace("label", name) + "q\n"))

    def rows(self, ids):
        return [dict(id=name, gate="keep", after=[]) for name in ids]

    def configure(self, rows, changed=None):
        def data(items):
            return json.dumps(dict(version="work-schedule-v1", jobs=items))
        self.path.write_text(data(rows))
        if changed:
            box = self.f.box
            box.write_text(box.read_text().replace('exec "$HOME/first"',
                f"""echo '{data(changed)}' > "{self.path}"\nexec "$HOME/first" """))

    def run_pool(self, ids, limit):
        lines = f"w\n@queue {limit}\ncontinue\n30\n"
        lines += "".join(f"allow {i}\n" for i in ids)
        out = self.p.drive(lines + f"start {limit}\nq\n")
        self.assertTrue(self.f.batch.exists(), out[-1000:])
        folder, = self.f.batch.iterdir()
        rows = self.p.call("batch-status", self.p.store, folder.name)
        return [r["status"] for r in rows], out

    def test_reprioritize_but_never_grant_new_jobs(self):
        self.create("extra", "later")
        ids = ["label", "extra", "other"]
        self.configure(self.rows(ids), self.rows(["later", "label", "other", "extra"]))
        states, out = self.run_pool(ids, 2)
        self.assertEqual(states, ["unchecked", "not_started", "unchecked"], out[-1400:])
        self.assertIn("Attempt limit reached", out)
        for name in ["extra", "later"]:
            self.assertFalse((self.p.saved / name / "job/coding-consent.json").exists())

    def test_dependency_edit_stops(self):
        ids = ["label", "other"]
        changed = self.rows(ids)
        changed[1]["after"] = ["label"]
        self.configure(self.rows(ids), changed)
        states, out = self.run_pool(ids, 2)
        self.assertEqual(states, ["unchecked", "not_started"], out[-1400:])
        self.assertIn("No further attempts", out)

    def test_blocked_job_costs_no_attempt(self):
        self.create("extra")
        ids = ["label", "extra", "other"]
        jobs = self.rows(ids)
        jobs[0]["gate"] = "text"
        jobs[1]["after"] = ["label"]
        self.f.rules("absent")
        self.configure(jobs)
        states, out = self.run_pool(ids, 2)
        self.assertEqual(states, ["failed", "blocked", "unchecked"], out[-1400:])

    def test_eight_turns(self):
        ids = ["label", "other"] + [f"draft{i}" for i in range(6)]
        self.create(*ids[2:])
        self.configure(self.rows(ids))
        for i, name in enumerate(ids):
            self.p.fake_peer("ok", name)
            self.f.box.replace(self.p.tmp / f"peer{i}")
        self.f.box.write_text("""#!/bin/sh
for i in 0 1 2 3 4 5 6 7; do
    if mkdir "$HOME/used$i"; then exec "$HOME/peer$i" "$@"; fi
done
exit 1
""")
        self.f.box.chmod(0o700)
        states, out = self.run_pool(ids, 8)
        self.assertEqual(states, ["unchecked"] * 8, out[-1400:])

    def test_oversize_and_invalid_cap(self):
        self.configure(self.rows([f"n{i}" for i in range(65)]))
        self.p.call("schedule", self.p.store, "queue", code=2)
        self.configure(self.rows(["label", "other"]))
        for count in ("0", "3", "65", "-1"):
            self.p.drive(f"w\n@queue {count}\nq\n")
        self.assertFalse(self.f.batch.exists())
        self.assertFalse(self.p.wire.exists())


if __name__ == "__main__":
    unittest.main()
