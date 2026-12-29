#!/usr/bin/env python3
"""Files and dice for wargames. Run from the folder that holds game/, or pass --root.

  game.py list
  game.py new SCENARIO
  game.py packet SCENARIO PLAYER [--setup] [--section role|scenario|baseline|notes]
  game.py roll SCENARIO TURN "question" "outcome=weight" "outcome=weight" ... [--batch BATCH --run N]
  game.py snapshot SCENARIO TURN
  game.py branch SCENARIO TURN BRANCH [--current-scenario]
  game.py validate SCENARIO
  game.py fact SCENARIO TURN "statement" [--false | --open]
  game.py learn SCENARIO TURN FACT SIDES believes|suspects|rejects "how"
  game.py record SCENARIO TURN FILE
  game.py known SCENARIO [SIDE] [--since TURN]
  game.py rename-player SCENARIO OLD NEW
  game.py question SCENARIO "outcome question" "answer" "answer" ...
  game.py questions SCENARIO
  game.py answer SCENARIO QUESTION "answer" [--batch BATCH --run N]
  game.py explore SCENARIO TURN BATCH RUNS
  game.py outcomes SCENARIO [SCENARIO ...]

Outcome questions are fixed before play and answered once per game and once per quick run.
Quick runs live in game/SCENARIO/explore/BATCH/run-N/ and never touch the game's own records.

record enters many ledger lines at once. Each line of FILE is one fact or learn command
without the scenario and turn; "last" means the fact above it. Lines starting with # are notes:
  fact "Red has two launchers"
  learn last red believes "own forces"

The ledger (fact, learn, known) is hidden from players. SIDES is "all" or notes filenames
without .md, separated by commas. A side that believes a --false statement is wrong about it.

A roll is identified by its turn and question: asking again returns the logged result.
"""
from pathlib import Path
import argparse, csv, datetime, math, os, re, secrets, shlex, shutil, sys

TEMPLATES = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "templates")
HEADER = ["utc", "turn", "question", "odds", "roll_1_100", "result"]
SLUG = re.compile(r"[a-z0-9]+(-[a-z0-9]+)*")
LEDGER = ["utc", "turn", "fact", "truth", "side", "belief", "text"]
QUESTIONS = ["utc", "number", "question", "answers"]
ANSWERS = ["utc", "number", "answer"]
MAX_RUNS = 20
SAVED = ["scenario.md", "baseline.md", "state.md", "rolls.csv", "ledger.csv", "questions.csv", "notes", "turns"]


def name(text):
    if not SLUG.fullmatch(text):
        raise argparse.ArgumentTypeError(f"'{text}': use lowercase letters, digits and single hyphens")
    return text


def turn_number(text):
    if not text.isdigit():
        raise argparse.ArgumentTypeError(f"'{text}': the turn is a whole number, 0 for setup")
    return int(text)


def existing(root, scenario):
    path = os.path.join(root, "game", scenario)
    if not os.path.isdir(path):
        sys.exit(f"no scenario folder {path}; nothing done")
    return path


def copy(src, dst):
    if os.path.isdir(src):
        shutil.copytree(src, dst)
    else:
        shutil.copy2(src, dst)


def turns_in(folder):
    found = []
    if os.path.isdir(folder):
        for entry in os.listdir(folder):
            m = re.fullmatch(r"turn-(\d+)(\.md)?", entry)
            if m:
                found.append(int(m.group(1)))
    return sorted(found)


def status(turn_file):
    """The turn file's status in lowercase, or None if it has no status line, as in games run by hand."""
    with open(turn_file, encoding="utf-8") as f:
        m = re.search(r"^\**status:\**[ \t]*(.*)$", f.read(), re.I | re.M)
    return m.group(1).strip(" *.").lower() if m else None


def rolls_in(folder):
    return rows_in(folder, "rolls.csv", HEADER)


def rows_in(folder, file, header):
    """Return (rows, problems) for a log. Rows leave out unreadable lines."""
    log = os.path.join(folder, file)
    if not os.path.exists(log):
        return [], []
    with open(log, newline="", encoding="utf-8") as f:
        lines = list(csv.reader(f))
    if not lines or lines[0] != header:
        return [], [f"{file} has no valid header"]
    rows, bad = [], []
    for number, line in enumerate(lines[1:], 2):
        if len(line) == len(header) and line[1].isdigit():
            rows.append(dict(zip(header, line)))
        elif line:
            bad.append(f"{file} line {number} is damaged")
    return rows, bad


