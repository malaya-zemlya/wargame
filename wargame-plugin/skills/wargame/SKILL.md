---
name: wargame
description: Set up, run, resume, branch or explore a turn-based wargame of a conflict scenario, with one persistent agent per side and logged dice.
argument-hint: '"scenario" | resume [name] | branch <name> <turn> | report <name> | interview <name> <side> | explore <name> <turn> <runs>'
disable-model-invocation: true
allowed-tools: Bash(python3 "${CLAUDE_PLUGIN_ROOT}/scripts/game.py" *)
---

# Wargame

The user typed: $ARGUMENTS

## Paths
- Rules: `${CLAUDE_PLUGIN_ROOT}/skills/wargame/references/rules.md`
- Setup steps: `${CLAUDE_PLUGIN_ROOT}/skills/wargame/references/setup.md`
- Turn, resume, branch and report steps: `${CLAUDE_PLUGIN_ROOT}/skills/wargame/references/play.md`
- Quick-run steps: `${CLAUDE_PLUGIN_ROOT}/skills/wargame/references/quick-runs.md`
- Reliable sources, most official first: `${CLAUDE_PLUGIN_ROOT}/skills/wargame/references/sources.md`
- Turn file template: `${CLAUDE_PLUGIN_ROOT}/templates/turn.md`
- Game script, called `game.py` in those files. Run it from the folder that holds `game/`, written exactly like this:
  `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/game.py" list`
- This session's ID: `${CLAUDE_SESSION_ID}`

Games live in `game/<scenario name>/` under the current folder. If the folder has a CLAUDE.md with its own wargame rules, the user's rules there win where they differ from the plugin's. Use `game.py` for dice and snapshots unless those rules name another dice script for that game.

## Players in Claude Code
- Start one Agent per side in a single message with `subagent_type` `wargame:player` and a description such as "Player: Japan". Give it the full paths of its scenario folder and its own notes file. **Name no other notes file in that prompt:** the plugin's hook reads it to learn which file is the player's, and limits the player to that file and the shared ones.
- If that type isn't available, stop and tell the user the plugin didn't load properly. Another agent type would run without the secrecy lock.
- Use SendMessage with the saved agent ID for every follow-up. If necessary, load SendMessage with ToolSearch. Only reuse agents from this Claude session and this game. Restart missing agents as `wargame:player`.
- Players run in the background. End your turn if you are only waiting and carry on when they finish.

## Quick runs in Claude Code
- Start one Agent per run with `subagent_type` `wargame:runner`, all in a single message. Give each the full paths of `brief.md`, its own `run.md` and `game.py`, plus its game, batch and run number.
- The plugin's hook limits a runner to its brief, its own `run.md` and three `game.py` commands. If that type isn't available, stop and tell the user, as for players.
- A runner is finished after one reply. Don't reuse it for another run.

Read `${CLAUDE_PLUGIN_ROOT}/skills/wargame/references/start.md` and follow it.
