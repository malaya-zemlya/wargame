# Setup

## 1. Ask about the setup
Take what the request already says and don't ask for it again. Ask the rest together using the host's question tool (AskUserQuestion in Claude Code), with your recommendation first in each question:
- **Start point:** the date and the event that opens the game, if the request leaves either open. If the date is in the past, say that players will only know what was known then.
- **Fixed assumptions:** anything that must be true, or none.
- **Turn cap:** suggest 10.
- **Main question:** what the user most wants to learn. This guides who is a player and how fine-grained turns are.

If the tool isn't available, ask in a message and wait. If the request is too vague to name the sides, ask about that first.

## 2. Propose the players and stop
Propose 4 to 7 players. Don't research yet. If you aren't sure of something, such as who holds an office today, say that you will check it. For each, give the name, who it decides as, and why it makes independent decisions. List what stays in the environment, name the closest call you left out, and give the folder name you will use (short, lowercase, hyphens).

Look for a split inside a key side. A domestic opposition or rival faction can deserve its own player, because a single actor hides whether political will holds.

Tell the user that each player is a separate agent that researches and then runs every turn, so more players means more usage.

**Then wait for the user's OK.** If they change the list, show the new one briefly and carry on once they have clearly approved it.

**Propose the outcome questions in the same message:** 3 to 5 questions that the game will answer at the end, each with a fixed list of answers, such as "Did US troops land? yes / no". They make it possible to compare this game with its branches and quick runs.
- Start from the main question. Ask about what happened, not why, so that anyone reading the record would give the same answer. Avoid words that need judgement, such as "in dispute", or say in the question what counts.
- The answers must not overlap and must cover every ending. Include "unresolved" where the game could stop first.
- They are fixed once play starts, so that nobody picks questions to suit the result.
- Players must never see them, because knowing what is measured could change how they play.

## 3. Create the game
Run `game.py new SCENARIO`. If the name is taken, choose another; never overwrite. Fill in `scenario.md`. Record each approved outcome question with `game.py question SCENARIO "question" "answer" "answer"`, and keep them out of `scenario.md`, which players read.

## 4. Research the baseline
Fill in `baseline.md`, current as of today, or as of the start point if that is in the past. Cover force posture, geography, economic exposure, alliances and recent events. Keep it to public facts, with a source for each and marks on estimates and assumptions.

Read `sources.md` first and follow its order: official and primary sources, then independent specialists, then press. For talks between leaders, look for each side's own transcript or readout. Fill in the baseline's "Where to look first" section with the sources that matter for this game, because players can't open `sources.md`.

If the start point is in the future, carry today forward with scheduled events and no invented major shocks. Don't assume leaders stay in post if research shows they are under pressure: roll for it, with odds and reasons. If the result is public by the start point, put it in the baseline as an assumption, marked as rolled.

## 5. Start the players
Follow the player procedure in the invoking SKILL.md. Give each side a unique notes filename in lowercase letters, digits and single hyphens, such as `blue-team.md`, and record it in the scenario table. Both hosts need this form, and the first snapshot is refused without it. Tell each player:
- its side and who it decides as
- how to access the scenario, baseline and its own notes, `notes/<player>.md`, as specified by the host procedure
- the baseline date and the start point
- to set up now: research its own side and write its notes, covering leadership, decision process (including how far the leader listens to staff, and to whom), internal politics, the leader's personal and political goals and record on force, doctrine, red lines, and beliefs about each other player, which may be wrong

Say nothing about hidden facts or what other players are doing. Save each agent's ID and this session's ID in the Agents table in `state.md`.

Wait until every player has reported and its notes have been saved. Then check the baseline errors they reported, fix the real ones, and tell every player about each fix.

## 6. Write the hidden state
Fill in `state.md`. Roll the hidden facts that public sources can't settle, such as readiness, stocks and what a leader has been told, and the gap between a leader's belief and the truth. Use turn 0 for these rolls. Don't reveal the results to players, except what a side would know about itself, which goes in its first briefing.

Then start the ledger, as "The ledger" in `play.md` says: record each hidden fact, and which sides know, suspect or are wrong about it.

## 7. Save and stop
Run `game.py snapshot SCENARIO 0`. Tell the user in a few lines that the game is ready, where the files are, the main uncertainties in the baseline, and the span you propose for turn 1. Offer the hidden facts rather than listing them, in case the user wants to be surprised.

**Then wait for the go for turn 1.**
