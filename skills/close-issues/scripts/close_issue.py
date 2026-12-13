"""Close a GitHub issue only when nothing open hides under it, and record why.

An issue closes for one of four reasons, each recorded in its body:
completed (the proof a person can check), a duplicate (after the survivor
carries every detail under "(was #N)"), out of date (the evidence that the
code or release it describes moved on), or not planned (the owner's decision,
quoted). Open sub-issues and unticked checklist lines block every close; a
duplicate's unticked lines may close once the survivor carries them. An issue
whose body has a reproduction section closes as completed only after a rerun of
that reproduction is recorded and shows it fixed: passing tests are not a rerun.

    close_issue.py ready --repo OWNER/REPO --issue N
        Lists what stops N closing. Exits 1 while anything does.
    close_issue.py reran --repo OWNER/REPO --issue N --ran TEXT --saw TEXT --result fixed|still-fails
        Writes the rerun of N's reproduction under '## Reproduction rerun'. Refuses
        a rerun that runs none of the reproduction's commands. Exits 1 while the
        reproduction still fails.
    close_issue.py completed --repo OWNER/REPO --issue N --proof TEXT [--proof TEXT ...]
        Writes the proof under '## Proof' and closes N as completed. Also
        records proof on an issue a 'Closes #N' commit already closed.
    close_issue.py duplicate --repo OWNER/REPO --issue N --of M
        Closes N as a duplicate of M once M is open and its body holds "(was #N)"
        and every unticked line of N.
    close_issue.py out-of-date --repo OWNER/REPO --issue N --evidence TEXT
        Writes the evidence under '## Out of date' and closes N as not planned.
    close_issue.py not-planned --repo OWNER/REPO --issue N --owner-said TEXT
        Writes the owner's decision under '## Not planned' and closes N.

Every closing command reads the issue back and exits 1 unless it closed for
the stated reason with its record in the body.

It talks to GitHub through 'gh api' REST calls only, never GraphQL or 'gh issue',
so it also runs in Claude Code on the web, which refuses GraphQL.
"""

import argparse
import json
import os
import re
import subprocess
import sys

EXIT_FINDINGS = 1
EXIT_UNREADABLE = 2

RULE = (
    "An issue closes as completed with proof, as a duplicate once the survivor"
    " holds its details, or as not planned on the owner's word. Nothing closes"
    " while it has open sub-issues or unticked checklist lines: finish them, move"
    " them under an open parent, or close each with its own reason first. An issue"
    " with a reproduction closes as completed only once a recorded rerun of that"
    " reproduction shows it fixed; tests that pass are not that rerun."
)
HEADING = re.compile(r"^#{1,6} ")
FENCE = re.compile(r"^\s*(```|~~~)\s*(?P<lang>\S*)")
UNTICKED = re.compile(r"^\s*[-*+] \[ \] (?P<text>.+)")
DECISION_LABEL = re.compile(r"decision", re.IGNORECASE)
REPRO_HEADING = re.compile(
    r"^#{1,6}\s+(steps to reproduce|how to reproduce|to reproduce|reproduce|reproduction( steps)?"
    r"|repro( steps)?)\s*:?\s*$", re.IGNORECASE)
RERUN_HEADING = "## Reproduction rerun"
RERUN_FIELD = re.compile(r"^\s*[-*+]?\s*(?P<name>Ran|Saw|Result):\s*(?P<value>.*)$")
INLINE_CODE = re.compile(r"`([^`\n]+)`")
SHELL_LANGS = {"sh", "bash", "zsh", "fish", "shell", "console", "shell-session", "powershell", "ps1",
               "pwsh", "cmd", "bat"}
RESULTS = {"fixed": "fixed", "still-fails": "still fails"}
REASONS = {"completed": "COMPLETED", "duplicate": "DUPLICATE", "out-of-date": "NOT_PLANNED",
           "not-planned": "NOT_PLANNED"}
# GitHub's REST API has no field naming the surviving issue; a comment of this form is what marks
# an issue a duplicate of another, so the script writes one and reads it back.
DUPLICATE_COMMENT = re.compile(r"^\s*Duplicate of #(?P<number>\d+)\b", re.IGNORECASE)
PAGE_SIZE = 100


def unticked_lines(body):
    """The text of each '- [ ]' line outside code fences."""
    found, fenced = [], False
    for line in (body or "").splitlines():
        if FENCE.match(line):
            fenced = not fenced
            continue
        match = None if fenced else UNTICKED.match(line)
        if match:
            found.append(match["text"].strip())
    return found