def add_rows(folder, file, header, rows):
    log = os.path.join(folder, file)
    is_new = not os.path.exists(log)
    now = datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")
    with open(log, "a", newline="", encoding="utf-8") as f:
        out = csv.writer(f)
        if is_new:
            out.writerow(header)
        out.writerows([now, *row] for row in rows)


def same(text):
    """Text with case and spacing evened out, for comparing questions and answers."""
    return " ".join(text.split()).casefold()


def record_folder(a):
    """The folder a roll or answer belongs to: the game's own, or one quick run's."""
    path = existing(a.root, a.scenario)
    if a.batch is None and a.run_number is None:
        return path
    if a.batch is None or a.run_number is None:
        sys.exit("give both --batch and --run, or neither; nothing recorded")
    path = os.path.join(path, "explore", a.batch, f"run-{a.run_number}")
    if not os.path.isdir(path):
        sys.exit(f"no quick run {path}; nothing recorded")
    return path


def questions_in(folder):
    """Return (questions as {number: (text, [answers])}, problems)."""
    rows, bad = rows_in(folder, "questions.csv", QUESTIONS)
    return {int(r["number"]): (r["question"], r["answers"].split(" | ")) for r in rows}, bad


def answers_in(folder):
    rows, bad = rows_in(folder, "answers.csv", ANSWERS)
    return {int(r["number"]): r["answer"] for r in rows}, bad


def batches_in(path):
    """Return {batch: [run folders in order]}."""
    top, found = os.path.join(path, "explore"), {}
    for batch in sorted(os.listdir(top)) if os.path.isdir(top) else []:
        folder = os.path.join(top, batch)
        if os.path.isdir(folder):
            runs = [e for e in os.listdir(folder) if re.fullmatch(r"run-\d+", e)]
            found[batch] = [os.path.join(folder, e) for e in sorted(runs, key=lambda e: int(e[4:]))]
    return found


def sides_in(folder):
    notes = os.path.join(folder, "notes")
    return sorted(f[:-3] for f in os.listdir(notes) if f.endswith(".md")) if os.path.isdir(notes) else []


def ledger_in(folder):
    """Return (facts by ID, latest belief by (fact, side), problems)."""
    rows, bad = rows_in(folder, "ledger.csv", LEDGER)
    facts, beliefs = {}, {}
    for r in rows:
        if not r["side"]:
            facts[r["fact"]] = r
        elif r["fact"] not in facts:
            bad.append(f"ledger.csv: {r['side']} learns {r['fact']}, which isn't recorded")
        else:
            beliefs[r["fact"], r["side"]] = r
    unknown = sorted({side for _, side in beliefs} - set(sides_in(folder)))
    if unknown:
        bad.append(f"ledger.csv names sides with no notes file: {', '.join(unknown)}")
    return facts, beliefs, bad


def bad_names(folder):
    notes = os.path.join(folder, "notes")
    files = sorted(f for f in os.listdir(notes) if not f.startswith(".")) if os.path.isdir(notes) else []
    return [f for f in files if not SLUG.fullmatch(f[:-3] if f.endswith(".md") else "")]


def problems_at(folder, turn, need_scenario=True, saved=False):
    """What stops this folder from being a true record of the game as it stood after this turn.

    saved: the turn is already in a snapshot, so a missing status line is accepted."""
    found = []
    for f in ("scenario.md", "baseline.md", "state.md", "notes"):
        if not os.path.exists(os.path.join(folder, f)) and (need_scenario or f != "scenario.md"):
            found.append(f"missing {f}")
    notes = os.path.join(folder, "notes")
    players = [f for f in os.listdir(notes) if f.endswith(".md")] if os.path.isdir(notes) else []
    if os.path.isdir(notes) and not players:
        found.append("no player notes")
    found += [f"notes/{f} is empty" for f in sorted(players) if not os.path.getsize(os.path.join(notes, f))]
    written = turns_in(os.path.join(folder, "turns"))
    if turn and turn not in written:
        found.append(f"missing turns/turn-{turn}.md")
    elif turn and status(os.path.join(folder, "turns", f"turn-{turn}.md")) not in (("complete", None) if saved else ("complete",)):
        found.append(f'turns/turn-{turn}.md is not marked "**Status:** complete"')
    found += [f"turns/turn-{n}.md is from a later turn" for n in written if n > turn]
    rows, bad = rolls_in(folder)
    later = sum(int(r["turn"]) > turn for r in rows)
    if later:
        found.append(f"rolls.csv has {later} roll(s) from a later turn")
    late = sum(int(r["turn"]) > turn for r in rows_in(folder, "ledger.csv", LEDGER)[0])
    if late:
        found.append(f"ledger.csv has {late} line(s) from a later turn")
    return found + bad + ledger_in(folder)[2]


