# Wargame

A plugin for **Claude Code** and **Codex** that runs turn-based conflict scenarios, with one AI agent playing each side. This repo also holds a complete ten-turn sample game.

> **The sample game is a work of generative fiction.** It starts from the reported US strike on Havana of 28 December 2026. Everything after that evening was made up by AI agents and dice, including the words, decisions and deaths attributed to real people. It is not news, not a forecast, and not a statement by or about the real views of anyone named.

## How it works
- **You set the scenario** and approve the players. Then you say `go` for each turn.
- **Each side is a separate agent.** It gets only what its side would plausibly know, and it decides as the real leadership might, with its own interests and blind spots.
- **An orchestrator** holds the hidden truth, delivers messages between the sides and plays everything else.
- **Dice settle what is uncertain.** The odds and reasons are written down before each roll.
- **Every turn is saved,** so you can go back and branch from an earlier point.

The aim is to explore how a conflict could unfold and which decisions matter most. One game is one possible path.

## Install
You need Python 3. For Claude Code:

```sh
git clone https://github.com/malaya-zemlya/wargame.git
cd wargame/wargame-plugin
claude plugin marketplace add "$PWD"
claude plugin install wargame@wargame-local
```

Start a new session in the folder where you want to keep your games, then type:

```
/wargame "Oceania blockades Eastasia in 2028"
```

The [plugin README](wargame-plugin/README.md) covers Codex, all commands and the limits on secrecy between players.

## The sample game (generative fiction)
Seven sides: the United States, the US Congress, Cuba's leadership, Cuba's military, Russia, Mexico and China.

| Read | For |
|---|---|
| [The story](wargame-plugin/examples/sample-game-history.md) | A short account, written like a history textbook |
| [Final report](game/cuba-strike/report.md) | Timeline, turning points and weak spots |
| [Turn files](game/cuba-strike/turns/) | Every briefing, move, roll and result |
| [Dice log](game/cuba-strike/rolls.csv) | Each roll with its odds |

## What's here
| Path | Contents |
|---|---|
| `wargame-plugin/` | The plugin |
| `game/cuba-strike/` | The full record of the sample game |
| `CLAUDE.md` | The rules in full, for running games in this folder |
| `tools/roll.py` | Dice for games run without the plugin |