def has_section(body, heading):
    return any(line.strip().lower() == heading.lower() for line in (body or "").splitlines())


def with_section(body, heading, content):
    """The body with the section under heading replaced by content, or appended."""
    lines = (body or "").splitlines()
    for start, line in enumerate(lines):
        if line.strip().lower() == heading.lower():
            end = start + 1
            while end < len(lines) and not HEADING.match(lines[end]):
                end += 1
            tail = lines[end:]
            lines = lines[:start] + [heading, "", *content.splitlines()] + ([""] + tail if tail else [])
            return "\n".join(lines).rstrip("\n") + "\n"
    trimmed = (body or "").rstrip("\n")
    return f"{trimmed}\n\n{heading}\n\n{content}\n".lstrip("\n")


def is_decision(issue):
    return any(DECISION_LABEL.search(label["name"]) for label in issue["labels"]["nodes"])


def open_pieces(issue):
    """What open work sits under the issue: (kind, message) pairs."""
    me = f"#{issue['number']}"
    found = []
    for child in issue["subIssues"]["nodes"]:
        if child["state"] == "OPEN":
            found.append(("open-sub-issue", f"{me} has open sub-issue #{child['number']} {child['title']}"))
    for text in unticked_lines(issue["body"]):
        found.append(("unticked", f"{me} has an unticked line: {text}"))
    return found


def uncarried_pieces(issue, survivor):
    """Open pieces of a duplicate that its survivor does not carry: an unticked line
    the survivor's body repeats travels with it; an open sub-issue never does."""
    carried = survivor["body"] or ""
    me = f"#{issue['number']}"
    found = [("open-sub-issue", f"{me} has open sub-issue #{child['number']} {child['title']}")
             for child in issue["subIssues"]["nodes"] if child["state"] == "OPEN"]
    found += [("unticked", f"{me} has an unticked line #{survivor['number']} does not carry: {text}")
              for text in unticked_lines(issue["body"]) if text not in carried]
    return found


def section(body, matches):
    """The heading and lines of the first section whose heading matches, ignoring
    heading-like lines inside code fences; (None, []) when there is none."""
    heading, lines, fenced = None, [], False
    for line in (body or "").splitlines():
        if FENCE.match(line):
            fenced = not fenced
        elif not fenced and HEADING.match(line):
            if heading:
                break
            if matches(line.strip()):
                heading = line.strip()
                continue
        if heading:
            lines.append(line)
    return heading, lines


def reproduction(body):
    return section(body, lambda line: bool(REPRO_HEADING.match(line)))


def reproduction_commands(lines):
    """What the reproduction runs: its inline code, the lines of its shell blocks,
    and any '$ ' line in its other blocks."""
    found, fence_lang = [], None
    for line in lines:
        fence = FENCE.match(line)
        if fence:
            fence_lang = None if fence_lang is not None else fence["lang"].lower()
            continue
        text = line.strip()
        if fence_lang is None:
            found += [code.strip() for code in INLINE_CODE.findall(line) if code.strip()]
        elif text.startswith("$ "):
            found.append(text[2:].strip())
        elif fence_lang in SHELL_LANGS and text and not text.startswith("#"):
            found.append(text)
    return list(dict.fromkeys(" ".join(c.split()) for c in found if c.strip()))


def runs_reproduction(ran, commands):
    """Whether the rerun names one of the reproduction's commands; a reproduction
    written only in prose has none to name, so any rerun of it counts."""
    ran = " ".join(ran.split())
    return not commands or any(command in ran for command in commands)


def recorded_rerun(body):
    """The Ran, Saw and Result fields under '## Reproduction rerun', or None."""
    heading, lines = section(body, lambda line: line.lower() == RERUN_HEADING.lower())
    if not heading:
        return None
    fields = {}
    for line in lines:
        match = RERUN_FIELD.match(line)
        if match:
            fields[match["name"].lower()] = match["value"].strip()
    return fields


def rerun_findings(issue):
    me = f"#{issue['number']}"
    heading, lines = reproduction(issue["body"])
    if not heading:
        return []
    rerun = recorded_rerun(issue["body"])
    if rerun is None:
        return [("no-rerun", f"{me} has a reproduction under '{heading}' and no recorded rerun of it."
                 " Rerun that reproduction on the fixed code and record it with 'close_issue.py reran';"
                 " tests that pass are not a rerun")]
    commands = reproduction_commands(lines)
    if not runs_reproduction(rerun.get("ran", ""), commands):
        return [("rerun-unrelated", f"{me}'s recorded rerun ran '{rerun.get('ran', '')}', which is none of"
                 f" its reproduction's commands: {', '.join(commands)}")]
    if rerun.get("result", "").lower() != RESULTS["fixed"]:
        return [("repro-still-fails", f"{me}'s reproduction still fails on its last rerun"
                 f" ({rerun.get('saw', '')}); the bug is not fixed, whatever the tests say")]
    return []