def cmd_list(a):
    games = os.path.join(a.root, "game")
    names = sorted(d for d in os.listdir(games) if os.path.isdir(os.path.join(games, d))) if os.path.isdir(games) else []
    if not names:
        print(f"no games in {games}")
    for n in names:
        path = os.path.join(games, n)
        written, saved = turns_in(os.path.join(path, "turns")), turns_in(os.path.join(path, "snapshots"))
        line = f"{n}: last turn file {written[-1] if written else 'none'}, last snapshot {saved[-1] if saved else 'none'}"
        if not saved:
            line += "; setup unfinished"
        elif written and written[-1] > saved[-1]:
            line += f"; turn {written[-1]} unfinished"
        elif written and status(os.path.join(path, "turns", f"turn-{written[-1]}.md")) not in ("complete", None):
            line += f"; turn {written[-1]} was saved while unfinished"
        print(line)


def cmd_new(a):
    path = os.path.join(a.root, "game", a.scenario)
    if os.path.exists(path):
        sys.exit(f"{path} already exists; nothing changed. Resume it or choose another name.")
    for sub in ("notes", "turns", "snapshots"):
        os.makedirs(os.path.join(path, sub))
    for f in ("scenario.md", "baseline.md", "state.md"):
        shutil.copy(os.path.join(TEMPLATES, f), os.path.join(path, f))
    print(f"created {path}")


def cmd_packet(a):
    """Collect one Codex player's inputs. The caller is responsible for assigning the player."""
    folder = Path(existing(a.root, a.scenario))
    if folder.resolve() != Path(a.root).resolve() / "game" / a.scenario:
        sys.exit("refusing a linked game directory")
    files = {
        "role": Path(__file__).resolve().parents[1] / "agents" / "player.md",
        "scenario": folder / "scenario.md",
        "baseline": folder / "baseline.md",
        "notes": folder / "notes" / (a.player + ".md"),
    }
    sections = []
    for key, path in files.items():
        if a.section and key != a.section:
            continue
        if path.is_symlink() or path.parent.is_symlink():
            sys.exit(f"refusing a linked {key} file or directory")
        if key == "notes" and a.setup and not path.exists():
            text = "(No notes yet.)"
        else:
            if not path.is_file():
                sys.exit(f"missing {key} for {a.player}")
            text = path.read_text(encoding="utf-8")
        if key == "role":
            # The YAML header configures Claude's native player tools.
            text = text.split("\n---\n", 1)[-1]
        sections.append(f"## {key.upper()}\n{text.strip()}")
    print("\n\n".join(sections))


def cmd_roll(a):
    path = record_folder(a)
    pairs = []
    for o in a.outcomes:
        label, sep, weight = o.rpartition("=")
        if not sep or not label.strip() or not weight.strip().isdigit() or int(weight) == 0:
            sys.exit(f"'{o}' is not outcome=weight with a whole number above 0; nothing rolled")
        pairs.append((label.strip(), int(weight)))
    if len({l for l, _ in pairs}) != len(pairs):
        sys.exit("two outcomes have the same name; nothing rolled")
    total = sum(w for _, w in pairs)
    if len(pairs) < 2 or total != 100:
        sys.exit(f"need at least two outcomes with weights that sum to 100 (got {total}); nothing rolled")
    odds = "; ".join(f"{l} {w}%" for l, w in pairs)
    rows, bad = rolls_in(path)
    if bad:
        sys.exit(f"{'; '.join(bad)}; nothing rolled")
    for row in rows:
        if int(row["turn"]) == a.turn and same(row["question"]) == same(a.question):
            if row["odds"] != odds:
                sys.exit(f"turn {a.turn} already rolled this question with other odds ({row['odds']}) -> "
                         f"{row['result']}; nothing rolled. A different decision needs a different question.")
            print(f"[{int(row['roll_1_100']):3}] {row['question']} -> {row['result']} (already rolled; logged result)")
            return
    r, upto = secrets.randbelow(100) + 1, 0
    for result, w in pairs:
        upto += w
        if r <= upto:
            break
    add_rows(path, "rolls.csv", HEADER, [[a.turn, a.question, odds, r, result]])
    print(f"[{r:3}] {a.question} -> {result}")


