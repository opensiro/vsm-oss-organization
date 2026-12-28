#!/usr/bin/env python3
"""Read first-party GitHub S1 evidence without promoting URLs to S3 authority.

This module is a *factual* source verifier: it cannot grant D1-A, determine
whether a real question requires S3 rather than S1/S2, or replace the S1
actor's independent judgment. Never accepts permissions claimed by the model.
"""
from __future__ import annotations

from datetime import datetime, timezone
import json
import os
import re
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from github_s1_delivery import S1DeliveryError, delivery_message

S1_REPOS = frozenset({"vsm-harness-index", "vsm-harness-skills", "awesome-vsm-harness"})
ISSUE = re.compile(r"https://github\.com/opensiro/(vsm-harness-index|vsm-harness-skills|awesome-vsm-harness)/issues/([1-9][0-9]*)$")
COMMENT = re.compile(r"https://github\.com/opensiro/(vsm-harness-index|vsm-harness-skills|awesome-vsm-harness)/issues/([1-9][0-9]*)#issuecomment-([1-9][0-9]*)$")
PR = re.compile(r"https://github\.com/opensiro/(vsm-harness-index|vsm-harness-skills|awesome-vsm-harness)/pull/([1-9][0-9]*)$")
USER = re.compile(r"[A-Za-z0-9][A-Za-z0-9-]{0,38}$")
HEADER = "OPENSIRO_S1_ADMISSION_V1\n"
ACK_HEADER = "OPENSIRO_S1_ACK_V1\n"
WRITE_ROLES = frozenset({"write", "maintain", "admin"})


class GitHubEvidenceError(ValueError):
    pass


def check(condition: bool, message: str) -> None:
    if not condition:
        raise GitHubEvidenceError(message)


def issue_parts(url: str) -> tuple[str, str]:
    m = ISSUE.fullmatch(url) if isinstance(url, str) else None
    check(m is not None, "S1 issue URL must be in owning bounded repository")
    return m.group(1), m.group(2)


def comment_parts(url: str, target: str) -> tuple[str, str, str]:
    m = COMMENT.fullmatch(url) if isinstance(url, str) else None
    check(m is not None and url.startswith(target + "#issuecomment-"),
          "comment must be attached to exact owning S1 issue")
    return m.group(1), m.group(2), m.group(3)


def instant(value: object) -> datetime:
    check(isinstance(value, str) and value.endswith("Z"), "missing UTC source timestamp")
    try:
        d = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as e:
        raise GitHubEvidenceError("invalid UTC timestamp") from e
    check(d.tzinfo is not None, "timestamp must be aware")
    return d.astimezone(timezone.utc)


def unique_fields(pairs):
    result = {}
    for key, value in pairs:
        check(key not in result, "duplicate S1 record field")
        result[key] = value
    return result


def links_to(text: str, url: str) -> bool:
    """Match an entire plain or Markdown URL, excluding fragments and ID prefixes."""
    return re.search(r"(?<![\w/=])" + re.escape(url)
                     + r"(?=$|[\s)>\]'\x22\x60]|[.,;:!?](?:\s|$))", text) is not None


