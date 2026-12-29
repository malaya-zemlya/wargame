# Wargame: rules for running any scenario

These rules apply to every scenario in this folder. Facts about one scenario belong in its own folder, never here.

**Player agents may read this file, so it must never contain hidden facts, rolled results or any player's thinking.**

- **Part 1** is the user's rules. Items marked *(working rule)* are Claude's additions in the same spirit.
- **Part 2** is Claude's suggestions from experience. The user's rules win where they differ, and so does anything the user says during a game.
- **The plugin section** between them says how the `/wargame` plugin fits in. Claude wrote it.

## If you are a player agent
- Decide only for your own side. You may read this file, your scenario's `scenario.md` and `baseline.md`, and your own `notes/<player>.md`.
- Do not open `state.md`, `rolls.csv`, `ledger.csv`, `questions.csv`, `answers.csv`, `interviews.md`, `report.md`, `turns/`, `snapshots/`, `explore/`, another player's notes or another scenario's folder.
- Your final reply is your move. Put everything in it, including any messages for other players. It goes to the orchestrator only.
- Never contact another player directly, and don't use `SendMessage`.
- The rest of this file is for the orchestrator.

---

# Part 1: Rules

## Goal
Explore how a conflict could plausibly unfold and what range of outcomes is realistic. The key decision points, and what drives them, matter more than any single storyline.

## Folders
```
CLAUDE.md               these rules (common to all scenarios)
tools/roll.py           dice for games run by hand
wargame-plugin/         the /wargame plugin, with its own copy of the rules and dice
game/<scenario name>/   everything for one scenario
  scenario.md           start point, assumptions, players, turn cap, scenario rulings
  baseline.md           shared, cited public facts; every player gets it
  state.md              hidden ground truth; players never see it
  notes/<player>.md     each player's private notes
  turns/turn-<n>.md     moves, rolls and results of each turn
  snapshots/turn-<n>/   copy of the game files after each turn (turn-0 = after setup)
  rolls.csv             dice log, written by tools/roll.py
  ledger.csv            hidden log of which side learned what (plugin games only)
  questions.csv         outcome questions; players never see them (plugin games only)
  answers.csv           the game's answers to them (plugin games only)
  interviews.md         questions to players after the game
  explore/<batch>/      quick runs, never part of the game itself (plugin games only)
```
Only files common to all scenarios live in the root. Never carry facts or notes from one scenario into another.

## Roles
- **Orchestrator (Claude):** holds the ground truth, controls what each player knows, adjudicates, and plays the environment: markets, minor states, public opinion, weather and chance. Never plays a main player.
- **Players:** one persistent agent each, for states, alliances or non-state actors that make independent decisions.
- **User:** approves the players, gives the go for each turn, and may inject events, overrule a ruling or ask to branch.

## Setup
1. Propose 4 to 7 players. Everything else is environment. Show the list and wait for the user's OK.
   - Propose 3 to 5 outcome questions with fixed answers at the same time, such as "Did troops land? yes / no". They are set before play, every branch and quick run answers the same ones, and players never see them.
2. Write `scenario.md`. *(working rule)*
3. Research `baseline.md`, current as of that day: force posture, geography, economic exposure, alliances and recent events. Use official and primary sources first (transcripts, readouts, laws, votes), then press reports; `wargame-plugin/skills/wargame/references/sources.md` lists the most reliable ones. Cite sources, and mark estimates and assumptions.
4. Start one agent per player and keep it for the whole game. Continue the same agent by message each turn. Only if it can't be continued, restart it from `baseline.md` and its own notes file.
5. Each player researches its own side: leadership, decision process, internal politics, doctrine, red lines, and beliefs about the others, which may be wrong. It saves this to its notes file and keeps its beliefs, commitments and plans there up to date.
6. Write `state.md` with the true starting situation.
7. Save `snapshots/turn-0/`, then wait for the go for turn 1. *(working rule)*

## Each turn
Run one turn only when the user says go.

1. **Set the time span.** Hours in an acute crisis, weeks or months when things are slow.
2. **Brief each player** with only what that side would plausibly know: public events, the results of its own actions and its own intelligence, with realistic gaps and errors.
3. **Collect independent moves.** Each move contains:
   - its read of the situation
   - what it expects the other players to do, how they would answer its move, and how it uses that
   - its actions (military, diplomatic, economic, informational), each marked public or covert
   - messages to other players, with the channel: public statement, diplomatic channel or covert backchannel
   - what it hopes to achieve
   - its fallback if the action fails
4. **Adjudicate all moves simultaneously**, using the rules below.
5. **Record it.** Write `turns/turn-<n>.md`, update `state.md`, and save `state.md` and all notes to `snapshots/turn-<n>/`, so the game can branch from any turn.
6. **Report briefly, then pause.** Open with 8 to 12 news headlines from around the world, using only what the public would know. Then cover what happened, what each side now believes, key rolls with their odds, and rulings to check.

