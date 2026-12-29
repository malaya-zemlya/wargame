#!/usr/bin/env python3
"""PreToolUse hook: the secrecy lock for wargame player and quick-run agents.

A player may read its game's scenario.md and baseline.md, and read or write one
notes file: the one its starting prompt names. If the prompt can't be read or
doesn't name exactly one, the first it opens becomes its own. Every other file, and every other tool this hook is registered for, is refused.

A quick-run agent may read its batch's brief.md, read and write files in its own
run folder, and use game.py to roll, list the outcome questions and answer them.
It never sees the game's own files, because knowing how the game went would shape
the run. Calls from any other agent are left alone.
"""
import json, os, re, shlex, sys

PLAYER = "wargame:player"
RUNNER = "wargame:runner"


def answer(decision, reason):
    print(json.dumps({"hookSpecificOutput": {
        "hookEventName": "PreToolUse",
        "permissionDecision": decision,
        "permissionDecisionReason": reason}}))
    sys.exit(0)


def deny(reason):
    answer("deny", "Wargame secrecy: " + reason)


def claim(folder, agent, kind, value):
    """Record value for this agent if nothing is recorded yet; return what is recorded."""
    os.makedirs(folder, exist_ok=True)
    path = os.path.join(folder, f"{agent}.{kind}")
    # Write aside and link, so a parallel call never sees a half-written claim.
    temp = f"{path}.{os.getpid()}"
    with open(temp, "w", encoding="utf-8") as f:
        f.write(value)
    try:
        os.link(temp, path)
    except FileExistsError:
        pass
    finally:
        os.unlink(temp)
    with open(path, encoding="utf-8") as f:
        return f.read()


def assigned(call, agent):
    """The (game, notes filename) in the player's starting prompt, or None if that isn't clear."""
    session = os.path.expanduser(call.get("transcript_path") or "")
    if not session.endswith(".jsonl"):
        return None
    try:
        with open(os.path.join(session[:-6], "subagents", f"agent-{agent}.jsonl"), encoding="utf-8") as f:
            for line in f:
                entry = json.loads(line)
                if entry.get("type") == "user":
                    content = json.dumps(entry["message"]["content"], ensure_ascii=False)
                    named = set(re.findall(r"game/([^/\s]+)/notes/([\w.-]+\.md)", content))
                    return named.pop() if len(named) == 1 else None
    except (OSError, ValueError, KeyError, TypeError):
        pass
    return None


def claims(call):
    """The folder and agent name under which this agent's files are recorded."""
    folder = os.path.join(os.environ.get("CLAUDE_PLUGIN_DATA") or
                          os.path.join(os.path.expanduser("~"), ".claude", "wargame-players"), "players")
    return folder, re.sub(r"[^A-Za-z0-9_-]", "_", str(call.get("agent_id") or call.get("session_id") or "unknown"))


def check_command(command, cwd):
    """Return the run folder a quick-run command writes to, or None if it writes nothing."""
    refuse = "a quick run may only use game.py to roll, list questions and answer them, one plain command at a time."
    if re.search(r"[$`\\\n]", command):
        deny(refuse + " Leave out $, backticks, backslashes and line breaks.")
    try:
        lexer = shlex.shlex(command, posix=True, punctuation_chars=True)
        lexer.whitespace_split, lexer.commenters = True, ""
        words = list(lexer)
    except ValueError:
        deny(refuse + " The quotes don't match.")
    script = os.path.join(os.path.dirname(os.path.realpath(__file__)), "game.py")
    if (len(words) < 4 or words[0] != "python3" or os.path.realpath(os.path.join(cwd, words[1])) != script
            or words[2] not in ("roll", "questions", "answer") or any(re.fullmatch(r"[();<>|&]+", w) for w in words)):
        deny(refuse)
    if words[2] == "questions":
        return None
    given = {flag: words[i + 1] for i, flag in enumerate(words[:-1]) if flag in ("--batch", "--run")}
    if len(given) != 2 or words.count("--batch") != 1 or words.count("--run") != 1:
        deny("end the command with --batch and --run, so it goes into your run and not into the game.")
    return os.path.realpath(os.path.join(cwd, "game", words[3], "explore", given["--batch"], "run-" + given["--run"]))


