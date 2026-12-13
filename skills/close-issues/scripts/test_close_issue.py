"""Tests of close_issue.py's reading of issue bodies and GitHub issue state.

Run with: python3 -m unittest test_close_issue (or python3 -m pytest)
"""

import argparse
import contextlib
import io
import json
import unittest
from unittest import mock

import close_issue
from close_issue import (
    finished_milestone,
    from_rest,
    open_pieces,
    ready_findings,
    reproduction,
    reproduction_commands,
    uncarried_pieces,
    unticked_lines,
    with_section,
)


def issue(number=7, state="OPEN", reason=None, body="", labels=(), parent=None,
          children=(), duplicate_of=None):
    return {
        "number": number, "title": f"Issue {number}", "url": "", "state": state,
        "stateReason": reason, "body": body,
        "labels": {"nodes": [{"name": name} for name in labels]},
        "parent": parent,
        "subIssues": {"nodes": [
            {"number": n, "title": f"Child {n}", "url": "", "state": s} for n, s in children]},
        "duplicateOf": duplicate_of,
    }


def kinds(found):
    return [kind for kind, _ in found]


class Body(unittest.TestCase):
    def test_unticked_lines_skip_ticked_lines_and_code_fences(self):
        body = "- [x] done\n- [ ] write the test\n```\n- [ ] example in a fence\n```\n* [ ] ship it\n"
        self.assertEqual(unticked_lines(body), ["write the test", "ship it"])

    def test_with_section_replaces_only_its_own_section(self):
        body = "## Outcome\n\nA\n\n## Proof\n\n- old\n\n## Evidence\n\nE\n"
        self.assertEqual(
            with_section(body, "## Proof", "- new"),
            "## Outcome\n\nA\n\n## Proof\n\n- new\n\n## Evidence\n\nE\n")

    def test_with_section_appends_when_missing(self):
        self.assertEqual(with_section("## Outcome\n\nA\n", "## Proof", "- c1"),
                         "## Outcome\n\nA\n\n## Proof\n\n- c1\n")


class Ready(unittest.TestCase):
    def test_open_sub_issue_and_unticked_line_block_closing(self):
        found = open_pieces(issue(body="- [ ] migrate", children=[(8, "OPEN"), (9, "CLOSED")]))
        self.assertEqual(kinds(found), ["open-sub-issue", "unticked"])
        self.assertIn("#8", found[0][1])

    def test_decision_without_its_answer_cannot_close(self):
        self.assertEqual(kinds(ready_findings(issue(labels=["needs-decision"]))), ["no-decision"])
        self.assertEqual(ready_findings(issue(labels=["needs-decision"], body="## Decision\n\nYes.")), [])


REPRO = ("## Steps to reproduce\n\n```sh\n# start from a clean checkout\n"
         "example-app import fixtures/empty.csv\n```\n\nIt crashes with KeyError.\n\n## Done when\n\n- [x] it imports\n")


def rerun(ran, result, saw="it printed 0 rows imported"):
    return f"\n## Reproduction rerun\n\n- Ran: {ran}\n- Saw: {saw}\n- Result: {result}\n"


class Reproduction(unittest.TestCase):
    def test_commands_come_from_shell_blocks_inline_code_and_dollar_lines(self):
        body = ("### Steps to reproduce\n\n1. Run `example-app sync`\n```\n$ example-app import a.csv\n"
                "Traceback (most recent call last):\n```\n```bash\n# a comment\nexample-app export\n```\n")
        self.assertEqual(reproduction_commands(reproduction(body)[1]),
                         ["example-app sync", "example-app import a.csv", "example-app export"])

    def test_a_heading_inside_a_fence_does_not_end_the_reproduction(self):
        heading, lines = reproduction(REPRO)
        self.assertEqual(heading, "## Steps to reproduce")
        self.assertIn("It crashes with KeyError.", lines)

    def test_passing_tests_without_a_rerun_cannot_close(self):
        body = REPRO + "\n## Proof\n\n- pytest: 212 passed\n"
        self.assertEqual(kinds(ready_findings(issue(body=body))), ["no-rerun"])

    def test_a_rerun_that_still_fails_blocks_even_with_green_tests(self):
        body = REPRO + "\n## Proof\n\n- pytest: 212 passed\n" + rerun(
            "example-app import fixtures/empty.csv", "still fails", saw="KeyError: 'id'")
        found = ready_findings(issue(body=body))
        self.assertEqual(kinds(found), ["repro-still-fails"])
        self.assertIn("KeyError: 'id'", found[0][1])

    def test_an_unrelated_green_test_is_not_a_rerun(self):
        body = REPRO + rerun("pytest tests/test_export.py", "fixed", saw="4 passed")
        self.assertEqual(kinds(ready_findings(issue(body=body))), ["rerun-unrelated"])

    def test_a_fixed_rerun_of_the_reproduction_lets_it_close(self):
        body = REPRO + rerun("`example-app import fixtures/empty.csv` on 3f2a1c9", "fixed")
        self.assertEqual(ready_findings(issue(body=body)), [])

    def test_a_prose_reproduction_takes_any_recorded_rerun(self):
        body = "## Reproduction\n\nOpen settings, then press Save twice.\n"
        self.assertEqual(kinds(ready_findings(issue(body=body))), ["no-rerun"])
        self.assertEqual(ready_findings(issue(body=body + rerun("pressed Save twice", "fixed"))), [])

    def test_an_issue_without_a_reproduction_needs_no_rerun(self):
        self.assertEqual(ready_findings(issue(body="## Outcome\n\nFaster import.\n")), [])


