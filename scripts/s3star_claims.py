#!/usr/bin/env python3
"""Prospective first-winner S3* claim refs, Organization #194 (not Index approval)."""
from __future__ import annotations

import argparse
import base64
import json
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request

REPO = "opensiro/vsm-oss-organization"
API = "https://api.github.com/repos/" + REPO
WAVE = re.compile(r"S3STAR-INDEX-BATCH-[0-9]{8}-W[0-9]{3}\Z")
SHA = re.compile(r"[0-9a-f]{40}\Z")
IDENT = re.compile(r"[A-Za-z0-9][A-Za-z0-9._:@/-]{7,120}\Z")
OUTCOMES = {"PASS", "FINDING", "INSUFFICIENT"}
TERMINAL = OUTCOMES | {"YIELDED", "BLOCKED"}
SCOPE = ("wave", "batch", "kind", "row")
PINS = ("manifest", "source_sha", "index_sha")
CLAIM_FIELDS = ("claim_id", "actor", *PINS)
SOURCE_SHA = re.compile(r"[0-9a-fA-F]{40}(?:[0-9a-fA-F]{24})?")
ORG = r"https://github\.com/opensiro/vsm-oss-organization/"
OVERRIDE = re.compile(ORG + r"issues/[1-9][0-9]*")
AUTHORIZATION = re.compile(ORG + r"pull/[1-9][0-9]*")
MANIFEST = re.compile(OVERRIDE.pattern + r"#issuecomment-[1-9][0-9]*")
EVIDENCE = re.compile(
    r"https://github\.com/opensiro/(?:vsm-oss-organization|vsm-harness-index)/"
    r"(?:issues|pull)/[1-9][0-9]*(?:#issuecomment-[1-9][0-9]*)?"
)


class AuditLockError(RuntimeError):
    pass


class GitHubError(AuditLockError):
    def __init__(self, code, message):
        super().__init__("GitHub HTTP %s: %s" % (code, message[:240]))
        self.code = code


class GitHub:
    def __init__(self, token):
        if not token:
            raise AuditLockError("GH_TOKEN/GITHUB_TOKEN is required")
        self.token = token

    def request(self, method, path, data=None):
        body = json.dumps(data).encode() if data is not None else None
        req = urllib.request.Request(API + path, method=method, data=body, headers={
            "Authorization": "Bearer " + self.token,
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
            "Content-Type": "application/json",
        })
        try:
            with urllib.request.urlopen(req, timeout=20) as response:
                return json.loads(response.read())
        except urllib.error.HTTPError as exc:
            raise GitHubError(exc.code, exc.read().decode(errors="replace")) from exc


def matches(pattern, value):
    return isinstance(value, str) and pattern.fullmatch(value) is not None


def validate_scope(payload):
    if (type(payload) is not dict or not matches(WAVE, payload.get("wave"))
            or type(payload.get("batch")) is not int or not 1 <= payload["batch"] <= 999999):
        raise AuditLockError("invalid wave/batch")
    if (payload.get("kind") not in ("semantic", "lifecycle")
            or type(payload.get("row")) is not int or not 1 <= payload["row"] <= 999):
        raise AuditLockError("invalid scope: one specific row and semantic/lifecycle kind required")


def validate(payload):
    validate_scope(payload)
    if not matches(SOURCE_SHA, payload.get("source_sha")) or not matches(SHA, payload.get("index_sha")):
        raise AuditLockError("expected full original revision and 40-character Index SHA")
    if not all(matches(IDENT, payload.get(k)) for k in ("actor", "claim_id")):
        raise AuditLockError("real actor/context and unique claim ID required")
    if not matches(MANIFEST, payload.get("manifest")):
        raise AuditLockError("manifest must link to an actual Organization freeze comment")
    if type(payload.get("epoch")) is not int or payload["epoch"] < 0:
        raise AuditLockError("invalid epoch")