def check_runner(call):
    tool, given = call.get("tool_name", ""), call.get("tool_input") or {}
    cwd = call.get("cwd") or os.getcwd()
    if tool == "Bash":
        run = check_command(given.get("command") or "", cwd)
        if run is None:
            answer("allow", "Wargame: outcome questions.")
    elif tool in ("Read", "Write", "Edit"):
        path = os.path.realpath(os.path.join(cwd, os.path.expanduser(given.get("file_path") or "")))
        parts = path.split(os.sep)
        if tool == "Read" and len(parts) > 5 and parts[-5] == "game" and parts[-3] == "explore" and parts[-1] == "brief.md":
            answer("allow", "Wargame: the brief for this quick run.")
        run = os.path.dirname(path)
        if not (len(parts) > 6 and parts[-6] == "game" and parts[-4] == "explore" and parts[-1] == "run.md"):
            deny("a quick run may open only its batch's brief.md and its own run.md.")
    else:
        deny(f"a quick run can't use {tool}.")
    if claim(*claims(call), "run", run) != run:
        deny("that belongs to another quick run.")
    answer("allow", "Wargame: this quick run's own records.")


def check(call):
    tool = call.get("tool_name", "")
    if tool == "SendMessage":
        deny("players don't use SendMessage. Put your move, and any messages to other players, in your "
             "final reply. It goes to the orchestrator, who delivers the messages.")
    if tool not in ("Read", "Write", "Edit"):
        deny(f"players can't use {tool}. Use Read, Write and Edit on your own notes, and web search.")

    raw = (call.get("tool_input") or {}).get("file_path") or ""
    if not raw:
        deny("no file path was given.")
    path = os.path.realpath(os.path.join(call.get("cwd") or os.getcwd(), os.path.expanduser(raw)))
    parts = path.split(os.sep)

    is_notes = len(parts) > 4 and parts[-4] == "game" and parts[-2] == "notes" and parts[-1].endswith(".md")
    is_shared = len(parts) > 3 and parts[-3] == "game" and parts[-1] in ("scenario.md", "baseline.md")
    if not (is_notes or is_shared):
        deny("you may open only your scenario's scenario.md and baseline.md, and your own notes file.")
    if is_shared and tool != "Read":
        deny("scenario.md and baseline.md are read-only for players. Send corrections to the orchestrator.")

    game = os.path.dirname(os.path.dirname(path)) if is_notes else os.path.dirname(path)
    folder, agent = claims(call)

    if is_notes and not os.path.exists(os.path.join(folder, f"{agent}.notes")):
        own = assigned(call, agent)
        if own and own != (parts[-3], parts[-1]):
            deny(f"that is not your notes file. Yours is game/{own[0]}/notes/{own[1]}.")
        if tool == "Write" and not os.path.exists(path) and not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*\.md", parts[-1]):
            deny("a notes filename uses only lowercase letters, digits and hyphens. Tell the orchestrator.")
    if claim(folder, agent, "game", game) != game:
        deny("that file belongs to another scenario.")
    if is_notes and claim(folder, agent, "notes", path) != path:
        deny("that is another player's notes file.")
    answer("allow", "Wargame: this player's own notes or a shared game file.")


def main():
    call = {}
    try:
        call = json.load(sys.stdin)
        if call.get("agent_type") == RUNNER:
            check_runner(call)
        if call.get("agent_type") != PLAYER:
            sys.exit(0)
        check(call)
    except Exception as e:  # an unexpected fault must not open the files to a player
        if not call or call.get("agent_type") in (PLAYER, RUNNER):
            deny(f"the secrecy check failed ({type(e).__name__}), so the call was refused.")


if __name__ == "__main__":
    main()
