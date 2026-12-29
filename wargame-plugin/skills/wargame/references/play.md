# Play

## Run one turn
Only after the user says go for this turn. Include any event they inject or ruling they overrule.

1. **Open the turn file.** Copy the turn template to `turns/turn-<n>.md` with the status "in progress". Read `state.md`, especially "Due next".
2. **Set the span.** Hours in an acute crisis, weeks or months when things are slow. If a player promised a decision by a date inside the turn, get it this turn.
3. **Prepare all briefings together** and save them in the turn file. For each side, first run `game.py known SCENARIO SIDE --since <n-1>`. Include everything marked NEW that the side hasn't been told. Keep out everything under "Doesn't have", and state a wrong belief the way the side holds it. If a briefing needs something the side doesn't have, decide how it learned it and record that first. Send them in parallel as capacity allows. Use the player procedure in the invoking SKILL.md and check the agent IDs in `state.md`. Give the span, what the side now knows and how it learned it, the results of its own last actions, messages that reached it, and ask for its move. The exception is an opening surprise: see the rules.
4. **Hold every move until the last one is in.** Save each one in full in the turn file as it arrives. Don't adjudicate, or tell the user that a player has moved, until all are in. If a move decides its own result or leaves out a required part, send it back once.
5. **Compare each move with that player's own triggers, commitments and political goals.** If a trigger was crossed and the move does less than the notes say, without a self-interested reason, ask why. If a move doesn't fit how that leadership decides, such as a neutral staff paper from a leader who acts on instinct, send it back once. Then roll any decisions on force, as "Realistic decisions" in the rules says.
6. **Adjudicate** under the rules, writing odds and reasons in the turn file before each roll. Start each question with a short ID, such as "Q3 Does the convoy arrive?", and copy it exactly if you run the command again: `game.py` then returns the logged result instead of rolling. Two different decisions need two different questions.
7. **Go back to a player mid-turn only if** new information would arrive before an irreversible step, the leader could plausibly act on it, and standing orders don't settle it. Apply the same test to every side and to escalatory news as well as calming news. Each return is an extra chance to back down, so log which way it pushed, and report it as a ruling to check. Don't cut a turn short to stop a standing order from running.
8. **Write the headlines** in the turn file, as "Headlines" below says.
9. **Record.** Update the ledger, as "The ledger" below says. Finish the turn file, update every section of `state.md`, set the turn file's status to "complete", then run `game.py snapshot SCENARIO <n>`. It refuses a turn that isn't marked complete or that contains later records. Fix the cause; never mark an unfinished turn complete to get past it.
10. **Report and stop.** Use this order, and keep it short:
   - the headlines
   - the outcome in one or two sentences, and the game date
   - what happened
   - a table of what each side now believes, checked against `game.py known SCENARIO SIDE`
   - key rolls with their odds, and what you interpreted rather than rolled
   - clocks running
   - rulings to check, and weak spots
   - the span you propose for the next turn

   If the ending test in the rules is met, say so and offer the final report instead. Otherwise **wait for the next go.**

A finished snapshot is never overwritten. If the user overrules a ruling after the snapshot, correct `state.md` and the turn file, note the change and its date in both, tell any player whose knowledge changes, and carry the correction into the next turn's snapshot.

## Headlines
After each turn, write 8 to 12 headlines as news agencies around the world would have run them, so the user can see the turn at a glance.

- **Public facts only.** Leave out hidden facts, secret messages, dice and private motives. If the public has it wrong or only has a rumour, the headline does too: "Havana says", "reports", "unconfirmed". Check doubtful ones against the ledger.
- **One line each,** present tense, in date order, starting with the game date and the place it is reported from: "8 Jan, Havana: ...".
- **Spread them** over the regions and sides involved, including markets and public reaction. Let state media sound like state media, and label it.
- **Don't name real news outlets or journalists,** because these are invented stories. Use a place or "state media".
- **Nothing new.** A headline reports what the turn already settled. It never adds an event.

