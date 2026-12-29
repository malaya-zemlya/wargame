# Quick runs

A full game is one path. Quick runs play several short versions from one saved turn, to show which outcomes keep coming up and what changes them. One agent plays each run and decides for every side, so a run is much cheaper and cruder than a game.

## Before you start
1. **Settle the request.** You need the game, the turn to start from and the number of runs. Suggest the turn before the biggest turning point, and 8 runs. Say that each run is a separate agent and uses about as much as one player's turn or two. If the user already gave a number, that is the approval. Otherwise wait for it.
2. **Check the outcome questions** with `game.py questions SCENARIO`. If the game has none, propose 3 to 5 as `setup.md` says, and wait for the user's OK.
3. **If the game isn't over,** tell the user that the results may spoil it. Never use them to set odds, brief a player or choose a result in the main game.

## Set up the batch
1. Run `game.py explore SCENARIO TURN BATCH RUNS`. Name the batch after its assumption, such as `base` or `ceasefire-holds`.
2. **Write its `brief.md` from `snapshots/turn-<n>/` only.** You may know how the game went on. Nothing decided, rolled or learned after that turn may enter the brief, and neither may hints about what to expect. Take each leader's profile and triggers from that side's own notes in the snapshot. About 1,500 to 2,500 words.
3. **To test a "what if",** make a second batch. Copy the first brief and change one thing. Don't write in the brief that it is a comparison, or what you expect it to show. Say in your report exactly what differed.
4. Read the brief once more for later knowledge and for leaning towards one ending.

## Run and compare
1. Start one agent per run, using the procedure for quick runs in the invoking SKILL.md. Give each only its game, batch, run number and the three paths. Never tell one run about another, about the main game's ending or about the outcome questions.
2. When all are done, check each `run.md`: odds written before rolls, no use of what a side couldn't know, and answers that match the story. Read the rolls in its `rolls.csv`.
3. **Count every run that finished, including odd ones.** Leave one out only for a broken rule, never for its result, and tell the user which and why. To leave one out, rename its folder to `void-run-<n>`. Replace a failed run only if it stopped before finishing.
4. Run `game.py outcomes SCENARIO`. Add other games or branches to compare them.
5. Save `explore/<batch>/summary.md` and report briefly:
   - the table of answers, with counts first and percentages second
   - where the full game sits: common, uncommon or never seen in the runs
   - the two or three decisions or rolls that split the runs
   - what changed between batches, if there was more than one, and whether the ranges overlap. If they do, say that the difference could be chance.
   - limits: how many runs, one mind playing every side, and odds that come from the same model each time

**Don't call the results probabilities of real events.** Eight runs that agree can share one bias.