def ready_findings(issue):
    found = open_pieces(issue)
    if is_decision(issue) and not has_section(issue["body"], "## Decision"):
        found.append(("no-decision", f"#{issue['number']} is a decision issue with no '## Decision' section"))
    return found + rerun_findings(issue)


# Plain gh ignores this; a gh wrapper that refuses hand-typed closes reads it to let this script's closes through.
CLOSE_PASS = {"CLOSE_ISSUES_SCRIPT": "close_issue.py"}


def gh(*args, stdin=None):
    result = subprocess.run(["gh", *args], input=stdin, capture_output=True, text=True,
                            env={**os.environ, **CLOSE_PASS}, check=False)
    if result.returncode != 0:
        raise RuntimeError(f"gh {' '.join(args[:3])}: {result.stderr.strip()}")
    return result.stdout


def rest(path, method="GET", payload=None):
    """One call to GitHub's REST API. Only REST: Claude Code on the web refuses GraphQL,
    and 'gh issue' runs on GraphQL."""
    args = ["api", "-X", method, path]
    if payload is not None:
        args += ["--input", "-"]
    out = gh(*args, stdin=None if payload is None else json.dumps(payload))
    return json.loads(out) if out.strip() else None


def rest_list(path):
    """Every item of a REST list, page by page ('gh api --paginate' can stop after one page)."""
    items, page = [], 1
    sep = "&" if "?" in path else "?"
    while True:
        batch = rest(f"{path}{sep}per_page={PAGE_SIZE}&page={page}") or []
        items += batch
        if len(batch) < PAGE_SIZE:
            return items
        page += 1


def upper(value):
    return value.upper() if value else value


def duplicate_of(comments):
    """The issue the latest 'Duplicate of #M' comment names, or None."""
    found = None
    for comment in comments:
        match = DUPLICATE_COMMENT.match(comment.get("body") or "")
        if match:
            found = {"number": int(match["number"])}
    return found


def from_rest(raw, sub_issues, comments):
    """The REST issue, its sub-issues and comments in the shape the checks read."""
    milestone = raw.get("milestone")
    return {
        "number": raw["number"], "title": raw["title"], "url": raw.get("html_url", ""),
        "state": upper(raw["state"]), "stateReason": upper(raw.get("state_reason")),
        "body": raw.get("body") or "",
        "labels": {"nodes": [{"name": label if isinstance(label, str) else label["name"]}
                             for label in raw.get("labels") or []]},
        "subIssues": {"nodes": [{"number": c["number"], "title": c["title"], "url": c.get("html_url", ""),
                                 "state": upper(c["state"])} for c in sub_issues]},
        "duplicateOf": duplicate_of(comments),
        "milestone": milestone and {
            "number": milestone["number"], "title": milestone["title"], "state": upper(milestone["state"]),
            "issues": {"totalCount": milestone["open_issues"]}},
    }


def read_issue(repo, number):
    base = f"repos/{repo}/issues/{number}"
    raw = rest(base)
    if raw is None or "pull_request" in raw:
        raise RuntimeError(f"{repo}#{number} is not an issue")
    return from_rest(raw, rest_list(f"{base}/sub_issues"), rest_list(f"{base}/comments"))


def close(args, issue, reason):
    """Close the issue with a REST state_reason: completed, not_planned or duplicate. A REST
    PATCH re-closes a closed issue under the new reason, where 'gh issue close' left it alone,
    so an issue already closed is never patched again."""
    if issue["state"] == "OPEN":
        rest(f"repos/{args.repo}/issues/{args.issue}", "PATCH", {"state": "closed", "state_reason": reason})


def refuse_closed_otherwise(args, issue, reason):
    """True, after saying why, when the issue is already closed for another reason."""
    if issue["state"] == "CLOSED" and issue["stateReason"] != REASONS[reason]:
        print(f"#{args.issue} is already closed as {issue['stateReason']}; reopen it first", file=sys.stderr)
        return True
    return False


def print_findings(found):
    for kind, message in found:
        print(f"  - {message}")


def ready(args):
    issue = read_issue(args.repo, args.issue)
    found = ready_findings(issue)
    print(RULE)
    if not found:
        print(f"\n#{args.issue} has nothing open under it and can close.")
        return 0
    print(f"\n#{args.issue} cannot close yet:")
    print_findings(found)
    return EXIT_FINDINGS