class Duplicate(unittest.TestCase):
    def test_unticked_lines_the_survivor_carries_do_not_block(self):
        survivor = issue(number=3, body="## Done when\n\n- [ ] migrate the table (was #7)\n")
        self.assertEqual(uncarried_pieces(issue(body="- [ ] migrate the table"), survivor), [])

    def test_lines_and_sub_issues_the_survivor_lacks_still_block(self):
        found = uncarried_pieces(issue(body="- [ ] migrate the table", children=[(8, "OPEN")]),
                                 issue(number=3, body="(was #7)"))
        self.assertEqual(kinds(found), ["open-sub-issue", "unticked"])



def milestoned(state="OPEN", open_issues=0):
    return {**issue(state="CLOSED", reason="COMPLETED"),
            "milestone": {"number": 2, "title": "Builds overflow", "state": state,
                          "issues": {"totalCount": open_issues}}}


class Milestone(unittest.TestCase):
    def test_closing_the_last_open_issue_finishes_its_milestone(self):
        self.assertEqual(finished_milestone(milestoned()), 2)

    def test_a_milestone_with_open_issues_stays_open(self):
        self.assertIsNone(finished_milestone(milestoned(open_issues=1)))

    def test_a_closed_milestone_or_no_milestone_needs_nothing(self):
        self.assertIsNone(finished_milestone(milestoned(state="CLOSED")))
        self.assertIsNone(finished_milestone({**issue(), "milestone": None}))


def rest_issue(number=7, state="open", reason=None, body="", labels=(), milestone=None, pr=False):
    raw = {"number": number, "title": f"Issue {number}", "html_url": f"https://github.com/o/r/issues/{number}",
           "state": state, "state_reason": reason, "body": body,
           "labels": [{"name": name} for name in labels], "milestone": milestone}
    if pr:
        raw["pull_request"] = {"url": ""}
    return raw


class FakeGitHub:
    """Answers the REST calls close_issue.py makes, keeps the issues it changes, and fails
    the test on GraphQL or 'gh issue', which Claude Code on the web refuses."""

    def __init__(self, issues, sub_issues=None, comments=None, refuse_duplicate=False, open_prs=()):
        self.open_prs = [{"number": 900, "pull_request": {}}] * len(open_prs) if open_prs else []
        self.issues = {raw["number"]: raw for raw in issues}
        self.sub_issues = sub_issues or {}
        self.comments = comments or {}
        self.refuse_duplicate = refuse_duplicate
        self.writes = []

    def __call__(self, *args, stdin=None):
        assert args[0] == "api" and "graphql" not in args, f"not a REST call: gh {' '.join(args)}"
        method, path = args[2], args[3]
        assert (stdin is not None) == ("--input" in args), "a JSON body goes on stdin with --input -"
        payload = json.loads(stdin) if stdin else None
        route, _, query = path.partition("?")
        if route == "repos/o/r/issues" and method == "GET":
            open_in = [raw for raw in self.issues.values()
                       if raw["state"] == "open" and raw.get("milestone") and f"milestone={raw['milestone']['number']}" in query]
            return json.dumps(open_in + self.open_prs if "page=1" in query else [])
        parts = route.split("/")
        number = int(parts[4])
        if method == "GET":
            if len(parts) == 5:
                if number not in self.issues:
                    raise RuntimeError("gh api -X GET: Not Found (HTTP 404)")
                return json.dumps(self.issues[number])
            listed = {"sub_issues": self.sub_issues, "comments": self.comments}[parts[5]].get(number, [])
            page = int(dict(kv.split("=") for kv in query.split("&"))["page"])
            return json.dumps(listed[(page - 1) * close_issue.PAGE_SIZE:page * close_issue.PAGE_SIZE])
        self.writes.append((method, route, payload))
        if method == "PATCH" and route.startswith("repos/o/r/milestones/"):
            return "{}"
        if method == "PATCH":
            if payload.get("state_reason") == "duplicate" and self.refuse_duplicate:
                raise RuntimeError("gh api -X PATCH: Validation Failed (HTTP 422)")
            raw = self.issues[number]
            if "body" in payload:
                raw["body"] = payload["body"]
            if payload.get("state") == "closed":
                raw["state"], raw["state_reason"] = "closed", payload["state_reason"]
            return json.dumps(raw)
        if method == "POST" and parts[5] == "comments":
            self.comments.setdefault(number, []).append({"body": payload["body"]})
            return json.dumps({"body": payload["body"]})
        raise AssertionError(f"unexpected call: gh {' '.join(args)}")