def cmd_snapshot(a):
    path = existing(a.root, a.scenario)
    dest = os.path.join(path, "snapshots", f"turn-{a.turn}")
    if os.path.exists(dest):
        sys.exit(f"{dest} already exists; nothing changed")
    found = problems_at(path, a.turn)
    if a.turn and a.turn - 1 not in turns_in(os.path.join(path, "snapshots")):
        found.append(f"there is no snapshot of turn {a.turn - 1}")
    names = bad_names(path)
    if names and not a.turn:
        found.append(f"player filenames must be lowercase with hyphens: {', '.join(names)} (see rename-player)")
    if found:
        sys.exit(f"{'; '.join(found)}; no snapshot saved")
    temp = dest + ".partial"
    shutil.rmtree(temp, ignore_errors=True)
    os.makedirs(temp)
    for f in SAVED:
        if os.path.exists(os.path.join(path, f)):
            copy(os.path.join(path, f), os.path.join(temp, f))
    os.rename(temp, dest)
    print(f"saved {dest}")


def cmd_branch(a):
    path = existing(a.root, a.scenario)
    source = os.path.join(path, "snapshots", f"turn-{a.turn}")
    if not os.path.isdir(source):
        sys.exit(f"no snapshot {source}; nothing done")
    found = problems_at(source, a.turn, need_scenario=False, saved=True)
    if found:
        sys.exit(f"snapshot turn-{a.turn} can't be branched: {'; '.join(found)}; nothing done")
    if not os.path.exists(os.path.join(source, "scenario.md")) and not a.current_scenario:
        sys.exit("the snapshot has no scenario.md, and the current one may tell players about later rulings; "
                 "nothing done. To use it anyway, add --current-scenario and remove later rulings from the "
                 "copy before starting players.")
    dest = os.path.join(a.root, "game", f"{a.scenario}-{a.branch}")
    if os.path.exists(dest):
        sys.exit(f"{dest} already exists; nothing changed")
    os.makedirs(os.path.join(dest, "snapshots"))
    for f in SAVED:
        if os.path.exists(os.path.join(source, f)):
            copy(os.path.join(source, f), os.path.join(dest, f))
    if not os.path.exists(os.path.join(dest, "scenario.md")):
        shutil.copy2(os.path.join(path, "scenario.md"), dest)
        # The branch's own snapshot gets no copy, so it still shows what is missing.
        print("WARNING: scenario.md is the current one. Remove later rulings from it before starting players.")
    # Older snapshots have no questions. A branch keeps the game's, so the two can be compared.
    if not os.path.exists(os.path.join(dest, "questions.csv")) and os.path.exists(os.path.join(path, "questions.csv")):
        copy(os.path.join(path, "questions.csv"), dest)
    for sub in ("notes", "turns"):
        os.makedirs(os.path.join(dest, sub), exist_ok=True)
    copy(source, os.path.join(dest, "snapshots", f"turn-{a.turn}"))
    print(f"created {dest} from turn {a.turn}")


def cmd_validate(a):
    path = existing(a.root, a.scenario)
    written, saved = turns_in(os.path.join(path, "turns")), turns_in(os.path.join(path, "snapshots"))
    found = []
    if written and saved and written[-1] > saved[-1]:
        print(f"turn {written[-1]} is open: finish it and save a snapshot")
        found += [p for p in problems_at(path, written[-1]) if "not marked" not in p]
    else:
        found += problems_at(path, saved[-1] if saved else 0, saved=True)
    found += [f"notes/{f}: use lowercase letters, digits and hyphens (see rename-player)" for f in bad_names(path)]
    for label, numbers in (("turn file", written), ("snapshot", saved)):
        if numbers:
            found += [f"{label} for turn {n} is missing" for n in range(numbers[0], numbers[-1]) if n not in numbers]
    seen = set()
    for r in rolls_in(path)[0]:
        key = (r["turn"], same(r["question"]))
        if key in seen:
            found.append(f"turn {r['turn']} rolled twice: {r['question']}")
        seen.add(key)
    for n in saved:
        found += [f"snapshot turn-{n}: {p}" for p in problems_at(os.path.join(path, "snapshots", f"turn-{n}"), n, saved=True)]
    found += questions_in(path)[1] + answers_in(path)[1]
    if found:
        print("\n".join(found))
        sys.exit(f"{len(found)} problem(s) in {a.scenario}; nothing changed")
    print(f"{a.scenario}: no problems found")


