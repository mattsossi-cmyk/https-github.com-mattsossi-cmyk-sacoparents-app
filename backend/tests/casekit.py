"""Shared helpers for tests: Align is professional-initiated, so parents are
created through a real invitation (pro creates case -> parent registers with
the invite token -> parent accepts)."""
import os
import uuid
from dataclasses import dataclass

import requests
from dotenv import load_dotenv

load_dotenv("/app/backend/.env")

# Throwaway password for self-destructing test accounts only — not a real secret.
TEST_PASSWORD = os.environ.get("E2E_TEST_PASSWORD", "testpass123")

ANSWER_KEYS = ["needs_most", "working_well", "concerns", "improve", "options", "other_parent"]


def run_backend_async(code: str) -> str:
    """Run `await`-style backend code in a fresh interpreter (own event loop + Motor client), e.g. cron functions with a fake 'now'.
    `code` is the body of an async main(); its printed stdout is returned. Keeps Motor's loop binding out of the pytest process."""
    import subprocess
    import sys
    src = "import asyncio, sys, json\nsys.path.insert(0, '/app/backend')\nfrom dotenv import load_dotenv\nload_dotenv('/app/backend/.env')\nasync def main():\n" + "".join(f"    {ln}\n" for ln in code.strip("\n").splitlines()) + "asyncio.run(main())\n"
    out = subprocess.run([sys.executable, "-c", src], cwd="/app/backend", capture_output=True, text=True, timeout=120)
    assert out.returncode == 0, out.stderr[-1500:]
    return out.stdout


@dataclass
class CaseSpec:
    subject: str = "education"
    child: str = "TEST_Kid"
    custom_subject: str = ""
    subjects: list | None = None
    pa_email: str | None = None
    pb_email: str | None = None
    case_reference: str = ""


def _approve(email: str) -> None:
    """Test fixtures act as already-approved professionals (real signups are pending)."""
    import pymongo
    client = pymongo.MongoClient(os.environ["MONGO_URL"])
    client[os.environ["DB_NAME"]].users.update_one({"email": email.lower()}, {"$set": {"approved": True}})
    client.close()


def ref_parents() -> dict:
    """Court referrals now require both parents' names and emails (private links are created at submission)."""
    return {"parent_a_name": "Ann Test", "parent_a_email": f"t_pa_{uuid.uuid4().hex[:8]}@example.com",
            "parent_b_name": "Ben Test", "parent_b_email": f"t_pb_{uuid.uuid4().hex[:8]}@example.com"}


class _Resp:
    """Minimal response shim so legacy tests can keep `r.status_code` / `r.json()` after the court-opens-the-case change."""
    def __init__(self, status: int, data: dict):
        import json
        self.status_code, self._data, self.text = status, data, json.dumps(data)

    def json(self) -> dict:
        return self._data


def court_case(api: str, pro: requests.Session, ref: dict) -> _Resp:
    """Court referrals open their case (and both private parent links) at submission; fetch it like the old create call did."""
    r = pro.get(f"{api}/joint/reports/{ref['case_id']}")
    if r.status_code != 200:
        return _Resp(r.status_code, {"detail": r.text})
    inv = pro.get(f"{api}/professional/court-referrals/{ref['id']}/invites").json()
    return _Resp(200, {**r.json(), "invitations": inv["invitations"]})


def new_user(api: str, role: str = "professional", name: str = "T", email: str | None = None,
             password: str | None = None, invite: str = "") -> requests.Session:
    s = requests.Session()
    email = email or f"t_{uuid.uuid4().hex[:8]}@example.com"
    r = s.post(f"{api}/auth/register", json={
        "name": name, "email": email, "password": password or TEST_PASSWORD, "role": role,
        "invite": invite, "agreements_accepted": role in ("professional", "judge"),
        **({"organization": "Test District Court", "pro_role": "Judge"} if role == "judge" else {}),
    })
    assert r.status_code == 200, f"register {role} failed: {r.status_code} {r.text}"
    if role in ("professional", "judge"):
        _approve(email)
    s.email = email
    s.name = name
    return s


def new_case(api: str, spec: CaseSpec | None = None, **overrides) -> tuple:
    """Pro creates a case; both parents register via their invite tokens and accept.
    Returns (pro, pa, pb, create_response_dict)."""
    spec = spec or CaseSpec(**overrides)
    pro = new_user(api, "professional", "Pro")
    ea = spec.pa_email or f"t_pa_{uuid.uuid4().hex[:8]}@example.com"
    eb = spec.pb_email or f"t_pb_{uuid.uuid4().hex[:8]}@example.com"
    payload = {
        "subject": spec.subject, "custom_subject": spec.custom_subject, "child_name": spec.child,
        "parent_a_name": "Parent A", "parent_a_email": ea,
        "parent_b_name": "Parent B", "parent_b_email": eb,
    }
    if spec.subjects:
        payload["subjects"] = spec.subjects
    if spec.case_reference:
        payload["case_reference"] = spec.case_reference
    r = pro.post(f"{api}/joint/reports/professional", json=payload)
    assert r.status_code == 200, f"pro create failed: {r.status_code} {r.text}"
    d = r.json()
    toks = {i["role"]: i["link"].split("invite=")[-1] for i in d["invitations"]}
    pa = new_user(api, "parent", "Parent A", email=ea, invite=toks["a"])
    pb = new_user(api, "parent", "Parent B", email=eb, invite=toks["b"])
    for s, tok in ((pa, toks["a"]), (pb, toks["b"])):
        r = s.post(f"{api}/joint/invitations/accept", json={"code": tok})
        assert r.json().get("ok"), f"accept failed: {r.text}"
    return pro, pa, pb, d