def write_body(args, issue, heading, content):
    updated = with_section(issue["body"], heading, content)
    if updated != (issue["body"] or ""):
        rest(f"repos/{args.repo}/issues/{args.issue}", "PATCH", {"body": updated})


def read_back(args, reason, heading, accept=None, shown=None):
    issue = read_issue(args.repo, args.issue)
    problems = []
    if issue["state"] != "CLOSED" or issue["stateReason"] != (accept or REASONS[reason]):
        problems.append(f"it is {issue['state'].lower()} ({issue['stateReason']}), not closed as {reason}")
    if heading and not has_section(issue["body"], heading):
        problems.append(f"its body has no '{heading}' section")
    if reason == "duplicate" and not (issue["duplicateOf"] and issue["duplicateOf"]["number"] == args.of):
        problems.append(f"it is not marked a duplicate of #{args.of}")
    if problems:
        print(f"read back #{args.issue}: " + "; ".join(problems), file=sys.stderr)
        return EXIT_FINDINGS
    print(f"#{args.issue} closed as {shown or reason}.")
    close_finished_milestone(args, issue)
    return 0


def finished_milestone(issue):
    """The number of the issue's milestone when it is still open with no open issue left."""
    milestone = issue.get("milestone")
    if milestone and milestone["state"] == "OPEN" and milestone["issues"]["totalCount"] == 0:
        return milestone["number"]
    return None


def open_milestone_issues(repo, number):
    """Open issues in the milestone, counted from the list: REST's open_issues also counts
    pull requests and can lag the close that was just made."""
    return sum(1 for item in rest_list(f"repos/{repo}/issues?milestone={number}&state=open")
               if "pull_request" not in item)


def close_finished_milestone(args, issue):
    """GitHub never closes a milestone itself, so the close that finishes one closes it."""
    milestone = issue.get("milestone")
    if milestone and milestone["state"] == "OPEN":
        count = open_milestone_issues(args.repo, milestone["number"])
        issue = {**issue, "milestone": {**milestone, "issues": {"totalCount": count}}}
    number = finished_milestone(issue)
    if number is not None:
        gh("api", "-X", "PATCH", f"repos/{args.repo}/milestones/{number}", "-f", "state=closed")
        print(f"Milestone '{issue['milestone']['title']}' has no open issue left; closed it.")


def refuse_open_pieces(issue):
    found = open_pieces(issue)
    if found:
        print(RULE, file=sys.stderr)
        for _, message in found:
            print(f"  - {message}", file=sys.stderr)
    return bool(found)


def completed(args):
    issue = read_issue(args.repo, args.issue)
    proof = [" ".join(p.split()) for p in args.proof if p.strip()]
    if not proof:
        print("completed needs proof a person can check: a commit, a test run, a walk through the product",
              file=sys.stderr)
        return EXIT_FINDINGS
    found = ready_findings(issue)
    if found:
        print(RULE, file=sys.stderr)
        for _, message in found:
            print(f"  - {message}", file=sys.stderr)
        return EXIT_FINDINGS
    if refuse_closed_otherwise(args, issue, "completed"):
        return EXIT_FINDINGS
    write_body(args, issue, "## Proof", "\n".join(f"- {p}" for p in proof))
    close(args, issue, "completed")
    return read_back(args, "completed", "## Proof")


def reran(args):
    issue = read_issue(args.repo, args.issue)
    ran, saw = " ".join(args.ran.split()), " ".join(args.saw.split())
    heading, lines = reproduction(issue["body"])
    if not heading:
        print(f"#{args.issue} has no reproduction section; record its proof with 'completed --proof'",
              file=sys.stderr)
        return EXIT_FINDINGS
    if not ran or not saw:
        print("a rerun records what you ran and what you saw it do", file=sys.stderr)
        return EXIT_FINDINGS
    commands = reproduction_commands(lines)
    if not runs_reproduction(ran, commands):
        print(f"'{ran}' is not #{args.issue}'s reproduction. Rerun what '{heading}' runs, one of:"
              f" {', '.join(commands)}. A test that passes elsewhere does not show this bug is gone.",
              file=sys.stderr)
        return EXIT_FINDINGS
    write_body(args, issue, RERUN_HEADING,
               f"- Ran: {ran}\n- Saw: {saw}\n- Result: {RESULTS[args.result]}")
    if recorded_rerun(read_issue(args.repo, args.issue)["body"]) is None:
        print(f"read back #{args.issue}: its body has no '{RERUN_HEADING}' section", file=sys.stderr)
        return EXIT_FINDINGS
    if args.result != "fixed":
        print(f"Recorded on #{args.issue}: its reproduction still fails. It stays open until a rerun shows it"
              " fixed, even with every test passing.")
        return EXIT_FINDINGS
    print(f"Recorded on #{args.issue}: its reproduction no longer fails.")
    return 0


