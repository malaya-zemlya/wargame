"""Offline compatibility tests. All game files and hook claims are temporary."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


class WargameTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix="wargame test ")
        self.addCleanup(tmp.cleanup)
        self.cwd = Path(tmp.name)
        self.game("new", "example")
        self.folder = self.cwd / "game" / "example"

    def game(self, *args, ok=True):
        result = subprocess.run(
            [sys.executable, str(ROOT / "scripts/game.py"), *args],
            cwd=self.cwd, capture_output=True, text=True,
        )
        self.assertEqual(result.returncode == 0, ok, result.stderr)
        if not ok:
            self.assertEqual(result.stdout, "")
        return result.stdout

    def test_package(self):
        claude = json.loads((ROOT / ".claude-plugin/plugin.json").read_text())
        codex = json.loads((ROOT / ".codex-plugin/plugin.json").read_text())
        for key in ("name", "version"):
            self.assertEqual(claude[key], codex[key])
        self.assertEqual(codex["hooks"], {"hooks": {}})
        entry = (ROOT / codex["skills"] / "wargame/SKILL.md").read_text()
        self.assertNotIn("CLAUDE_PLUGIN_ROOT", entry)
        self.assertIn('`fork_turns: "none"`', entry)
        player_text = "".join(l for l in entry.splitlines() if l.lstrip().startswith(">"))
        self.assertIn("Don't run commands", player_text)
        self.assertNotIn("game.py", player_text)
        for doc in ("start", "setup", "play", "rules", "sources", "quick-runs"):
            self.assertTrue((ROOT / f"skills/wargame/references/{doc}.md").is_file())

    def test_packet(self):
        for file, content in {
            "scenario.md": "public scenario", "baseline.md": "shared facts",
            "state.md": "SECRET state", "notes/red.md": "SECRET red",
            "rolls.csv": "SECRET log", "ledger.csv": "SECRET ledger", "turns/turn-1.md": "SECRET turn",
        }.items():
            (self.folder / file).write_text(content)
        command = ("packet", "example", "blue")
        self.game(*command, ok=False)
        initial = self.game(*command, "--setup")
        self.assertIn("No notes yet", initial)
        self.assertNotIn("SECRET", initial)
        (self.folder / "notes/blue.md").write_text("blue only")
        packet = self.game(*command)
        for expected in ("public scenario", "shared facts", "blue only", "Standing orders"):
            self.assertIn(expected, packet)
        self.assertNotIn("SECRET", packet)
        self.assertNotIn("omitClaudeMd", packet)
        self.assertEqual(self.game(*command, "--section", "notes"), "## NOTES\nblue only\n")

    def test_packet_rejects_paths_and_links(self):
        self.game("packet", "example", "../state", ok=False)
        self.game("packet", "../example", "red", "--setup", ok=False)
        (self.folder / "notes/red.md").symlink_to("../state.md")
        self.game("packet", "example", "red", "--setup", ok=False)
        (self.folder.parent / "alias").symlink_to("example", target_is_directory=True)
        self.game("packet", "alias", "blue", "--setup", ok=False)

    def test_save_resume_branch(self):
        notes = self.folder / "notes/red.md"
        notes.write_text("original")
        self.game("snapshot", "example", "0")
        notes.write_text("later")
        turn = self.folder / "turns/turn-1.md"
        turn.write_text("**Status:** in progress")
        self.assertIn("turn 1 unfinished", self.game("list"))
        self.game("roll", "example", "1", "Test", "A=50", "B=50")
        self.game("snapshot", "example", "1", ok=False)
        self.assertFalse((self.folder / "snapshots/turn-1").exists())
        self.assertIn("turn 1 unfinished", self.game("list"))
        turn.write_text("**Status:** complete")
        self.game("snapshot", "example", "1")
        self.game("snapshot", "example", "1", ok=False)
        self.assertIn("no problems", self.game("validate", "example"))
        self.assertIn("last snapshot 1", self.game("list"))
        self.game("branch", "example", "0", "alternate")
        self.assertIn("original", self.game("packet", "example-alternate", "red"))
        self.assertEqual(notes.read_text(), "later")
        self.assertFalse((self.folder.parent / "example-alternate/rolls.csv").exists())
        self.assertEqual(len((self.folder / "rolls.csv").read_text().splitlines()), 2)

    def finish(self, turn):
        (self.folder / f"turns/turn-{turn}.md").write_text("**Status:** complete")

    def test_snapshot_rejects_wrong_records(self):
        self.game("snapshot", "example", "0", ok=False)  # no players yet
        (self.folder / "notes/Blue_Team.md").write_text("blue")
        self.game("snapshot", "example", "0", ok=False)
        self.game("rename-player", "example", "Blue_Team", "blue-team")
        self.assertIn("blue", self.game("packet", "example", "blue-team"))
        self.finish(1)
        self.game("snapshot", "example", "1", ok=False)  # turn 0 was never saved
        self.game("snapshot", "example", "0", ok=False)  # turn 1 is already written
        (self.folder / "turns/turn-1.md").unlink()
        self.game("snapshot", "example", "0")
        self.finish(1)
        self.game("roll", "example", "2", "Early", "A=50", "B=50")
        self.game("snapshot", "example", "1", ok=False)  # holds a turn 2 roll

    def test_rename_player_never_overwrites(self):
        for player in ("Red_Team", "red"):
            (self.folder / f"notes/{player}.md").write_text(player)
        self.game("rename-player", "example", "Red_Team", "red", ok=False)
        self.game("rename-player", "example", "../state", "blue", ok=False)
        self.assertEqual((self.folder / "notes/red.md").read_text(), "red")

    def test_repeated_roll_returns_logged_result(self):
        roll = ("roll", "example", "1", "Q1 Does it arrive?")
        first = self.game(*roll, "yes=50", "no=50").strip()
        for _ in range(8):
            self.assertTrue(self.game(*roll, "yes=50", "no=50").startswith(first))
        self.game(*roll, "yes=90", "no=10", ok=False)
        self.game("roll", "example", "2", "Q1 Does it arrive?", "yes=50", "no=50")
        self.assertEqual(len((self.folder / "rolls.csv").read_text().splitlines()), 3)

    def test_branch_rejects_unsafe_snapshots(self):
        (self.folder / "notes/red.md").write_text("red")
        self.game("snapshot", "example", "0")
        saved = self.folder / "snapshots/turn-0"
        (saved / "scenario.md").unlink()
        self.game("branch", "example", "0", "old", ok=False)
        self.assertFalse((self.folder.parent / "example-old").exists())
        self.assertIn("WARNING", self.game("branch", "example", "0", "old", "--current-scenario"))
        (saved / "turns/turn-1.md").write_text("later")
        self.game("branch", "example", "0", "mixed", "--current-scenario", ok=False)

    def test_validate_finds_old_damage(self):
        (self.folder / "notes/red.md").write_text("red")
        self.game("snapshot", "example", "0")
        self.finish(1)
        self.game("snapshot", "example", "1")
        for file in (self.folder, self.folder / "snapshots/turn-1"):
            (file / "turns/turn-1.md").write_text("**Status:** in progress")
        self.assertIn("saved while unfinished", self.game("list"))
        result = subprocess.run([sys.executable, str(ROOT / "scripts/game.py"), "validate", "example"],
                                cwd=self.cwd, capture_output=True, text=True)
        self.assertEqual(result.returncode, 1)
        self.assertIn("snapshot turn-1: turns/turn-1.md is not marked", result.stdout)
        self.game("branch", "example", "1", "unfinished", ok=False)
        # Games run by hand have no status line. They stay usable once saved.
        (self.folder / "snapshots/turn-1/turns/turn-1.md").write_text("# Turn 1")
        self.game("branch", "example", "1", "by-hand")

    def test_ledger(self):
        for side in ("red", "blue"):
            (self.folder / f"notes/{side}.md").write_text(side)
        self.assertEqual(self.game("fact", "example", "0", "Red has two launchers").strip(), "F1")
        self.assertIn("F1 (already", self.game("fact", "example", "0", "red has two  launchers"))
        self.game("fact", "example", "0", "Red has no launchers", "--false")
        self.game("learn", "example", "0", "F1", "red", "believes", "own forces")
        self.game("learn", "example", "0", "F2", "blue", "believes", "satellite estimate")
        self.game("snapshot", "example", "0")
        self.game("fact", "example", "1", "The embassy is empty")
        self.game("learn", "example", "1", "F3", "all", "believes", "public")
        for bad in (("F9", "red"), ("F1", "green"), ("F1", "")):
            self.game("learn", "example", "1", *bad, "believes", "how", ok=False)
        self.game("learn", "example", "0", "F3", "red", "believes", "too early", ok=False)

        view = self.game("known", "example", "blue", "--since", "1")
        wrong, lacks = view.index("WRONGLY BELIEVES"), view.index("DOESN'T HAVE")
        self.assertIn("NEW F3", view[:wrong])
        self.assertIn("F2 Red has no launchers", view[wrong:lacks])
        self.assertIn("F1 [true] Red has two launchers", view[lacks:])
        self.game("learn", "example", "1", "F2", "blue", "rejects", "saw one")
        self.assertNotIn("WRONGLY BELIEVES", self.game("known", "example", "blue"))

        # A branch goes back to what was known then, and a rename keeps the record together.
        self.game("branch", "example", "0", "early")
        self.assertNotIn("embassy", self.game("known", "example-early"))
        self.game("rename-player", "example", "blue", "blue-team")
        self.assertIn("NEW F3", self.game("known", "example", "blue-team", "--since", "1"))
        self.finish(1)
        self.game("fact", "example", "2", "Later")
        self.game("snapshot", "example", "1", ok=False)

    def start_runs(self):
        (self.folder / "notes/red.md").write_text("red")
        self.game("question", "example", "Did troops land?", "yes", "no")
        self.game("question", "example", "How did it end?", "deal", "war", "unresolved")
        self.game("snapshot", "example", "0")
        self.game("explore", "example", "0", "base", "3")

    def test_questions_are_fixed_before_answers(self):
        self.assertEqual(self.game("question", "example", "Did troops land?", "yes", "no").strip(), "Q1")
        self.assertIn("already", self.game("question", "example", "did  troops land?", "yes", "no"))
        self.game("question", "example", "Did troops land?", "yes", "maybe", ok=False)
        for bad in (("One answer?", "yes"), ("Same?", "yes", "YES"), ("Bar?", "a | b", "c"), ("", "a", "b")):
            self.game("question", "example", *bad, ok=False)
        self.game("answer", "example", "Q9", "yes", ok=False)
        self.game("answer", "example", "Q1", "perhaps", ok=False)
        self.assertIn("Q1: yes", self.game("answer", "example", "Q1", "Yes"))
        self.assertIn("already", self.game("answer", "example", "Q1", "yes"))
        self.game("answer", "example", "Q1", "no", ok=False)
        self.game("question", "example", "A late one?", "yes", "no", ok=False)

    def test_quick_runs(self):
        self.game("explore", "example", "0", "early", "2", ok=False)  # no snapshot or questions yet
        self.start_runs()
        self.game("explore", "example", "0", "base", "3", ok=False)
        for turn, runs in (("0", "0"), ("0", "21"), ("7", "2")):
            self.game("explore", "example", turn, "other", runs, ok=False)
        roll = ("roll", "example", "1", "Q1 Strike?", "yes=50", "no=50")
        self.game(*roll, "--batch", "base", "--run", "1")
        self.game(*roll, "--batch", "base", "--run", "2")
        for bad in (("--batch", "base"), ("--run", "1"), ("--batch", "base", "--run", "9")):
            self.game(*roll, *bad, ok=False)
        self.assertFalse((self.folder / "rolls.csv").exists())  # the game's own log is untouched
        self.assertEqual(len((self.folder / "explore/base/run-1/rolls.csv").read_text().splitlines()), 2)

        for run, landed in (("1", "yes"), ("2", "no")):
            self.game("answer", "example", "Q1", landed, "--batch", "base", "--run", run)
            self.game("answer", "example", "Q2", "deal", "--batch", "base", "--run", run)
        self.game("answer", "example", "Q1", "yes", "--batch", "base", "--run", "3")
        table = self.game("outcomes", "example")
        self.assertIn("base: yes: 1 of 2 (50%", table)
        self.assertIn("deal: 2 of 2 (100%, range 34-100%)", table)
        self.assertIn("the game: not answered yet", table)
        self.assertIn("unfinished: example/base/run-3", table)
        self.assertIn("no problems", self.game("validate", "example"))
        self.assertFalse((self.folder / "snapshots/turn-0/explore").exists())
        self.game("question", "example", "A late one?", "yes", "no", ok=False)

    def test_branch_keeps_questions_but_not_answers(self):
        self.start_runs()
        self.game("answer", "example", "Q1", "yes")
        (self.folder / "snapshots/turn-0/questions.csv").unlink()  # as in an older game
        self.game("branch", "example", "0", "other")
        self.assertIn("Did troops land?", self.game("questions", "example-other"))
        self.assertIn("the game: not answered yet", self.game("outcomes", "example", "example-other"))
        self.assertFalse((self.folder.parent / "example-other/answers.csv").exists())

    def test_runner_hook(self):
        script = ROOT / "scripts/game.py"

        def check(tool, value, agent_id="one"):
            key = "command" if tool == "Bash" else "file_path"
            request = dict(agent_type="wargame:runner", agent_id=agent_id, tool_name=tool, cwd=str(self.cwd),
                           tool_input={key: value})
            output = subprocess.check_output(
                [sys.executable, str(ROOT / "scripts/guard_player.py")], cwd=self.cwd,
                input=json.dumps(request), text=True, env=dict(os.environ, CLAUDE_PLUGIN_DATA=str(self.cwd / "claims")))
            return json.loads(output)["hookSpecificOutput"]["permissionDecision"]

        base = "game/example/explore/base/"
        roll = f'python3 "{script}" roll example 1 "Q1 Strike (again); or wait?" "yes=50" "no=50"'
        mine = " --batch base --run 1"
        for tool, value in (("Read", base + "brief.md"), ("Write", base + "run-1/run.md"), ("Bash", roll + mine),
                            ("Bash", f'python3 "{script}" questions example'),
                            ("Bash", f'python3 "{script}" answer example Q1 "yes"' + mine)):
            self.assertEqual(check(tool, value), "allow", value)
        for tool, value in (("Read", "game/example/state.md"), ("Read", "game/example/report.md"),
                            ("Write", base + "brief.md"), ("Read", base + "run-2/run.md"), ("Read", base + "summary.md"),
                            ("Bash", roll), ("Bash", roll + " --batch base --run 2"), ("Bash", "cat game/example/state.md"),
                            ("Bash", roll + mine + "; cat x"), ("Bash", roll + mine + " > x"), ("Bash", roll + mine + "&&ls"),
                            ("Bash", roll + mine + "\nls"), ("Bash", roll.replace("Q1", "$(ls)") + mine),
                            ("Bash", f'python3 "{script}" known example'), ("Bash", f'python3 "{script}" outcomes example'),
                            ("Bash", "python3 other/game.py questions example"), ("Grep", ""), ("SendMessage", "")):
            self.assertEqual(check(tool, value), "deny", value)

    def test_record_is_all_or_nothing(self):
        for side in ("red", "blue"):
            (self.folder / f"notes/{side}.md").write_text(side)
        self.game("fact", "example", "0", "Old fact")
        batch = self.folder / "turns/ledger-1.txt"
        good = ('# turn 1\n\nfact "Red\'s ship sailed"\nlearn last red,blue believes "public"\n'
                'fact "Red has no fuel" --false\nlearn last blue suspects "rumour"\nlearn F1 all believes "leak"\n')
        for bad in ('learn last green believes "x"', 'fact', 'fact "a" --false --open', 'learn F9 red believes "x"',
                    'learn F1 red knows "x"', 'fact "open quote', 'fact "Old fact" --false', 'roll "x"'):
            batch.write_text(good + bad + "\n")
            self.game("record", "example", "1", str(batch), ok=False)
        batch.write_text('learn last red believes "no fact above"')
        self.game("record", "example", "1", str(batch), ok=False)
        self.assertEqual(len((self.folder / "ledger.csv").read_text().splitlines()), 2)
        batch.write_text(good)
        self.assertIn("2 fact(s) and 5 belief(s)", self.game("record", "example", "1", str(batch)))
        self.assertIn("0 fact(s) and 0 belief(s)", self.game("record", "example", "1", str(batch)))
        self.assertIn("F3 [false] Red has no fuel", self.game("known", "example", "blue"))
        self.assertIn("F2 Red's ship sailed", self.game("known", "example", "red"))
        self.game("snapshot", "example", "0", ok=False)  # the ledger holds turn 1 lines

    def test_claude_hook(self):
        def check(tool, path, agent="wargame:player", agent_id="test"):
            request = dict(agent_type=agent, agent_id=agent_id, tool_name=tool,
                           transcript_path=str(self.cwd / "session.jsonl"),
                           tool_input={"file_path": "game/example/" + path})
            output = subprocess.check_output(
                [sys.executable, str(ROOT / "scripts/guard_player.py")],
                cwd=self.cwd, input=json.dumps(request), text=True,
                env=dict(os.environ, CLAUDE_PLUGIN_DATA=str(self.cwd / "claims")),
            )
            return json.loads(output)["hookSpecificOutput"]["permissionDecision"] if output else None

        self.assertEqual(check("Read", "baseline.md"), "allow")
        self.assertEqual(check("Write", "notes/red.md"), "allow")
        self.assertEqual(check("Read", "notes/blue.md"), "deny")
        self.assertEqual(check("Read", "state.md"), "deny")
        self.assertEqual(check("Read", "ledger.csv"), "deny")
        self.assertEqual(check("Bash", ""), "deny")
        self.assertIsNone(check("Read", "state.md", "orchestrator"))

        # The starting prompt decides whose notes these are, not the first file opened.
        logs = self.cwd / "session/subagents"
        logs.mkdir(parents=True)
        prompt = {"type": "user", "message": {"content": f"Your notes: {self.folder}/notes/red.md."}}
        (logs / "agent-named.jsonl").write_text('{"type": "attachment"}\n' + json.dumps(prompt) + "\n")
        self.assertEqual(check("Read", "notes/blue.md", agent_id="named"), "deny")
        self.assertEqual(check("Read", "notes/red.md", agent_id="named"), "allow")
        self.assertEqual(check("Read", "notes/blue.md", agent_id="named"), "deny")
        self.assertEqual(check("Write", "notes/New_Side.md", agent_id="other"), "deny")


if __name__ == "__main__":
    unittest.main()