def fill(api: str, session: requests.Session, rid: str, theme: str) -> dict:
    answers = {
        "needs_most": f"Our child needs {theme} academic support and consistent homework routines.",
        "working_well": f"The current homework schedule at my home works with {theme} consistent evening routines.",
        "concerns": f"I'm concerned about inconsistent homework completion and {theme} varying expectations between homes.",
        "improve": f"I would like to improve communication about homework and academic {theme} expectations.",
        "options": f"Option A: shared homework log. Option B: same homework times. {theme} coordinated with teacher.",
        "other_parent": f"The other parent likely worries about homework quality and {theme} academic consistency.",
    }
    r = session.post(f"{api}/joint/reports/{rid}/safety-screening/decline")  # Start-with-Safety step is required; answers are not
    assert r.status_code == 200, f"safety step failed: {r.status_code} {r.text}"
    if session.get(f"{api}/joint/reports/{rid}/court-notice").json().get("required"):  # court-referred: both Important Notices must be signed first
        session.post(f"{api}/joint/reports/{rid}/court-notice-ack", json={"signature_name": "Test Parent", "accepted": ["confidentiality", "professional", "ai"]})
    r = session.put(f"{api}/joint/reports/{rid}/responses", json={"answers": answers})
    assert r.status_code == 200, f"fill failed: {r.status_code} {r.text}"
    return r.json()


def completed_case(api: str, subject: str = "education", **kwargs) -> tuple:
    """Full cycle: case created, both parents accept and complete. Returns (pro, pa, pb, report, detail)."""
    pro, pa, pb, d = new_case(api, CaseSpec(subject=subject, **kwargs))
    rid = d["id"]
    fill(api, pa, rid, "alpha")
    fill(api, pb, rid, "beta")
    detail = pro.get(f"{api}/joint/reports/{rid}").json()
    assert detail["status"] == "ready", detail["status"]
    return pro, pa, pb, d, detail



def complete_both(api: str, pro: requests.Session, rid: str, invitations: list) -> tuple:
    """Given a pro-created case's invitations, register both parents, accept, and complete. Returns (pa, pb)."""
    toks = {i["role"]: i["link"].split("invite=")[-1] for i in invitations}
    emails = {i["role"]: i["invitee_email"] for i in invitations}
    sessions = {}
    for role in ("a", "b"):
        s = new_user(api, "parent", f"Parent {role.upper()}", email=emails[role], invite=toks[role])
        assert s.post(f"{api}/joint/invitations/accept", json={"code": toks[role]}).json().get("ok")
        fill(api, s, rid, "alpha" if role == "a" else "beta")
        sessions[role] = s
    return sessions["a"], sessions["b"]


def finalize_lens(api: str, pro: requests.Session, rid: str, signature: str = "QA Court Pro") -> dict:
    """Walk the Legal Lens Report builder to final: open every section -> confirm every category -> findings/child/briefs -> safety statement -> sign. Returns the view."""
    v = pro.get(f"{api}/cases/{rid}/legal-report")
    assert v.status_code == 200, v.text
    v = v.json()
    act = lambda body: pro.post(f"{api}/cases/{rid}/legal-report/action", json=body)  # noqa: E731
    for key, _ in v["sections"]:
        assert act({"action": "open_section", "section": key}).status_code == 200
    assert act({"action": "set_info", "info": {"scope": "Report on the parents' communication about the child.", "professional": f"{signature}, Mediator", "signerLine": f"{signature}, Mediator"}}).status_code == 200
    for r in v["rows"]:
        assert act({"action": "set_row", "key": r["key"], "confirmed": True}).status_code == 200
    if v["selections"]["safety"]["screening"] == "incomplete":
        assert act({"action": "screening_override", "reason": "QA: screening not part of this test case."}).status_code == 200
    r = act({"action": "set_selections", "selections": {"safetyStatement": "No safety concern was raised.", "nature": "These conflicts are about method, not goals.",
                                                        "findings": {"obs": "Both parents describe the same goal for the child.", "con": "The difference is one of method, not goal.", "safety": "None raised.", "limits": "Self-reported answers only."},
                                                        "child": "A settled, predictable week in both homes.", "briefs": {"A": "Wants timely updates.", "B": "Wants shorter messages.", "child": "Doing well at school."},
                                                        "options": {"proto": {"view": "proposed", "note": "One app for routine messages."}}}})
    assert r.status_code == 200, r.text
    r = act({"action": "finalize", "confirm": True, "name": signature})
    assert r.status_code == 200, r.text
    return r.json()
