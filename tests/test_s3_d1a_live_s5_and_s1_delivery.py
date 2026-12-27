"""Hypothetical API fixtures only; no owner approval or S1 writes."""
import base64
import copy
from datetime import datetime, timezone
import importlib.util
import json
from pathlib import Path
import unittest

ROOT=Path(__file__).resolve().parents[1]
MODE=ROOT/"modes"/"s3-autonomous"
def mod(name):
    spec=importlib.util.spec_from_file_location(name,MODE/(name+".py"))
    obj=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(obj)
    return obj
auth=mod("github_s5_authority")
send=mod("github_s1_delivery")
SAVED=json.loads((ROOT/"contracts/s3/autonomous-d1a.json").read_text())
BASE="a"*40
HEAD="b"*40
ACTOR="s3-autonomous-test-runtime-001"
REF="https://github.com/opensiro/vsm-oss-organization/issues/5#issuecomment-987"
TARGET="https://github.com/opensiro/awesome-vsm-harness/issues/7"
START="2026-10-15T12:00:00Z"
END="2026-10-18T12:00:00Z"
AT=datetime(2026,10,16,10,tzinfo=timezone.utc)
def active():
    d=copy.deepcopy(SAVED)
    d.update(status="ACTIVE",recipient_execution_identity=ACTOR,
        owner_attestation_url=REF,grant_publication_commit=BASE,
        effective_from_utc=START,expires_at_utc=END)
    return d
def fixtures():
    d=active()
    # The earlier source snapshot cannot know a later S5 comment URL or
    # its own commit SHA. Both pointers remain null until phase two.
    p={**d,"owner_attestation_url":None,"grant_publication_commit":None}
    obj={"decision":"AUTHORIZE_D1A","recipient_execution_identity":ACTOR,
      "allowed_classes":d["allowed_classes"],
      "allowed_standing_commitments":d["allowed_standing_commitments"],
      "effective_from_utc":START,"expires_at_utc":END,
      "grant_publication_commit":BASE}
    def blob(x):
        return {"encoding":"base64","content":base64.b64encode(json.dumps(x).encode()).decode()}
    pre="/repos/opensiro/vsm-oss-organization"
    return {
        pre+"/branches/main":{"commit":{"sha":HEAD}},
        pre+"/compare/"+BASE+"..."+HEAD:{"status":"ahead"},
        pre+"/contents/contracts/s3/autonomous-d1a.json?ref="+HEAD:blob(d),
        pre+"/contents/contracts/s3/autonomous-d1a.json?ref="+BASE:blob(p),
        pre+"/issues/comments/987":{"html_url":REF,"created_at":"2026-10-15T10:00:00Z",
            "user":{"login":"xLagerFeuer"},"body":auth.ATTEST+json.dumps(obj)},
        pre+"/issues/5":{"number":5},
        pre+"/issues/5/comments?per_page=100&page=1":[]
    }
def fetch(data):
    def get(path):
        if path not in data:raise auth.S5AuthorizationError("missing remote primary source")
        return data[path]
    return get
def action():
    return {"owner_class":"agent","actor_execution_id":ACTOR,
        "grant_owner_receipt":REF,"selected_class":"REQUIRE_REPAIR",
        "instruction":"Return a narrowly scoped current shared obligation correction",
        "evidence_refs":[TARGET],"return_target":TARGET,
        "commitment_id":"canonical-publication-continuity",
        "closed":False,"S1_acknowledgement_ref":None,"S1_effect_refs":[]}
def authority(a):
    return {"authorized":True,"revocation_checked":True,
            "owner_comment_url":REF,"attested_actor":ACTOR}
def admitted(a):
    return {"admitted":True,"return_target":TARGET,"commitment_id":a["commitment_id"],
            "nonlocal_right_verified":True,"s1_s2_s5_falsifiers_checked":True}