def validate_terminal(outcome, evidence):
    if not isinstance(outcome, str) or outcome not in TERMINAL:
        raise AuditLockError("invalid terminal result")
    if not matches(EVIDENCE, evidence):
        raise AuditLockError("terminal receipt requires an owning GitHub record")


def same_claim(first, other):
    return first is not None and all(first[k] == other[k] for k in CLAIM_FIELDS)


def check_successor(handoff, owner):
    if handoff and any(owner[k] != handoff["frozen"][k] for k in PINS):
        raise AuditLockError("handoff changes the frozen source, Index or manifest")
    if handoff and (owner["claim_id"], owner["actor"]) != (
        handoff["next_claim_id"], handoff["next_actor"]
    ):
        raise AuditLockError("handoff forbids an unassigned new claimant")


def base(payload):
    return "s3star-locks/v1/{wave}/{batch}/{kind}-{row}".format(**payload)


def reference(payload, event):
    return "refs/tags/" + base(payload) + "/e%d-%s" % (payload["epoch"], event)


def record_path(payload, event):
    return "records/s3star/events/" + base(payload) + "/e%d-%s.json" % (payload["epoch"], event)


def read_ref(api, ref):
    try:
        return api.request("GET", "/git/ref/" + urllib.parse.quote(ref.removeprefix("refs/"), safe="/"))
    except GitHubError as exc:
        if exc.code == 404:
            return None
        raise


def commit_at(tag, expected_ref):
    obj = tag.get("object") if isinstance(tag, dict) else None
    if (not isinstance(obj, dict) or tag.get("ref") != expected_ref
            or obj.get("type") != "commit" or not matches(SHA, obj.get("sha"))):
        raise AuditLockError("missing or unexpected Git ref target")
    return obj["sha"]


def main_head(api, *, expected=None):
    head = commit_at(read_ref(api, "refs/heads/main"), "refs/heads/main")
    if expected is not None and head != expected:
        raise AuditLockError("Organization main moved, refresh the handoff before retrying")
    return head


def unique_keys(pairs):
    record = {}
    for key, value in pairs:
        if key in record:
            raise AuditLockError("duplicate event field")
        record[key] = value
    return record


def file_at(api, commit, path):
    response = api.request(
        "GET", "/contents/" + urllib.parse.quote(path, safe="/") + "?ref=" + commit
    )
    if (not isinstance(response, dict) or response.get("encoding") != "base64"
            or not isinstance(response.get("content"), str)):
        raise AuditLockError("invalid GitHub event payload")
    try:
        raw = base64.b64decode("".join(response["content"].split()), validate=True)
        data = json.loads(raw, object_pairs_hook=unique_keys)
    except (ValueError, RecursionError) as exc:
        raise AuditLockError("invalid GitHub event encoding") from exc
    if type(data) is not dict:
        raise AuditLockError("expected a GitHub record")
    return data


def event(api, payload, name):
    ref = reference(payload, name)
    tag = read_ref(api, ref)
    if tag is None:
        return None
    data = file_at(api, commit_at(tag, ref), record_path(payload, name))
    slot = {k: payload[k] for k in (*SCOPE, "epoch")}
    if data.get("schema") != "s3star-slot-v1" or data.get("slot") != slot or data.get("state") != name:
        raise AuditLockError("tag points at invalid or unrelated event")
    validate({**data["slot"], **{k: data.get(k) for k in CLAIM_FIELDS}})
    if name == "terminal":
        validate_terminal(data.get("outcome"), data.get("evidence_url"))
    return data


