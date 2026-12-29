# Wargame for Codex and Claude Code

Run a turn-based conflict scenario with one agent per side. You approve the players, then say `go` for each turn. The orchestrator researches the baseline, sends separate briefings, logs dice rolls and saves the game after each turn.

Both hosts use the same Python 3 script, rules, templates and game folders. Install from this plugin directory. Start the host in the **parent of `game/`** where you want to play. Keep the plugin folder in place.

## Codex

Run these commands from the plugin directory with the Codex CLI installed.

```sh
codex plugin marketplace add "$PWD"
codex plugin add wargame@wargame-local
codex plugin list --marketplace wargame-local
```

Start a new Codex session. Select Wargame from the skills menu or type `$wargame:wargame` in chat. The skill is explicit-only. To reload local edits, remove and add the plugin again, then open a new session.

Codex needs subagents with independent contexts for play. Approve the proposed roster and use of subagents together. With limited slots, the orchestrator can run players in batches, saving notes between batches. Each side consumes agent usage.

**Codex privacy limit.** The orchestrator starts players without its conversation history and gives each one its own packet: the player role, scenario, public baseline and that side's notes. Players are told not to run commands or open files, and the orchestrator checks each reply for leaks before saving notes. Unless your Codex setup can restrict a subagent's file access, nothing technical stops a player from opening other files. Keep hidden information out of project-wide instructions.

## Claude Code

```sh
claude plugin marketplace add "$PWD"
claude plugin install wargame@wargame-local
```

Start a new session or run `/reload-plugins`. For one session without installation, run `claude --plugin-dir /path/to/wargame-plugin`. If `/wargame` conflicts with another command, use `/wargame:wargame`.

Claude uses the native `wargame:player` agent. With Python 3 and the PreToolUse hook active, a player can read the shared scenario and baseline and read or write its own notes file. The hook takes that file from the player's starting prompt. If it can't read the prompt, the first notes file the player opens becomes its own. Web research can require permission. Neither host can prevent a mistaken briefing from revealing information.

## Play

Type these in chat. Replace the sample scenario, name and turn as needed.

| Codex | Claude Code | Action |
|---|---|---|
| `$wargame:wargame` | `/wargame` | List games |
| `$wargame:wargame "A blockades B in 2028"` | `/wargame "A blockades B in 2028"` | Propose players and wait for approval |
| `go` | `go` | Run one turn and stop |
| `$wargame:wargame resume example` | `/wargame resume example` | Resume without advancing |
| `$wargame:wargame branch example 2` | `/wargame branch example 2` | Create a separate game from snapshot 2 |
| `$wargame:wargame report example` | `/wargame report example` | Write a report |
| `$wargame:wargame interview example red` | `/wargame interview example red` | Ask a side why it did what it did |
| `$wargame:wargame explore example 2 8` | `/wargame explore example 2 8` | Play 8 quick runs from snapshot 2 |

**Switching hosts.** Finish saving in the first host, then resume in the same project directory in the other host. Players restart from their own notes and the shared files. Agent IDs are session-specific. Avoid running two orchestrators on the same game at once.

## Comparing outcomes

One game is one path. Three features help you see past it:

- **Outcome questions.** You approve 3 to 5 at setup, each with fixed answers, such as "Did troops land? yes / no". Every game, branch and quick run answers the same ones. Players never see them.
- **Quick runs.** `explore` plays several short versions from a saved turn and counts the answers. One agent plays every side in a run, so runs are cruder than a game. They show tendencies of the simulation, not the odds of real events.
- **Surprise roll.** Once a turn, dice decide whether something happens that no side ordered. Usually nothing does.

After a game you can also **interview** any side about its decisions. Repeated runs and fixed outcome questions were inspired by [Snow Globe](https://github.com/IQTLabs/snowglobe) from IQT Labs. No code was taken from it.

## Sample game

[`examples/sample-game-history.md`](examples/sample-game-history.md) tells the story of one finished ten-turn game, written like a chapter in a history textbook. It starts from the reported US strike of 28 December 2026. **Everything after that evening is fiction** produced by agents and dice, including the words, decisions and deaths of real people. It is one possible path, not a forecast.

## Checking and repairing a game

Run these from the folder that holds `game/`.

| Command | What it does |
|---|---|
| `game.py validate NAME` | Looks for missing, damaged or out-of-order records. Changes nothing. |
| `game.py rename-player NAME OLD NEW` | Gives an older notes file, such as `Blue_Team.md`, a name both hosts accept. |

- **Snapshots** are refused if the turn isn't marked complete, the previous snapshot is missing or later records are present.
- **Rolls** are identified by turn and question. Asking again returns the logged result. Rewording the question makes a new roll.
- **The ledger** (`fact`, `learn`, `record`, `known`) is a hidden record of which side learned what, when and how. `game.py known NAME SIDE` shows the orchestrator what a side knows, gets wrong and doesn't have, for checking a briefing. It spoils the game if you play without wanting to see hidden facts.
- **Outcomes** (`question`, `answer`, `outcomes`) are counted by `game.py outcomes NAME`. Add more names to compare branches. The question list can't change once anything is answered.
- **Branching** from an old snapshot without `scenario.md` needs `--current-scenario`, because the current file can reveal later rulings.

## Maintenance

- Change the game rules in `skills/wargame/references/` and player behavior in `agents/player.md`. Quick runs use `agents/runner.md`. The host entry points are `skills/wargame/SKILL.md` and `codex-skills/wargame/SKILL.md`.
- Project-specific game rules in `CLAUDE.md` apply to both hosts where compatible. Codex also respects `AGENTS.md`. Keep host-specific tool instructions in the entry points.
- Run offline tests from the plugin folder with `python3 -B -m unittest discover -s tests -v`. They use temporary games. They don't start real agents, so test a change to player handling in each host too.

## Uninstall

Run the pair for the host you want to remove. Saved games stay in the project.

```sh
codex plugin remove wargame@wargame-local
codex plugin marketplace remove wargame-local
```

```sh
claude plugin uninstall wargame@wargame-local
claude plugin marketplace remove wargame-local
```