def duplicate(args):
    issue = read_issue(args.repo, args.issue)
    survivor = read_issue(args.repo, args.of)
    found = uncarried_pieces(issue, survivor)
    if found:
        print(RULE, file=sys.stderr)
        for _, message in found:
            print(f"  - {message}", file=sys.stderr)
        return EXIT_FINDINGS
    if survivor["state"] != "OPEN":
        print(f"#{args.of} is closed; a duplicate points at the open issue that carries the work",
              file=sys.stderr)
        return EXIT_FINDINGS
    if f"(was #{args.issue})" not in (survivor["body"] or ""):
        print(f"#{args.of} does not carry #{args.issue}'s details yet. Copy every detail #{args.of}"
              f" lacks into its body, word for word, under a line ending '(was #{args.issue})',"
              " then run this again.", file=sys.stderr)
        return EXIT_FINDINGS
    if refuse_closed_otherwise(args, issue, "duplicate"):
        return EXIT_FINDINGS
    reason = "DUPLICATE"
    try:
        close(args, issue, "duplicate")
    except RuntimeError as error:
        if "(HTTP 422)" not in str(error):
            raise
        # A GitHub without the 'duplicate' state reason refuses it; the comment still marks the duplicate.
        print(f"GitHub refused state_reason 'duplicate' ({error}); closing as not planned instead.",
              file=sys.stderr)
        close(args, issue, "not_planned")
        reason = "NOT_PLANNED"
    if not (issue["duplicateOf"] and issue["duplicateOf"]["number"] == args.of):
        rest(f"repos/{args.repo}/issues/{args.issue}/comments", "POST", {"body": f"Duplicate of #{args.of}"})
    shown = "duplicate" if reason == "DUPLICATE" else "not planned, marked a duplicate by comment"
    return read_back(args, "duplicate", None, accept=reason, shown=shown)


def out_of_date(args):
    issue = read_issue(args.repo, args.issue)
    evidence = " ".join(args.evidence.split())
    if not evidence:
        print("out of date needs the evidence: the commit, release or code that moved on", file=sys.stderr)
        return EXIT_FINDINGS
    if refuse_open_pieces(issue) or refuse_closed_otherwise(args, issue, "out-of-date"):
        return EXIT_FINDINGS
    write_body(args, issue, "## Out of date", evidence)
    close(args, issue, "not_planned")
    return read_back(args, "out-of-date", "## Out of date")


def not_planned(args):
    issue = read_issue(args.repo, args.issue)
    said = " ".join(args.owner_said.split())
    if not said:
        print("not planned is the owner's decision: quote what they said", file=sys.stderr)
        return EXIT_FINDINGS
    if refuse_open_pieces(issue) or refuse_closed_otherwise(args, issue, "not-planned"):
        return EXIT_FINDINGS
    write_body(args, issue, "## Not planned", f"The owner decided: {said}")
    close(args, issue, "not_planned")
    return read_back(args, "not-planned", "## Not planned")


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    commands = parser.add_subparsers(dest="command", required=True)
    parsers = {name: commands.add_parser(name)
               for name in ("ready", "reran", "completed", "duplicate", "out-of-date", "not-planned")}
    for sub in parsers.values():
        sub.add_argument("--repo", required=True)
        sub.add_argument("--issue", type=int, required=True)
    parsers["reran"].add_argument("--ran", required=True)
    parsers["reran"].add_argument("--saw", required=True)
    parsers["reran"].add_argument("--result", choices=sorted(RESULTS), required=True)
    parsers["completed"].add_argument("--proof", action="append", required=True)
    parsers["duplicate"].add_argument("--of", type=int, required=True)
    parsers["out-of-date"].add_argument("--evidence", required=True)
    parsers["not-planned"].add_argument("--owner-said", required=True)
    args = parser.parse_args()
    handlers = {"ready": ready, "reran": reran, "completed": completed, "duplicate": duplicate,
                "out-of-date": out_of_date, "not-planned": not_planned}
    try:
        return handlers[args.command](args)
    except RuntimeError as error:
        print(error, file=sys.stderr)
        return EXIT_UNREADABLE


if __name__ == "__main__":
    sys.exit(main())
