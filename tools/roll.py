#!/usr/bin/env python3
"""Weighted roll using OS randomness. Appends every roll to game/SCENARIO/rolls.csv.
usage: roll.py SCENARIO TURN "question" "outcome=weight" "outcome=weight" ..."""
import sys, csv, os, secrets, datetime
if len(sys.argv) < 5: sys.exit(__doc__)
scenario, turn, q, *opts = sys.argv[1:]
games = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "game")
if scenario in ("", ".", "..") or "/" in scenario or not os.path.isdir(os.path.join(games, scenario)):
    sys.exit(f"no scenario folder game/{scenario}; nothing rolled")
pairs = [(o.rsplit("=",1)[0], int(o.rsplit("=",1)[1])) for o in opts]
total = sum(w for _, w in pairs)
if total != 100: sys.exit(f"weights sum to {total}, not 100")
r = secrets.randbelow(100) + 1
c = 0
for name, w in pairs:
    c += w
    if r <= c: res = name; break
log = os.path.join(games, scenario, "rolls.csv")
new = not os.path.exists(log)
with open(log, "a", newline="") as f:
    wr = csv.writer(f)
    if new: wr.writerow(["utc","turn","question","odds","roll_1_100","result"])
    wr.writerow([datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"), turn, q, "; ".join(f"{n} {w}%" for n,w in pairs), r, res])
print(f"[{r:3}] {q} -> {res}")