def handoff_history(api, payload, handoff):
    """Reconstruct the freeze and used claim IDs from append-only claim tags."""
    used = {handoff["next_claim_id"]}
    frozen = None
    previous = finished = None
    for epoch in range(handoff["active_epoch"]):
        old = dict(payload, epoch=epoch)
        previous = event(api, old, "claim")
        if not previous:
            raise AuditLockError("missing handoff predecessor claim")
        if previous["claim_id"] in used:
            raise AuditLockError("reused claim ID in handoff history")
        used.add(previous["claim_id"])
        pins = {k: previous[k] for k in PINS}
        if frozen is not None and frozen != pins:
            raise AuditLockError("handoff history changes the frozen source, Index or manifest")
        frozen = pins
        finished = event(api, old, "terminal")
        if finished and not same_claim(previous, finished):
            raise AuditLockError("handoff predecessor terminal belongs to a different claim")
    if not previous or previous["claim_id"] != handoff.get("previous_claim_id"):
        raise AuditLockError("handoff predecessor mismatch")
    if (not finished or finished["outcome"] != "YIELDED") and not handoff.get("maintainer_override_issue"):
        raise AuditLockError("requires YIELDED or explicit maintainer override")
    return frozen


def active_epoch(api, payload, *, main=None):
    path = "records/s3star/handoffs/" + base(payload) + ".json"
    main = main or main_head(api)
    try:
        handoff = file_at(api, main, path)
    except GitHubError as exc:
        if exc.code == 404:
            return 0, None
        raise
    epoch = handoff.get("active_epoch")
    if handoff.get("schema") != "s3star-handoff-v1" or type(epoch) is not int or epoch < 1:
        raise AuditLockError("invalid integrated handoff record")
    override = handoff.get("maintainer_override_issue")
    if override is not None and not matches(OVERRIDE, override):
        raise AuditLockError("maintainer override must identify an Organization issue")
    if not matches(AUTHORIZATION, handoff.get("authorization_pr")):
        raise AuditLockError("handoff must identify its integrated Organization PR")
    if not all(matches(IDENT, handoff.get(k)) for k in ("next_claim_id", "next_actor")):
        raise AuditLockError("handoff must name exact next actor and claim")
    return epoch, {**handoff, "frozen": handoff_history(api, payload, handoff)}


def create_event(api, payload, state, outcome=None, evidence=None, *, main=None):
    """Only POST /git/refs admits a winner: on existing tag return LOCKED."""
    main = main_head(api, expected=main)
    parent = api.request("GET", "/git/commits/" + main)
    data = {
        "schema": "s3star-slot-v1",
        "slot": {k: payload[k] for k in (*SCOPE, "epoch")},
        "state": state,
        "claim_id": payload["claim_id"],
        "actor": payload["actor"],
        "manifest": payload["manifest"],
        "source_sha": payload["source_sha"],
        "index_sha": payload["index_sha"],
    }
    if state == "terminal":
        data.update(outcome=outcome, evidence_url=evidence)
    tree = api.request("POST", "/git/trees", {
        "base_tree": parent["tree"]["sha"],
        "tree": [{"path": record_path(payload, state), "mode": "100644",
                  "type": "blob", "content": json.dumps(data, sort_keys=True) + "\n"}],
    })
    commit = api.request("POST", "/git/commits", {
        "message": "S3* %s: %s batch %s %s row %s" % (
            state, payload["wave"], payload["batch"], payload["kind"], payload["row"]),
        "tree": tree["sha"], "parents": [main],
    })
    ref = reference(payload, state)
    main_head(api, expected=main)
    try:
        api.request("POST", "/git/refs", {"ref": ref, "sha": commit["sha"]})
    except GitHubError as exc:
        if exc.code == 422 and read_ref(api, ref) is not None:
            return {"status": "LOCKED", "ref": ref}
        raise
    return {"status": "RECORDED", "ref": ref, "commit": commit["sha"]}


def claim(api, payload):
    validate(payload)
    main = main_head(api)
    epoch, successor = active_epoch(api, payload, main=main)
    if payload["epoch"] != epoch:
        raise AuditLockError("stale or unauthorized claim epoch")
    check_successor(successor, payload)
    if read_ref(api, reference(payload, "claim")) is not None:
        return {"status": "LOCKED", "ref": reference(payload, "claim")}
    return create_event(api, payload, "claim", main=main)