class S5Checks(unittest.TestCase):
    def verify(self,data=None,**kw):
        return auth.verify_active_grant(active(),ACTOR,fetch(data or fixtures()),now=AT,**kw)
    def test_real_shipped_source_inactive(self):
        with self.assertRaisesRegex(auth.S5AuthorizationError,"not active"):
            auth.verify_active_grant(SAVED,ACTOR,lambda x:self.fail("called"))
    def test_login_not_parent_authority(self):
        with self.assertRaisesRegex(auth.S5AuthorizationError,"not independently"):
            self.verify()
    def test_structural_source_check_requires_parent_assurance(self):
        self.assertTrue(self.verify(parent_authorship=lambda _:True)["authorized"])
    def test_first_phase_snapshot_is_not_operational(self):
        d=fixtures()
        pre="/repos/opensiro/vsm-oss-organization"
        path=pre+"/contents/contracts/s3/autonomous-d1a.json?ref="+BASE
        snapshot=json.loads(base64.b64decode(d[path]["content"]))
        self.assertIsNone(snapshot["owner_attestation_url"])
        self.assertIsNone(snapshot["grant_publication_commit"])
        with self.assertRaisesRegex(auth.S5AuthorizationError,"Invalid bounded"):
            auth.verify_active_grant(snapshot, ACTOR, fetch(d),
                                     parent_authorship=lambda _:True, now=AT)

    def test_first_phase_cannot_preclaim_future_s5_comment(self):
        d=fixtures()
        pre="/repos/opensiro/vsm-oss-organization"
        path=pre+"/contents/contracts/s3/autonomous-d1a.json?ref="+BASE
        snapshot=json.loads(base64.b64decode(d[path]["content"]))
        snapshot["owner_attestation_url"]=REF
        d[path]["content"]=base64.b64encode(json.dumps(snapshot).encode()).decode()
        with self.assertRaisesRegex(auth.S5AuthorizationError,"inert grant snapshot"):
            self.verify(d,parent_authorship=lambda _:True)

    def test_second_phase_cannot_mutate_scope(self):
        d=fixtures()
        pre="/repos/opensiro/vsm-oss-organization"
        path=pre+"/contents/contracts/s3/autonomous-d1a.json?ref="+BASE
        snapshot=json.loads(base64.b64decode(d[path]["content"]))
        snapshot["allowed_classes"]=["CONTINUE"]
        d[path]["content"]=base64.b64encode(json.dumps(snapshot).encode()).decode()
        with self.assertRaisesRegex(auth.S5AuthorizationError,"inert grant snapshot"):
            self.verify(d,parent_authorship=lambda _:True)

    def test_revocation_blocks_even_with_active_grant(self):
        d=fixtures()
        d["/repos/opensiro/vsm-oss-organization/issues/5/comments?per_page=100&page=1"]=[
          {"user":{"login":"xLagerFeuer"},
           "body":auth.REVOKE+json.dumps({"owner_attestation_url":REF})}]
        with self.assertRaisesRegex(auth.S5AuthorizationError,"revoked"):
            self.verify(d,parent_authorship=lambda _:True)
    def test_wrong_owner_main_and_incomplete_history_fail(self):
        for kind in ("owner","diverged","truncated"):
            d=fixtures()
            pre="/repos/opensiro/vsm-oss-organization"
            if kind=="owner": d[pre+"/issues/comments/987"]["user"]["login"]="s3-agent"
            elif kind=="diverged": d[pre+"/compare/"+BASE+"..."+HEAD]["status"]="diverged"
            else:d[pre+"/issues/5/comments?per_page=100&page=1"]=[
                {"user":{"login":"other"},"body":"ordinary"} for _ in range(100)]
            with self.subTest(kind=kind),self.assertRaises(auth.S5AuthorizationError):
                self.verify(d,parent_authorship=lambda _:True)

class S1Writes(unittest.TestCase):
    def execute(self, a=None, authcheck=authority, admcheck=admitted, login="d1a-bot", state="open", comments=None):
        calls=[]
        prefix="/repos/opensiro/awesome-vsm-harness"
        def api(method,path,body):
            calls.append((method,path,body))
            if (method,path)==("GET","/user"):return {"login":login}
            if (method,path)==("GET",prefix+"/collaborators/"+login+"/permission"):
                return {"permission":"write"}
            if (method,path)==("GET",prefix+"/issues/7"):
                return {"state":state,"html_url":TARGET}
            if (method,path)==("GET",prefix+"/issues/7/comments?per_page=100&page=1"):
                return comments or []
            if (method,path)==("POST",prefix+"/issues/7/comments"):
                return {"html_url":TARGET+"#issuecomment-22","user":{"login":login}}
            raise send.S1DeliveryError("unexpected API operation")
        try:return send.deliver(a or action(),api=api,verify_authority=authcheck,
                 verify_admission=admcheck,transport_login=login),calls
        except Exception as e:e.calls=calls;raise
    def test_no_verified_grant_no_api_request(self):
        with self.assertRaises(send.S1DeliveryError) as e:
            self.execute(authcheck=lambda x:{"authorized":False})
        self.assertEqual([],e.exception.calls)
    def test_no_admitted_s3_no_api_request(self):
        with self.assertRaises(send.S1DeliveryError) as e:
            self.execute(admcheck=lambda x:{"admitted":False})
        self.assertEqual([],e.exception.calls)
    def test_wrong_commitment_cannot_use_another_admission(self):
        with self.assertRaises(send.S1DeliveryError) as error:
            self.execute(admcheck=lambda a: {**admitted(a), "commitment_id":"different-commitment"})
        self.assertEqual([], error.exception.calls)

    def test_post_once_and_idempotent_retry(self):
        result,calls=self.execute()
        self.assertEqual("POSTED_S1_EFFECT_UNVERIFIED",result["delivery_status"])
        self.assertEqual(1,sum(m=="POST" for m,*_ in calls))
        body=next(x[2]["body"] for x in calls if x[0]=="POST")
        duplicate={"body":body,"html_url":result["transport_url"],
                   "user":{"login":"d1a-bot"}}
        again,calls2=self.execute(comments=[duplicate])
        self.assertEqual("ALREADY_SENT",again["delivery_status"])
        self.assertEqual("d1a-bot",result["transport_login"])
        self.assertEqual("d1a-bot",again["transport_login"])
        self.assertEqual(0,sum(m=="POST" for m,*_ in calls2))
    def test_nonparent_account_and_open_s1_required(self):
        for kwargs in ({"login":"xLagerFeuer"},{"login":"XLAGERFEUER"},{"state":"closed"}):
            with self.assertRaises(send.S1DeliveryError):
                self.execute(**kwargs)
    def test_inadmissible_class_or_preclosed_effect_blocked(self):
        for x in ({"selected_class":"STOP"},{"closed":True},
                  {"S1_effect_refs":["https://github.com/opensiro/awesome-vsm-harness/pull/12"]}):
            with self.assertRaises(send.S1DeliveryError):self.execute(a={**action(),**x})