class GitHubS1Reader:
    """Use a narrowly allowlisted GitHub REST source API; no writes or trust in URL shapes."""

    def __init__(self, *, token: str | None = None, fetch=None):
        self._token = token if token is not None else os.environ.get("GITHUB_TOKEN")
        self._fetch = fetch
        check(fetch is not None or isinstance(self._token, str) and bool(self._token),
              "authenticated GitHub REST read token required for collaborator permission checks")

    def _get(self, repo: str, route: str) -> dict:
        check(repo in S1_REPOS, "repository outside operational S1 boundary")
        path = "/repos/opensiro/" + repo + "/" + route
        if self._fetch is not None:
            obj = self._fetch(path)
        else:
            req = Request("https://api.github.com" + path, headers={
                "Authorization": "Bearer " + self._token,
                "Accept": "application/vnd.github+json",
                "X-GitHub-Api-Version": "2022-11-28",
                "User-Agent": "opensiro-s3-s1-primary-evidence",
            })
            try:
                with urlopen(req, timeout=15) as res:
                    raw = res.read(300001)
            except (HTTPError, URLError, TimeoutError) as exc:
                raise GitHubEvidenceError("S1 GitHub source unavailable; fail closed") from exc
            check(len(raw) <= 300000, "GitHub source payload exceeds bound")
            try:
                obj = json.loads(raw)
            except (ValueError, UnicodeError) as exc:
                raise GitHubEvidenceError("GitHub source JSON invalid") from exc
        check(type(obj) is dict, "GitHub source object is unavailable")
        return obj

    def _authorized_user(self, repo: str, login: object) -> str:
        check(type(login) is str and USER.fullmatch(login) is not None,
              "unknown or invalid S1 actor login")
        result = self._get(repo, "collaborators/" + login + "/permission")
        check(result.get("permission") in WRITE_ROLES,
              "no independently inspected S1 write/maintain/admin capability")
        return login

    def issue(self, repo: str, number: str, *, require_open: bool) -> dict:
        obj = self._get(repo, "issues/" + number)
        check(obj.get("html_url") == f"https://github.com/opensiro/{repo}/issues/{number}"
              and not obj.get("pull_request"), "source issue missing or mismatched")
        if require_open:
            check(obj.get("state") == "open", "current S1 work item not open")
        return obj

    def comment(self, target: str, comment_url: str) -> dict:
        repo, issue_no, comment_id = comment_parts(comment_url, target)
        obj = self._get(repo, "issues/comments/" + comment_id)
        check(obj.get("html_url") == comment_url
              and isinstance(obj.get("user"), dict)
              and isinstance(obj.get("body"), str),
              "source comment missing, invalid or wrong owning issue")
        return obj

    def read_s1_admission(self, case: dict) -> dict:
        """Verify current authentic S1 ADMIT only, never claim S3-level semantic authority."""
        check(type(case) is dict, "S3 candidate case is not a source object")
        target = case.get("return_target")
        repo, issue_no = issue_parts(target)
        self.issue(repo, issue_no, require_open=True)
        ref = case.get("s1_admission_comment_url")
        approval = self.comment(target, ref)
        login = self._authorized_user(repo, approval["user"].get("login"))
        text = approval["body"]
        check(text.startswith(HEADER), "no explicit standardized S1 admission record")
        try:
            admitted = json.loads(text[len(HEADER):], object_pairs_hook=unique_fields)
        except (ValueError, RecursionError) as exc:
            raise GitHubEvidenceError("invalid S1 admission record") from exc
        check(type(admitted) is dict
              and set(admitted) == {"verdict", "target", "commitment_id"}
              and admitted.get("verdict") == "ADMIT"
              and admitted.get("target") == target
              and admitted.get("commitment_id") == case.get("commitment_id"),
              "not an admitted current bounded S1 work item")
        refs = case.get("nonlocal_evidence_refs")
        check(type(refs) is list and len(refs) >= 2,
              "nonlocal primary facts not supplied")
        domains = set()
        for item in refs:
            source_repo, source_no = issue_parts(item)
            self.issue(source_repo, source_no, require_open=False)
            domains.add(source_repo)
        check(len(domains) >= 2, "nonlocal source inventory must span two real S1 domains")
        return {
            "admitted": True,
            "return_target": target,
            "commitment_id": case["commitment_id"],
            "s1_admission_ref": ref,
            "s1_admission_actor": login,
            "source_repositories_verified": sorted(domains),
            "nonlocal_right_verified": False,
            "s1_s2_s5_falsifiers_checked": False,
            "limitation": "S1 admission/source existence verified; nonlocal S3 discretion requires separate actual semantic examination."
        }

    def verify_s1_return(self, action: dict, *, acknowledgement_ref: str,
                         effect_pr_ref: str) -> dict:
        """Check delivery, positive acknowledgement and merge facts. Never certify effect."""
        check(type(action) is dict and action.get("status") == "S1_RETURN_SENT_EFFECT_UNVERIFIED"
              and action.get("closed") is False and "S1_acknowledgement_ref" in action
              and action["S1_acknowledgement_ref"] is None
              and action.get("S1_effect_refs") == [], "S3 return is not an unclosed delivered action")
        target = action.get("return_target")
        repo, issue_no = issue_parts(target)
        try:
            action_id, body = delivery_message(action)
        except S1DeliveryError as exc:
            raise GitHubEvidenceError("invalid delivered action") from exc
        self.issue(repo, issue_no, require_open=False)
        transport_ref = action.get("transport_url")
        sent = self.comment(target, transport_ref)
        transport_actor = sent["user"].get("login")
        check(isinstance(transport_actor, str) and USER.fullmatch(transport_actor)
              and transport_actor == action.get("transport_login") and sent["body"] == body,
              "S3 delivery differs from the original sender or action")
        sent_at = instant(sent.get("created_at"))
        check(instant(sent.get("updated_at")) == sent_at, "edited S3 delivery")

        ack = self.comment(target, acknowledgement_ref)
        ack_actor = self._authorized_user(repo, ack["user"].get("login"))
        check(ack_actor.casefold() != transport_actor.casefold(),
              "S3 transport actor cannot self-attest S1 acknowledgement")
        ack_at = instant(ack.get("created_at"))
        check(ack_at > sent_at and instant(ack.get("updated_at")) == ack_at,
              "S1 acknowledgement was edited or does not postdate delivery")
        check(ack["body"].startswith(ACK_HEADER), "explicit S1 acknowledgement required")
        try:
            record = json.loads(ack["body"][len(ACK_HEADER):], object_pairs_hook=unique_fields)
        except (ValueError, RecursionError) as exc:
            raise GitHubEvidenceError("invalid S1 acknowledgement") from exc
        check(record == {"verdict": "ACK", "action_id": action_id, "transport_url": transport_ref},
              "S1 did not acknowledge this exact action and delivery")

        m = PR.fullmatch(effect_pr_ref) if isinstance(effect_pr_ref, str) else None
        check(m is not None and m.group(1) == repo,
              "effect PR must belong to exact owning S1 repository")
        p = self._get(repo, "pulls/" + m.group(2))
        check(p.get("html_url") == effect_pr_ref and p.get("merged") is True
              and isinstance(p.get("merge_commit_sha"), str)
              and re.fullmatch(r"[0-9a-f]{40}", p["merge_commit_sha"]) is not None
              and type(p.get("changed_files")) is int and p["changed_files"] > 0,
              "effect PR not demonstrably merged and changed")
        check(instant(p.get("merged_at")) > ack_at, "merge must postdate S1 acknowledgement")
        check(isinstance(p.get("body"), str) and links_to(p["body"], target)
              and links_to(p["body"], transport_ref),
              "merged S1 PR does not link exact work and S3 instruction")
        check(type(p.get("user")) is dict, "missing PR author")
        author = self._authorized_user(repo, p["user"].get("login"))
        check(author.casefold() != transport_actor.casefold(),
              "S3 actor authored alleged independent S1 repair")
        commit_url = f"https://github.com/opensiro/{repo}/commit/{p['merge_commit_sha']}"
        return {
            "action_id": action_id,
            "transport_url": transport_ref,
            "transport_login": transport_actor,
            "acknowledgement_ref": acknowledgement_ref,
            "acknowledgement_login": ack_actor,
            "pr_author": author,
            "effect_refs": [effect_pr_ref, commit_url],
            "effect_verified": False,
        }