def finalize(api, payload, outcome, evidence_url):
    validate(payload)
    validate_terminal(outcome, evidence_url)
    main = main_head(api)
    epoch, successor = active_epoch(api, payload, main=main)
    if epoch != payload["epoch"]:
        raise AuditLockError("old claimant was superseded")
    check_successor(successor, payload)
    original = event(api, payload, "claim")
    if not same_claim(original, payload):
        raise AuditLockError("nonowner or changed source/ref cannot finalize")
    if read_ref(api, reference(payload, "terminal")) is not None:
        return {"status": "LOCKED", "ref": reference(payload, "terminal")}
    return create_event(api, payload, "terminal", outcome, evidence_url, main=main)


def reduce_receipts(receipts):
    """Count verified slot outcomes once and reject conflicting evidence."""
    slots = {}
    duplicates = 0
    for item in receipts:
        if item.get("verified_owner") is not True or item.get("outcome") not in OUTCOMES:
            continue
        key = tuple(item[k] for k in SCOPE)
        fingerprint = (item["claim_id"], item["outcome"], item.get("actor"), item.get("epoch"),
                       *(item.get(k) for k in PINS), item.get("evidence_url"))
        if key in slots:
            if slots[key] != fingerprint:
                raise AuditLockError("conflicting same-slot terminal receipts")
            duplicates += 1
        else:
            slots[key] = fingerprint
    return {"unique": len(slots), "supplements": duplicates,
            "semantic": sum(key[2] == "semantic" for key in slots),
            "lifecycle": sum(key[2] == "lifecycle" for key in slots)}


def verify_slots(api, slots):
    """Read one handoff snapshot. Count exact frozen coverage separately from discovery."""
    results = []
    pinned = set()
    main = main_head(api)
    for scope in slots:
        validate_scope(scope)
        epoch, successor = active_epoch(api, scope, main=main)
        if "epoch" in scope and (type(scope["epoch"]) is not int or scope["epoch"] != epoch):
            raise AuditLockError("requested claim epoch is stale")
        unit = dict(scope, epoch=epoch)
        first = event(api, unit, "claim")
        last = event(api, unit, "terminal")
        if first:
            check_successor(successor, first)
            if any(k in scope and scope[k] != first[k] for k in CLAIM_FIELDS):
                raise AuditLockError("claim differs from requested owner or frozen scope")
        if last is None:
            continue
        if not same_claim(first, last):
            raise AuditLockError("terminal receipt does not match accepted claimant")
        if last["outcome"] in OUTCOMES and all(k in scope for k in PINS):
            pinned.add(tuple(scope[k] for k in SCOPE))
        results.append({**last, **last["slot"], "verified_owner": True})
    main_head(api, expected=main)
    return {**reduce_receipts(results), "pinned": len(pinned)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("claim", "terminal"))
    for key in ("wave", "kind", "claim-id", "actor", "manifest", "source-sha", "index-sha"):
        parser.add_argument("--" + key, required=True)
    parser.add_argument("--batch", required=True, type=int)
    parser.add_argument("--row", required=True, type=int)
    parser.add_argument("--epoch", default=0, type=int)
    parser.add_argument("--outcome")
    parser.add_argument("--evidence-url")
    args = parser.parse_args()
    payload = vars(args)
    payload["claim_id"] = payload.pop("claim_id")
    try:
        api = GitHub(os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN"))
        if args.action == "claim":
            result = claim(api, payload)
        else:
            if not args.outcome or not args.evidence_url:
                raise AuditLockError("--outcome and --evidence-url required")
            result = finalize(api, payload, args.outcome, args.evidence_url)
        print(json.dumps(result, sort_keys=True))
        return 0 if result["status"] == "RECORDED" else 3
    except (AuditLockError, KeyError, ValueError) as exc:
        print(json.dumps({"status": "BLOCKED", "reason": str(exc)}), file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