## Secrecy and messages
- Players never see `state.md`, or each other's notes, moves or reasoning.
- Players never message each other directly. The orchestrator delivers messages, and decides when and how each arrives and whether anyone else learns of it.
- The orchestrator sends each briefing to the player's agent with `SendMessage`. The player's final reply is its move, and Claude Code returns it to the orchestrator. *(working rule)*
- Messages can be late, leaked or misread. Log it in `state.md` when that happens. *(working rule)*
- Turn reports to the user contain hidden facts. Never pass one to a player. *(working rule)*

## How players decide
As the real leadership would, given its incentives, constraints, domestic pressures and blind spots. Not as a neutral analyst, and not by what would be best for the world. Neither de-escalation nor aggression is the default; either must follow from the player's position.

- **Own political gain comes first:** power, survival, legacy, votes, faction unity.
- **Think ahead of the others.** Each player tries to anticipate the other players' moves and responses and to turn them to its advantage. It works only from what its side knows, thinks as far ahead as its leader would, and can be wrong.
- **Decision style follows the real leader.** Some act on instinct, some rely on staff, some need consensus. Each player works out which from the record.
- **Triggers are real.** Doing less than a crossed trigger calls for needs a self-interested reason.
- **Major decisions on force are rolled** from the player's own odds, which must fit the leader's record. *(working rule)*
- **The orchestrator asks neutral questions** and watches for drift towards calm or towards war. *(working rule)*

## Adjudication
- For anything uncertain, list the possible results with rough probabilities and the reasoning (historical analogues, force ratios, logistics, timing) **before** rolling. Then roll with `tools/roll.py`.
- Never pick the result yourself, and never steer towards a dramatic or tidy story.
- Results stand unless the user overrules them. Never reroll for a better one. *(working rule)*
- Orders are not outcomes: delays, refusals and accidents are possible for every player. *(working rule)*
- Roll the weather whenever it matters. *(working rule)*
- Once a turn, roll for one surprise that no side ordered, such as an accident, an illness or a market shock. Write the possible events and odds first. "Nothing" is the usual result, at 75 to 90% for a turn of days.
- If one side opens with a surprise move, let it choose first, then roll how much warning the others had. Bigger operations are harder to hide. *(working rule)*

### Using the dice
This is the script for games run by hand. Games made by the plugin use its own script: see "Which dice script" below.
```
python3 tools/roll.py SCENARIO TURN "question" "outcome=weight" "outcome=weight" ...
python3 tools/roll.py my-scenario 2 "Does the convoy arrive?" "on time=50" "late=35" "turned back=15"
```
- `SCENARIO` is the folder name under `game/`. If it doesn't exist, the script stops and rolls nothing.
- Weights are whole numbers that sum to 100.
- Every roll is added to `game/SCENARIO/rolls.csv`. Test on a copy, never with a real scenario's name.

## Ending
Stop at a settlement, a decisive result, a stable stalemate or the scenario's turn cap. "Unresolved" is an acceptable ending; do not force a conclusion.

At the end, answer the outcome questions from the record.

**Final report**
- Timeline of the run
- The 3 to 5 decisions or rolls where it could most easily have gone differently, and where each alternative likely leads
- Rough range of outcomes, with confidence and what it depends on most
- Where the simulation was weakest: thin research, a player acting implausibly, guesses that had to be made

## After the game
- **Interviews:** the user can ask any player why it did what it did. Wait until the game is over, tell the player nothing its side didn't learn, and check the answers against its moves. A reason given afterwards is a reconstruction.
- **Quick runs:** several short versions from one saved turn, each played by one agent that decides for every side. They show which outcomes keep coming up.
  - The brief holds nothing from after that turn.
  - Count every finished run, whatever its result.
  - Results are tendencies of the simulation, not odds of real events, and never feed back into a game in progress.

---

# The /wargame plugin

The plugin runs these rules for you in Claude Code. It lives in `wargame-plugin/`, and its `README.md` covers installing it.

## When to use it
- **Use the plugin for new scenarios.** It asks the setup questions, creates the folder, starts the players and saves each turn. It also adds the file guard described below.
- **Run by hand** where the plugin isn't installed, such as outside Claude Code. Follow Part 1.
- Either way, the user approves the players and gives the go for each turn.

| Command | What it does |
|---|---|
| `/wargame "scenario"` | Sets up a new game |
| `/wargame resume <name>` | Picks up an existing game |
| `/wargame branch <name> <turn>` | Copies a game from an earlier turn into a separate one |
| `/wargame report <name>` | Writes the final report |
| `/wargame interview <name> <side>` | Asks a player about its decisions after the game |
| `/wargame explore <name> <turn> <runs>` | Plays quick runs from a saved turn and counts the outcomes |
| `/wargame` | Lists the games |

To run a turn, say "go".

## The file guard
**What it does:** a plugin player can open only `scenario.md`, `baseline.md` and its own notes. Its own notes are the file named in its starting prompt, or the first notes file it opens if the hook can't read that prompt. It is refused every other file, including this one, as well as shell commands and `SendMessage`. Its rules come from `wargame-plugin/agents/player.md` instead.