def run(fake, handler, **fields):
    args = argparse.Namespace(repo="o/r", **fields)
    out, err = io.StringIO(), io.StringIO()
    with mock.patch.object(close_issue, "gh", fake), contextlib.redirect_stdout(out), \
            contextlib.redirect_stderr(err):
        code = handler(args)
    return code, out.getvalue(), err.getvalue()


class ReadOverRest(unittest.TestCase):
    def test_rest_issue_reads_in_the_shape_the_checks_use(self):
        raw = rest_issue(state="closed", reason="not_planned", labels=["decision"],
                         milestone={"number": 2, "title": "M", "state": "open", "open_issues": 0})
        issue = from_rest(raw, [{"number": 8, "title": "Child", "html_url": "", "state": "open"}],
                          [{"body": "thanks"}, {"body": "Duplicate of #3"}])
        self.assertEqual((issue["state"], issue["stateReason"]), ("CLOSED", "NOT_PLANNED"))
        self.assertEqual(issue["subIssues"]["nodes"][0]["state"], "OPEN")
        self.assertEqual(issue["duplicateOf"], {"number": 3})
        self.assertEqual(finished_milestone(issue), 2)
        self.assertEqual(kinds(ready_findings({**issue, "body": "- [ ] x"})),
                         ["open-sub-issue", "unticked", "no-decision"])

    def test_sub_issues_are_read_past_the_first_page(self):
        children = [{"number": n, "title": "c", "html_url": "", "state": "closed"} for n in range(150)]
        children.append({"number": 999, "title": "last", "html_url": "", "state": "open"})
        fake = FakeGitHub([rest_issue()], sub_issues={7: children})
        with mock.patch.object(close_issue, "gh", fake):
            issue = close_issue.read_issue("o/r", 7)
        self.assertEqual(len(issue["subIssues"]["nodes"]), 151)
        self.assertIn("#999", open_pieces(issue)[0][1])

    def test_a_pull_request_is_not_an_issue(self):
        with mock.patch.object(close_issue, "gh", FakeGitHub([rest_issue(pr=True)])):
            with self.assertRaisesRegex(RuntimeError, "is not an issue"):
                close_issue.read_issue("o/r", 7)