## The ledger
`ledger.csv` records who learned what, when and how. Players never see it. It backs up `state.md`; it doesn't replace it.

- **Record a fact** with `game.py fact SCENARIO <n> "statement"`, which prints its ID. Write one dated, checkable statement. Use `--false` for an untrue statement that some side believes, and `--open` if the truth isn't settled.
- **Record who has it** with `game.py learn SCENARIO <n> F12 SIDES believes|suspects|rejects "how"`. SIDES is `all` for public events, or names such as `blue,red`. The latest line for a side counts, so record a changed mind as a new line.
- **Record a side's own secrets too,** including what one part of a government hides from another.
- **Only what could change a decision or slip out by mistake.** Expect 5 to 15 facts a turn, not every detail.
- **An older game without a ledger:** record the hidden facts, wrong beliefs and secrets in `state.md` before the next briefing.

## Resume
A resume is not a go. It ends with the game ready and the user's next decision in front of them.

1. Read `scenario.md`, `baseline.md`, `state.md` and the latest turn file. Fill gaps that an older or hand-made game may have, such as a missing Agents table, without changing any facts.
2. Run `game.py validate SCENARIO`. It changes nothing. Tell the user about any problem and agree on a fix before the next turn. For an invalid player filename, use `game.py rename-player SCENARIO OLD NEW`, update the name in `scenario.md` and `state.md`, and restart that player from its notes. Damaged or duplicated records in old snapshots stay as they are.
3. Find where the game stopped with `game.py list`:
   - **No snapshot:** setup is unfinished. If `scenario.md` doesn't show that the user approved the players, ask for that first. Otherwise continue from the first setup step whose result is missing.
   - **A turn file newer than the last snapshot:** that turn was interrupted. The user already gave its go, but say what is done and what is left, and ask before finishing it. Keep all saved moves and logged rolls. Never repeat a roll already in `rolls.csv`.
   - **A turn saved while unfinished:** treat it as interrupted too. Finish it, and carry the result into the next turn's snapshot.
   - **Otherwise:** the next turn awaits a go.
4. Reconnect the players when the next briefing is due, not before:
   - If the session ID in `state.md` is this session's, send to the saved agent ID.
   - If it is another session's, or sending fails, start a fresh agent for that side using the host procedure. Give it the same details as in setup, say that it is taking over mid-game, and have it read `scenario.md`, `baseline.md` and its own notes before it answers the briefing. Don't ask it to redo its research, and don't fill in what you think it forgot from hidden files. Update the Agents table.
5. Tell the user where the game stands in a few lines, whether players were or will be restarted from their notes, and what you need from them.

## Branch
1. If the user hasn't said what should differ, ask. Then run `game.py branch SCENARIO TURN BRANCH`, with a short branch name. This makes a separate game in `game/<scenario>-<branch>/` and leaves the original alone. If it refuses because the snapshot has no `scenario.md`, tell the user. With their OK, add `--current-scenario`, then remove everything decided after that turn from the branch's copy before starting any player.
2. Record in the new `scenario.md` that it is a branch, from which turn, and the change if players may know it. Put a hidden change in `state.md` only. Clear the Agents table.
3. Start new players from the branch's own notes, as in "Resume". Never reuse the original game's agents, because they remember the other line of play.
4. Wait for a go before running a turn.

## End and report
Write the final report when the game ends or the user asks for it. If the game isn't over, say that the report covers it so far. Save it as `report.md` in the game folder and give the user a short summary with the path. It contains:
- **Timeline** of the run
- **Turning points:** the 3 to 5 decisions or rolls where it could most easily have gone differently, and where each alternative likely leads
- **Range of outcomes,** with your confidence and what it depends on most. One run is one path, so don't present its ending as the likely one.
- **Weakest parts:** thin research, a player acting implausibly, guesses that had to be made

Offer a branch from the turning point that would teach the most.