def cmd_fact(a):
    path = existing(a.root, a.scenario)
    facts, _, bad = ledger_in(path)
    if bad:
        sys.exit(f"{'; '.join(bad)}; nothing recorded")
    text = " ".join(a.text.split())
    if not text:
        sys.exit("the statement is empty; nothing recorded")
    truth = "false" if a.false else "open" if a.open else "true"
    for number, r in facts.items():
        if r["text"].casefold() == text.casefold():
            if r["truth"] != truth:
                sys.exit(f"{number} already records this as {r['truth']}; nothing recorded")
            print(f"{number} (already recorded)")
            return
    number = f"F{len(facts) + 1}"
    add_rows(path, "ledger.csv", LEDGER, [[a.turn, number, truth, "", "", text]])
    print(number)


def cmd_learn(a):
    path = existing(a.root, a.scenario)
    facts, _, bad = ledger_in(path)
    sides = sides_in(path)
    chosen = sides if a.sides == "all" else [s.strip() for s in a.sides.split(",")]
    if a.fact not in facts:
        bad.append(f"no fact {a.fact}")
    elif int(facts[a.fact]["turn"]) > a.turn:
        bad.append(f"{a.fact} is from turn {facts[a.fact]['turn']}, after turn {a.turn}")
    wrong = [s for s in chosen if s not in sides]
    if wrong or not chosen:
        bad.append(f"no such side: {', '.join(wrong) or 'none given'} (sides: {', '.join(sides)})")
    if not a.how.strip():
        bad.append("say how the side learned it")
    if bad:
        sys.exit(f"{'; '.join(bad)}; nothing recorded")
    add_rows(path, "ledger.csv", LEDGER, [[a.turn, a.fact, "", s, a.belief, " ".join(a.how.split())] for s in chosen])
    print(f"{a.fact}: {', '.join(chosen)} {a.belief}")


def cmd_record(a):
    path = existing(a.root, a.scenario)
    if not os.path.isfile(a.file):
        sys.exit(f"no file {a.file}; nothing recorded")
    with open(a.file, encoding="utf-8") as f:
        lines = f.read().splitlines()
    facts, _, bad = ledger_in(path)
    known, sides, todo, last = dict(facts), sides_in(path), [], None
    by_text = {same(r["text"]): (number, r["truth"]) for number, r in facts.items()}
    # Check every line before writing any, so a mistake never leaves half a turn recorded.
    for n, line in enumerate(lines, 1):
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        try:
            words = shlex.split(line)
        except ValueError:
            bad.append(f"line {n}: the quotes don't match")
            continue
        flags = [w for w in words if w in ("--false", "--open")]
        plain = [w for w in words if w not in flags]
        if plain[:1] == ["fact"] and len(plain) == 2 and plain[1].strip() and len(flags) < 2:
            text, truth = " ".join(plain[1].split()), flags[0][2:] if flags else "true"
            last, old = by_text.get(same(text), (None, truth))
            if old != truth:
                bad.append(f"line {n}: {last} already records this as {old}")
            if last is None:
                last = f"F{len(known) + 1}"
                known[last], by_text[same(text)] = {"turn": a.turn}, (last, truth)
                todo.append([a.turn, last, truth, "", "", text])
        elif plain[:1] == ["learn"] and len(plain) == 5 and not flags:
            _, fact, who, belief, how = plain
            fact = last if fact == "last" else fact
            chosen = sides if who == "all" else [s.strip() for s in who.split(",")]
            wrong = [s for s in chosen if s not in sides]
            if fact not in known or int(known[fact]["turn"]) > a.turn:
                bad.append(f"line {n}: no such fact by turn {a.turn}")
            if wrong or not chosen:
                bad.append(f"line {n}: no such side: {', '.join(wrong) or 'none'}")
            if belief not in ("believes", "suspects", "rejects") or not how.strip():
                bad.append(f"line {n}: say believes, suspects or rejects, then how it was learned")
            todo += [[a.turn, fact, "", s, belief, " ".join(how.split())] for s in chosen]
        else:
            bad.append(f"line {n}: not a fact or learn line")
    now = {tuple(r[k] for k in LEDGER[1:]) for r in rows_in(path, "ledger.csv", LEDGER)[0]}
    if bad:
        sys.exit("; ".join(bad) + "; nothing recorded")
    # Running the same file again adds nothing.
    todo = [row for row in todo if tuple(str(x) for x in row) not in now]
    if todo:
        add_rows(path, "ledger.csv", LEDGER, todo)
    print(f"{sum(not r[3] for r in todo)} fact(s) and {sum(bool(r[3]) for r in todo)} belief(s) recorded")