class CloseOverRest(unittest.TestCase):
    def test_completed_writes_proof_and_closes_with_state_reason_completed(self):
        # open_issues stays stale at 1 after the close, and an open PR shares the milestone:
        # the script counts open issues itself.
        fake = FakeGitHub([rest_issue(milestone={"number": 2, "title": "M", "state": "open", "open_issues": 1})],
                          open_prs=[900])
        code, out, _ = run(fake, close_issue.completed, issue=7, proof=["commit abc", "pytest: 3 passed"])
        self.assertEqual(code, 0)
        self.assertIn("closed as completed", out)
        self.assertEqual(fake.writes[0][2], {"body": "## Proof\n\n- commit abc\n- pytest: 3 passed\n"})
        self.assertEqual(fake.writes[1][2], {"state": "closed", "state_reason": "completed"})
        self.assertEqual(fake.writes[2], ("PATCH", "repos/o/r/milestones/2", None))

    def test_a_milestone_with_another_open_issue_stays_open(self):
        milestone = {"number": 2, "title": "M", "state": "open", "open_issues": 2}
        fake = FakeGitHub([rest_issue(milestone=milestone), rest_issue(number=8, milestone=dict(milestone))])
        code, _, _ = run(fake, close_issue.completed, issue=7, proof=["commit abc"])
        self.assertEqual(code, 0)
        self.assertNotIn("milestones", " ".join(route for _, route, _ in fake.writes))

    def test_an_issue_closed_for_another_reason_is_not_reclosed(self):
        for handler, fields in ((close_issue.not_planned, {"owner_said": "drop it"}),
                                (close_issue.out_of_date, {"evidence": "v2 shipped"}),
                                (close_issue.duplicate, {"of": 3})):
            fake = FakeGitHub([rest_issue(state="closed", reason="completed"),
                               rest_issue(number=3, body="details (was #7)")])
            code, _, err = run(fake, handler, issue=7, **fields)
            self.assertEqual(code, close_issue.EXIT_FINDINGS, handler.__name__)
            self.assertIn("already closed as COMPLETED", err)
            self.assertEqual(fake.writes, [], handler.__name__)

    def test_an_error_that_is_not_http_422_is_not_taken_for_a_refused_reason(self):
        fake = FakeGitHub([rest_issue(), rest_issue(number=3, body="details (was #7)")])
        original = fake.__call__

        def rate_limited(*args, stdin=None):
            if args[2] == "PATCH" and json.loads(stdin).get("state_reason") == "duplicate":
                raise RuntimeError("gh api -X PATCH: API rate limit exceeded for user ID 1422335 (HTTP 403)")
            return original(*args, stdin=stdin)
        with self.assertRaisesRegex(RuntimeError, "HTTP 403"):
            run(rate_limited, close_issue.duplicate, issue=7, of=3)
        self.assertEqual(fake.issues[7]["state"], "open")

    def test_open_sub_issue_refuses_the_close_without_writing(self):
        fake = FakeGitHub([rest_issue()], sub_issues={7: [{"number": 8, "title": "c", "state": "open"}]})
        code, _, err = run(fake, close_issue.completed, issue=7, proof=["commit abc"])
        self.assertEqual(code, close_issue.EXIT_FINDINGS)
        self.assertIn("open sub-issue #8", err)
        self.assertEqual(fake.writes, [])

    def test_not_planned_closes_with_state_reason_not_planned(self):
        fake = FakeGitHub([rest_issue()])
        code, out, _ = run(fake, close_issue.not_planned, issue=7, owner_said="drop it")
        self.assertEqual(code, 0)
        self.assertEqual(fake.writes[-1][2], {"state": "closed", "state_reason": "not_planned"})

    def test_duplicate_closes_as_duplicate_and_comments_the_survivor(self):
        fake = FakeGitHub([rest_issue(), rest_issue(number=3, body="details (was #7)")])
        code, out, _ = run(fake, close_issue.duplicate, issue=7, of=3)
        self.assertEqual(code, 0, out)
        self.assertEqual(fake.writes[0][2], {"state": "closed", "state_reason": "duplicate"})
        self.assertEqual(fake.writes[1], ("POST", "repos/o/r/issues/7/comments", {"body": "Duplicate of #3"}))
        self.assertIn("closed as duplicate.", out)

    def test_duplicate_falls_back_to_not_planned_when_github_refuses_the_reason(self):
        fake = FakeGitHub([rest_issue(), rest_issue(number=3, body="details (was #7)")], refuse_duplicate=True)
        code, out, err = run(fake, close_issue.duplicate, issue=7, of=3)
        self.assertEqual(code, 0, err)
        self.assertIn("closing as not planned instead", err)
        self.assertIn("closed as not planned, marked a duplicate by comment", out)
        self.assertEqual(fake.issues[7]["state_reason"], "not_planned")
        self.assertEqual(fake.comments[7], [{"body": "Duplicate of #3"}])

    def test_duplicate_read_back_fails_without_the_duplicate_comment(self):
        fake = FakeGitHub([rest_issue(), rest_issue(number=3, body="details (was #7)")])
        original = fake.__call__

        def drop_comments(*args, stdin=None):
            if args[2] == "POST":
                return "{}"
            return original(*args, stdin=stdin)
        code, _, err = run(drop_comments, close_issue.duplicate, issue=7, of=3)
        self.assertEqual(code, close_issue.EXIT_FINDINGS)
        self.assertIn("not marked a duplicate of #3", err)


if __name__ == "__main__":
    unittest.main()