class DeliveryWindow(unittest.TestCase):
    """Only local adapters. A history read can outlive a preflight result."""

    def setUp(self):
        self.events = []
        self.pending = action()
        self.sent = []
        self.change = None
        self.scanned = False
        self.source = fixtures()
        self.login = "d1a-bot"

    def check_authority(self, candidate):
        self.events.append("authority")
        if self.scanned and self.change == "revoked":
            self.source["/repos/opensiro/vsm-oss-organization/issues/5/comments?per_page=100&page=1"] = [
                {"user": {"login": "xLagerFeuer"},
                 "body": auth.REVOKE + json.dumps({"owner_attestation_url": REF})}]
        now = AT
        if self.scanned and self.change == "expired":
            now = datetime.fromisoformat(END.replace("Z", "+00:00"))
        return auth.verify_active_grant(active(), candidate["actor_execution_id"],
            fetch(self.source), now=now, parent_authorship=lambda _: True)

    def check_admission(self, candidate):
        self.events.append("admission")
        if self.scanned and self.change == "unavailable":
            raise OSError("fixture admission source unavailable")
        result = admitted(candidate)
        if self.scanned and self.change == "withdrawn":
            result["admitted"] = False
        return result

    def api(self, method, path, body):
        base = "/repos/opensiro/awesome-vsm-harness"
        if method == "POST":
            self.events.append("post")
            self.sent.append(body)
            self.assertEqual(base + "/issues/7/comments", path)
            return {"html_url": TARGET + "#issuecomment-22", "user": {"login": self.login}}
        self.assertEqual(("GET", None), (method, body))
        change = self.change if self.scanned else None
        if path == "/user":
            return {"login": "other-bot" if change == "identity" else self.login}
        if path == base + "/collaborators/d1a-bot/permission":
            return {"permission": "read" if change == "permission" else "write"}
        if path == base + "/issues/7":
            issue = {"state": "closed" if change == "closed" else "open", "html_url": TARGET}
            if change == "pull":
                issue["pull_request"] = {}
            return issue
        if path == base + "/issues/7/comments?per_page=100&page=1":
            self.events.append("page-1")
            return [{"body": "earlier"}] * 100
        if path == base + "/issues/7/comments?per_page=100&page=2":
            self.events.append("page-2")
            self.scanned = True
            if self.change == "action":
                self.pending["evidence_refs"].append(TARGET)
            return []
        self.fail("unexpected fixture request")

    def attempt(self):
        return send.deliver(self.pending, api=self.api, transport_login=self.login,
                            verify_authority=self.check_authority,
                            verify_admission=self.check_admission)

    def test_expiry_at_final_check_stops_delivery(self):
        self.change = "expired"
        with self.assertRaisesRegex(auth.S5AuthorizationError, "expired"):
            self.attempt()
        self.assertEqual([], self.sent)

    def test_revocation_during_scan_stops_delivery(self):
        self.change = "revoked"
        with self.assertRaisesRegex(auth.S5AuthorizationError, "revoked"):
            self.attempt()
        self.assertEqual([], self.sent)

    def test_unavailable_admission_stops_delivery(self):
        self.change = "unavailable"
        with self.assertRaisesRegex(OSError, "admission source unavailable"):
            self.attempt()
        self.assertEqual([], self.sent)

    def test_withdrawn_admission_stops_delivery(self):
        self.change = "withdrawn"
        with self.assertRaisesRegex(send.S1DeliveryError, "admission"):
            self.attempt()
        self.assertEqual([], self.sent)

    def test_changed_transport_or_issue_stops_delivery(self):
        for change in ("identity", "permission", "closed", "pull"):
            with self.subTest(change=change):
                self.scanned = False
                self.change = change
                with self.assertRaises(send.S1DeliveryError):
                    self.attempt()
                self.assertTrue(self.scanned)
                self.assertEqual([], self.sent)

    def test_changed_action_does_not_send_original_body(self):
        self.change = "action"
        with self.assertRaisesRegex(send.S1DeliveryError, "pending action changed"):
            self.attempt()
        self.assertEqual([], self.sent)

    def test_last_check_precedes_single_write_with_effect_pending(self):
        result = self.attempt()
        self.assertEqual("POSTED_S1_EFFECT_UNVERIFIED", result["delivery_status"])
        self.assertEqual(1, len(self.sent))
        self.assertEqual(["authority", "admission", "page-1", "page-2",
                          "admission", "authority", "post"], self.events)


if __name__=="__main__":unittest.main()