def cmd_known(a):
    path = existing(a.root, a.scenario)
    facts, beliefs, bad = ledger_in(path)
    if bad:
        print("PROBLEMS: " + "; ".join(bad), file=sys.stderr)
    if not a.side:
        for number, f in facts.items():
            who = [f"{s} {b['belief']} (turn {b['turn']})" for (n, s), b in beliefs.items() if n == number]
            print(f"{number} [{f['truth']}] {f['text']}\n    {'; '.join(who) or 'no side has it'}")
        return
    if a.side not in sides_in(path):
        sys.exit(f"no such side: {a.side}")
    groups = {"KNOWS": [], "BELIEVES, NOT SETTLED": [], "WRONGLY BELIEVES": [], "SUSPECTS": [], "REJECTS": [],
              "DOESN'T HAVE (never reveal this in a briefing)": []}
    names = list(groups)
    for number, f in facts.items():
        b = beliefs.get((number, a.side))
        if not b:
            groups[names[5]].append(f"{number} [{f['truth']}] {f['text']}")
            continue
        key = {"true": 0, "open": 1, "false": 2}[f["truth"]] if b["belief"] == "believes" else 3 if b["belief"] == "suspects" else 4
        new = "NEW " if a.since is not None and int(b["turn"]) >= a.since else ""
        # A suspicion or rejection says nothing about the truth, so show that too.
        truth = f" [{f['truth']}]" if key in (3, 4) else ""
        groups[names[key]].append(f"{new}{number}{truth} {f['text']} (turn {b['turn']}: {b['text']})")
    print(f"HIDDEN. For the orchestrator only: {a.side}")
    for title, lines in groups.items():
        if lines:
            print(f"\n{title}\n  " + "\n  ".join(sorted(lines, key=lambda x: not x.startswith("NEW "))))


def cmd_rename_player(a):
    notes = os.path.join(existing(a.root, a.scenario), "notes")
    old, new = os.path.join(notes, a.old + ".md"), os.path.join(notes, a.new + ".md")
    if os.path.basename(a.old) != a.old or not os.path.isfile(old) or os.path.islink(old):
        sys.exit(f"no notes file {a.old}.md; nothing changed")
    # On a case-insensitive disk Blue.md and blue.md are the same file, which is fine to rename.
    if os.path.exists(new) and not os.path.samefile(old, new):
        sys.exit(f"{a.new}.md already exists; nothing changed")
    os.rename(old, new)
    ledger = os.path.join(os.path.dirname(notes), "ledger.csv")
    if os.path.exists(ledger):
        with open(ledger, newline="", encoding="utf-8") as f:
            lines = [[a.new if i == 4 and v == a.old else v for i, v in enumerate(line)] for line in csv.reader(f)]
        with open(ledger + ".partial", "w", newline="", encoding="utf-8") as f:
            csv.writer(f).writerows(lines)
        os.replace(ledger + ".partial", ledger)
    print(f"renamed {a.old}.md to {a.new}.md. Update the name in scenario.md and state.md, and restart this "
          "player from its notes. Snapshots keep the old name.")


def cmd_question(a):
    path = existing(a.root, a.scenario)
    questions, bad = questions_in(path)
    text, answers = " ".join(a.text.split()), [" ".join(x.split()) for x in a.answers]
    if len(answers) < 2 or not text or not all(answers) or len({same(x) for x in answers}) != len(answers):
        bad.append("give a question and at least two different answers")
    if any("|" in x for x in answers):
        bad.append("an answer can't contain |")
    for number, (asked, allowed) in questions.items():
        if same(asked) == same(text):
            if allowed != answers:
                sys.exit(f"Q{number} already asks this with other answers; nothing recorded")
            print(f"Q{number} (already recorded)")
            return
    folders = [path] + [run for runs in batches_in(path).values() for run in runs]
    if any(os.path.exists(os.path.join(f, "answers.csv")) for f in folders):
        bad.append("some questions are already answered, so the list is fixed")
    if bad:
        sys.exit(f"{'; '.join(bad)}; nothing recorded")
    number = max(questions, default=0) + 1
    add_rows(path, "questions.csv", QUESTIONS, [[number, text, " | ".join(answers)]])
    print(f"Q{number}")