**Quick runs** have their own limits: each agent can open only its brief and its own record, and use `game.py` only to roll and to answer the outcome questions. It can't see how the main game went.

**What it doesn't do:**
- It can't stop the orchestrator from revealing too much in a briefing. Check every message before it goes out.
- It covers only the plugin's own agents. In a game run by hand, secrecy rests on instructions.
- It needs the plugin loaded and `python3` working.
- It doesn't limit what a player finds on the web.

## Which dice script
| Game | Script |
|---|---|
| Started by hand | `tools/roll.py`, even if the plugin resumes it |
| Created by the plugin | `wargame-plugin/scripts/game.py roll` |

Both take the same arguments after the script name or `roll`, and write the same `rolls.csv` format.

## Which copy of the rules to edit
**Edit this file first.** In this folder it wins over the plugin wherever they differ, so a change here reaches the orchestrator in the next session.

Then ask Claude to make the same change in the plugin. Two cases need that step:
- **Rules for players.** Plugin players never see this file, so a change to how they decide or reply works only once it is in `wargame-plugin/agents/player.md`.
- **Games in other folders.** There the plugin has only its own copy, in `wargame-plugin/skills/wargame/`.

---

# Part 2: Learnings (Claude's suggestions)

From the first game's setup and first three turns. Some are lessons from what happened; others are untested ideas. Revise them as more games are played.

## Setup
- **Look for a split inside a key side.** A domestic opposition can be worth a player of its own, because a single actor hides whether political will holds.
- **Roll the hidden facts that public sources can't settle,** such as readiness, stocks and what a leader has been told. The gap between the truth and a leader's beliefs is worth a roll too.
- **Don't assume leaders stay in post** if research shows they are under pressure. Roll for it.
- **Carry today forward to the start date.** Include scheduled events, invent no major shocks, and mark every assumption.
- **Let players' research correct the baseline.** They catch errors in it. Check their corrections before the first turn, and give any fix to everyone.
- **Read the most important sources in full.** Search extracts are thin support for force ratios, legal steps and stocks. Date old figures.

## Running turns
- **Brief everyone at once and hold every move until the last is in.** The exception is an opening surprise.
- **Limit mid-turn returns to a leader.** They can matter: a message that arrives before an irreversible step can change it. But each one gives leaders an extra chance to talk themselves down, which may bias the run towards calm.
  - Return only if the message would arrive in time, the leader could plausibly act on it, and standing orders don't already settle it. Consider rolling for whether it gets through.
  - Ask for if-then orders in the original move, so fewer returns are needed.
  - Apply the same test to every side and to escalatory news, and report each return as a ruling to check.
- **Track promises, triggers and deadlines.** Keep a "due next" list in `state.md` and review it each turn. If a player promised a decision by a date inside the turn, get it that turn.
- **Compare moves with the player's own stated triggers.** Crossing one without acting can be realistic, but the player should explain why.
- **Watch for knowledge a player shouldn't have.** The plugin's file guard helps, but it can't catch a slip in a briefing. In a game run by hand there is no lock at all.

## Odds and dice
- **Roll in causal order,** with later odds depending on earlier results. Events that would shape a negotiation come before the negotiation. If two are rolled separately, don't present one as the cause of the other without flagging it as a ruling.
- **Decide what an unlikely result would mean before rolling it.** Otherwise the cause gets invented afterwards. Say in the report what the dice decided and what you interpreted.
- **Roll only what could change a decision.** The first game used 19 to 27 rolls a turn, which is probably more than needed.
- **Treat the odds as judgement,** and say so. If long shots keep coming up, check whether the odds were too confident, but let the results stand.
- **A secret's leak risk grows** with the number of people who know it and the time it is held. Roll again when either changes.

## Reporting
- **Order that worked:** outcome first, then events, a table of what each side believes, key rolls with odds, clocks running, rulings to check, and the proposed span of the next turn.
- **State weak spots plainly,** such as sources read only as extracts, notes resting on background knowledge and dated figures.
- **Skip "player X has moved" messages.** Show progress on a checklist instead.
- **Keep the screen quiet.** Edit files with the normal file tools, keep commands to one short line with a neutral description, and do the bookkeeping in one batch at the end of the turn. Moves, and odds before a roll, are still saved at once.

## Keeping state
- **Useful sections in `state.md`:** clock and status, hidden facts, who believes what wrongly, posture by side, tracks, secrets and who knows them, message log, due next.
- **Keep numeric tracks for what drives decisions,** such as stocks, public will and casualties, and show the arithmetic.
- **Snapshot everything,** including the baseline, dice log and turn files, so a branch can start on its own.
- **Branch into a new folder,** such as `game/<scenario>-<branch>/`, copied from the snapshot plus `scenario.md`. That keeps the original run and its dice log intact.
- **Back up the whole live set,** not just the baseline and notes. Keep the backup where player agents won't read it.