def cmd_questions(a):
    questions, bad = questions_in(existing(a.root, a.scenario))
    if bad or not questions:
        sys.exit("; ".join(bad) or f"no outcome questions in {a.scenario}")
    for number, (text, answers) in questions.items():
        print(f"Q{number} {text}\n    {' | '.join(answers)}")


def cmd_answer(a):
    folder = record_folder(a)
    questions, bad = questions_in(existing(a.root, a.scenario))
    given, worse = answers_in(folder)
    bad += worse
    m = re.fullmatch(r"[Qq]?(\d+)", a.question)
    number = int(m.group(1)) if m else 0
    if number not in questions:
        bad.append(f"no question {a.question}")
    if bad:
        sys.exit(f"{'; '.join(bad)}; nothing recorded")
    answer = next((x for x in questions[number][1] if same(x) == same(a.answer)), None)
    if answer is None:
        sys.exit(f"'{a.answer}' isn't an answer to Q{number} ({' | '.join(questions[number][1])}); nothing recorded")
    if number in given:
        if given[number] != answer:
            sys.exit(f"Q{number} is already answered: {given[number]}; nothing recorded")
        print(f"Q{number}: {answer} (already recorded)")
        return
    add_rows(folder, "answers.csv", ANSWERS, [[number, answer]])
    print(f"Q{number}: {answer}")


def cmd_explore(a):
    path = existing(a.root, a.scenario)
    source, dest = os.path.join(path, "snapshots", f"turn-{a.turn}"), os.path.join(path, "explore", a.batch)
    questions, bad = questions_in(path)
    if not os.path.isdir(source):
        bad.append(f"no snapshot {source}")
    if not questions:
        bad.append("there are no outcome questions yet, so runs couldn't be compared (see question)")
    if not 1 <= a.runs <= MAX_RUNS:
        bad.append(f"a batch has 1 to {MAX_RUNS} runs")
    if os.path.exists(dest):
        bad.append(f"{dest} already exists")
    if bad:
        sys.exit(f"{'; '.join(bad)}; nothing done")
    for n in range(1, a.runs + 1):
        os.makedirs(os.path.join(dest, f"run-{n}"))
    shutil.copy(os.path.join(TEMPLATES, "brief.md"), os.path.join(dest, "brief.md"))
    print(f"created {dest} with {a.runs} run(s). Write its brief.md from {source}")


def share(k, n):
    """k of n as text, with the 95% Wilson interval, which stays sensible for small n."""
    z, p = 1.96, k / n
    mid, half = p + z * z / (2 * n), z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    low, high = (mid - half) / (1 + z * z / n), (mid + half) / (1 + z * z / n)
    return f"{k} of {n} ({100 * p:.0f}%, range {100 * low:.0f}-{100 * high:.0f}%)"


def cmd_outcomes(a):
    unfinished = []
    for scenario in a.scenarios:
        path = existing(a.root, scenario)
        questions, bad = questions_in(path)
        if bad or not questions:
            sys.exit("; ".join(bad) or f"no outcome questions in {scenario}")
        own, bad = answers_in(path)
        done = {}
        for batch, runs in batches_in(path).items():
            done[batch] = []
            for run in runs:
                given, worse = answers_in(run)
                bad += [f"{batch}/{os.path.basename(run)}: {p}" for p in worse]
                if set(given) == set(questions):
                    done[batch].append(given)
                else:
                    unfinished.append(f"{scenario}/{batch}/{os.path.basename(run)}")
        if bad:
            sys.exit("; ".join(bad))
        print(f"{scenario}")
        for number, (text, answers) in questions.items():
            print(f"\n  Q{number} {text}\n    the game: {own.get(number, 'not answered yet')}")
            for batch, finished in done.items():
                counts = [(x, sum(g[number] == x for g in finished)) for x in answers]
                shown = [f"{x}: {share(k, len(finished))}" for x, k in counts if k] or ["no finished runs"]
                print(f"    {batch}: " + "; ".join(shown))
        print()
    if unfinished:
        print("NOT COUNTED, unfinished: " + ", ".join(unfinished))
    print("Ranges cover chance between runs only. They say nothing about how well the model matches reality.")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--root", default=".", help="folder that holds game/ (default: current folder)")
    s = p.add_subparsers(dest="cmd", required=True)

    def in_run(c):
        c.add_argument("--batch", type=name, help="record in this batch of quick runs")
        c.add_argument("--run", type=turn_number, dest="run_number", help="which run of the batch")

    s.add_parser("list").set_defaults(run=cmd_list)
    c = s.add_parser("new"); c.add_argument("scenario", type=name); c.set_defaults(run=cmd_new)
    c = s.add_parser("packet", help="read one player's role, shared files and own notes")
    c.add_argument("scenario", type=name)
    c.add_argument("player", type=name, help="notes filename without .md")
    c.add_argument("--setup", action="store_true", help="allow absent initial notes")
    c.add_argument("--section", choices=["role", "scenario", "baseline", "notes"])
    c.set_defaults(run=cmd_packet)
    c = s.add_parser("roll"); c.add_argument("scenario", type=name); c.add_argument("turn", type=turn_number)
    c.add_argument("question"); c.add_argument("outcomes", nargs="+"); in_run(c); c.set_defaults(run=cmd_roll)
    c = s.add_parser("snapshot"); c.add_argument("scenario", type=name); c.add_argument("turn", type=turn_number)
    c.set_defaults(run=cmd_snapshot)
    c = s.add_parser("branch"); c.add_argument("scenario", type=name); c.add_argument("turn", type=turn_number)
    c.add_argument("branch", type=name)
    c.add_argument("--current-scenario", action="store_true",
                   help="use today's scenario.md if the snapshot has none; it may contain later rulings")
    c.set_defaults(run=cmd_branch)
    c = s.add_parser("validate", help="check a game for missing, damaged or out-of-order records")
    c.add_argument("scenario", type=name); c.set_defaults(run=cmd_validate)
    c = s.add_parser("fact", help="record a statement in the hidden ledger")
    c.add_argument("scenario", type=name); c.add_argument("turn", type=turn_number); c.add_argument("text")
    kind = c.add_mutually_exclusive_group()
    kind.add_argument("--false", action="store_true", help="the statement is untrue")
    kind.add_argument("--open", action="store_true", help="the truth isn't settled yet")
    c.set_defaults(run=cmd_fact)
    c = s.add_parser("learn", help="record that sides came to believe, suspect or reject a fact")
    c.add_argument("scenario", type=name); c.add_argument("turn", type=turn_number); c.add_argument("fact")
    c.add_argument("sides"); c.add_argument("belief", choices=["believes", "suspects", "rejects"])
    c.add_argument("how"); c.set_defaults(run=cmd_learn)
    c = s.add_parser("record", help="enter many ledger lines from a file, all or none")
    c.add_argument("scenario", type=name); c.add_argument("turn", type=turn_number); c.add_argument("file")
    c.set_defaults(run=cmd_record)
    c = s.add_parser("known", help="show who has what, or one side's view and what it lacks")
    c.add_argument("scenario", type=name); c.add_argument("side", nargs="?")
    c.add_argument("--since", type=turn_number, help="mark what the side learned from this turn on")
    c.set_defaults(run=cmd_known)
    c = s.add_parser("rename-player", help="move an older game's notes file to a valid name")
    c.add_argument("scenario", type=name); c.add_argument("old", help="current filename without .md")
    c.add_argument("new", type=name); c.set_defaults(run=cmd_rename_player)
    c = s.add_parser("question", help="fix an outcome question and its possible answers")
    c.add_argument("scenario", type=name); c.add_argument("text"); c.add_argument("answers", nargs="+")
    c.set_defaults(run=cmd_question)
    c = s.add_parser("questions", help="list the outcome questions")
    c.add_argument("scenario", type=name); c.set_defaults(run=cmd_questions)
    c = s.add_parser("answer", help="answer an outcome question for the game or for one quick run")
    c.add_argument("scenario", type=name); c.add_argument("question"); c.add_argument("answer")
    in_run(c); c.set_defaults(run=cmd_answer)
    c = s.add_parser("explore", help="create folders for a batch of quick runs from a snapshot")
    c.add_argument("scenario", type=name); c.add_argument("turn", type=turn_number)
    c.add_argument("batch", type=name); c.add_argument("runs", type=turn_number)
    c.set_defaults(run=cmd_explore)
    c = s.add_parser("outcomes", help="compare answers across games, branches and quick runs")
    c.add_argument("scenarios", type=name, nargs="+"); c.set_defaults(run=cmd_outcomes)
    a = p.parse_args()
    a.root = os.path.abspath(a.root)
    a.run(a)


if __name__ == "__main__":
    main()
