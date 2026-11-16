"""Iter-156: Admin report menus (options / Resource Directory / Professional Roster), draft pickup, finalized freeze, reset."""
import hashlib
import os
import sys
import uuid

import pytest
import requests

sys.path.insert(0, "/app/backend/tests")
from dotenv import load_dotenv  # noqa: E402

load_dotenv("/app/frontend/.env")
from casekit import completed_case, finalize_lens  # noqa: E402

API = os.environ["REACT_APP_BACKEND_URL"].rstrip("/") + "/api"
TAG = uuid.uuid4().hex[:5]
ST = {}


def login(email):
    s = requests.Session()
    r = s.post(f"{API}/auth/login", json={"email": email, "password": "testpass123"})
    if r.status_code != 200:
        pytest.skip(f"login {email} failed {r.status_code}")
    return s


@pytest.fixture(scope="module")
def admin():
    s = login("smoke139.admin@qa-smoke-sacp.com")
    yield s
    r = s.post(f"{API}/admin/report-menus/reset")  # always restore the seed
    assert r.status_code == 200 and r.json()["customized"] is False


def opt(k):
    return {"key": k, "name": f"Reunification counseling {TAG}", "short": "reunification counseling", "what": "Counseling to rebuild a parent-child relationship."}


def res(k, v=True, d="2026-06-01"):
    return {"key": k, "name": f"Kids First Class {TAG}", "forText": "Parenting class", "contact": "kidsfirst.org", "verified": v, "verified_on": d}


def ros(k, **kw):
    return {"key": k, "name": f"Dana Lee {TAG}", "role": "Parenting Facilitator", "credentials": "LPC", "forText": "Facilitation", "contact": "210-555-0100", "disclosure": "None", "verified": True, "verified_on": "2026-06-02", **kw}


class TestReportMenus:
    # GET seed + auth
    def test_get_seed_and_403(self, admin):
        r = admin.post(f"{API}/admin/report-menus/reset")
        assert r.status_code == 200
        m = admin.get(f"{API}/admin/report-menus").json()
        assert m["seeded_option_keys"] == ["pf", "isc", "med", "ct", "ft", "cls", "proto"]
        assert [o["key"] for o in m["options"]] == m["seeded_option_keys"]
        assert m["resources"][0]["key"] == "hcc" and m["resources"][0]["verified"] and m["resources"][0]["verified_on"]
        assert {r["key"]: r["verified"] for r in m["roster"]} == {"brad": False, "kelly": False}
        assert m["platform"] and m["customized"] is False
        ST["seed"] = m
        pro = login("smoke139.pro@qa-smoke-sacp.com")
        assert pro.get(f"{API}/admin/report-menus").status_code == 403
        assert pro.put(f"{API}/admin/report-menus", json={"options": m["options"]}).status_code == 403
        assert pro.post(f"{API}/admin/report-menus/reset").status_code == 403
        assert requests.get(f"{API}/admin/report-menus").status_code in (401, 403)

    # PUT validation
    @pytest.mark.parametrize("case", ["res_nodate", "ros_norole", "ros_nodisc", "bad_date", "seed_removed", "dup_key", "bad_key", "opt_missing_what"])
    def test_validation_400(self, admin, case):
        m = ST["seed"]
        b = {"options": m["options"] + [opt(f"o{TAG}")], "resources": m["resources"], "roster": m["roster"]}
        if case == "res_nodate":
            b["resources"] = b["resources"] + [res(f"r{TAG}", True, "")]
        elif case == "ros_norole":
            b["roster"] = b["roster"] + [ros(f"p{TAG}", role="")]
        elif case == "ros_nodisc":
            b["roster"] = b["roster"] + [ros(f"p{TAG}", disclosure="")]
        elif case == "bad_date":
            b["resources"] = b["resources"] + [res(f"r{TAG}", True, "06/01/2026")]
        elif case == "seed_removed":
            b["options"] = [o for o in b["options"] if o["key"] != "med"]
        elif case == "dup_key":
            b["resources"] = b["resources"] + [res("pf")]
        elif case == "bad_key":
            b["options"] = b["options"] + [{**opt("Bad Key!"), "key": "Bad Key!"}]
        elif case == "opt_missing_what":
            b["options"] = b["options"] + [{**opt(f"q{TAG}"), "what": ""}]
        r = admin.put(f"{API}/admin/report-menus", json=b)
        assert r.status_code == 400, f"{case}: {r.status_code} {r.text[:200]}"
        assert r.json().get("detail")

    # PUT save v1 + draft pickup + selection on page 3 + option proposed
    def test_save_and_draft_pickup(self, admin):
        m = ST["seed"]
        body = {"options": m["options"] + [opt(f"o{TAG}")], "resources": m["resources"] + [res(f"r{TAG}")], "roster": m["roster"] + [ros(f"p{TAG}")]}
        r = admin.put(f"{API}/admin/report-menus", json=body)
        assert r.status_code == 200, r.text
        d = r.json()
        assert d["customized"] is True and d["updated_by"] == "smoke139.admin@qa-smoke-sacp.com"
        assert admin.get(f"{API}/admin/report-menus").json()["customized"] is True
        pro, pa, pb, c, _ = completed_case(API)
        ST.update(pro=pro, pa=pa, rid=c["id"])
        v = pro.get(f"{API}/cases/{c['id']}/legal-report").json()
        assert f"o{TAG}" in [o["key"] for o in v["menus"]["options"]]
        rs = {x["key"]: x for x in v["menus"]["resources"]}
        assert rs[f"r{TAG}"]["name"] == f"Kids First Class {TAG}" and rs[f"r{TAG}"]["verified_on"] == "2026-06-01"
        p = rs[f"p{TAG}"]
        assert p["name"] == f"Dana Lee {TAG} · Parenting Facilitator, LPC" and p["contact"].endswith("Relationship: None") and p["verified_on"] == "2026-06-02" and p.get("roster")
        assert "brad" not in rs and "kelly" not in rs
        act = lambda b: pro.post(f"{API}/cases/{c['id']}/legal-report/action", json=b)  # noqa: E731
        a = act({"action": "set_selections", "selections": {"resources": {f"r{TAG}": True, f"p{TAG}": True, "brad": True}, "options": {f"o{TAG}": {"view": "proposed", "note": "QA"}}}})
        assert a.status_code == 200, a.text
        v = a.json()
        assert v["selections"]["resources"].get(f"r{TAG}") is True and not v["selections"]["resources"].get("brad")
        assert v["selections"]["options"][f"o{TAG}"]["view"] == "proposed"
        p3 = v["pages"]["report"][2]
        assert f"Kids First Class {TAG}" in p3 and f"Dana Lee {TAG}" in p3, p3[:1500]
        allpages = "".join(v["pages"]["report"])
        assert f"Reunification counseling {TAG}" in allpages
        pdf = pro.get(f"{API}/cases/{c['id']}/legal-report/pdf")
        assert pdf.status_code == 200 and pdf.content[:4] == b"%PDF"

    # finalize under v1, then admin edits menus again -> finalized report keeps v1
    def test_finalized_report_freezes_menus(self, admin):
        pro, pa, rid = ST["pro"], ST["pa"], ST["rid"]
        f = finalize_lens(API, pro, rid)
        assert f["status"] == "final"
        rel = pro.post(f"{API}/joint/reports/{rid}/legal-report/release") if False else None  # noqa: F841
        rec1 = pro.get(f"{API}/joint/reports/{rid}/legal-record").json()
        pdf1 = pro.get(f"{API}/cases/{rid}/legal-report/pdf").content
        assert rec1.get("available"), rec1
        assert f"Kids First Class {TAG}" in rec1["part4"]["resources"]
        assert any(o["name"] == f"Reunification counseling {TAG}" for o in rec1["part4"]["options"])
        m = ST["seed"]
        body = {"options": m["options"] + [{**opt(f"z{TAG}"), "name": f"Other option {TAG}"}],
                "resources": m["resources"] + [{**res(f"r{TAG}"), "name": f"RENAMED {TAG}"}], "roster": m["roster"]}
        assert admin.put(f"{API}/admin/report-menus", json=body).status_code == 200
        rec2 = pro.get(f"{API}/joint/reports/{rid}/legal-record").json()
        pdf2 = pro.get(f"{API}/cases/{rid}/legal-report/pdf").content
        assert rec2["part4"] == rec1["part4"]
        assert hashlib.sha256(pdf1).hexdigest() == hashlib.sha256(pdf2).hexdigest()
        v = pro.get(f"{API}/cases/{rid}/legal-report").json()
        assert f"o{TAG}" in [o["key"] for o in v["menus"]["options"]] and f"z{TAG}" not in [o["key"] for o in v["menus"]["options"]]
        assert f"Kids First Class {TAG}" in "".join(v["pages"]["report"])

    # reset returns the seed
    def test_reset(self, admin):
        r = admin.post(f"{API}/admin/report-menus/reset")
        assert r.status_code == 200
        d = r.json()
        assert d["customized"] is False and len(d["options"]) == 7 and [x["key"] for x in d["resources"]] == ["hcc"] and len(d["roster"]) == 2
        assert admin.get(f"{API}/admin/report-menus").json()["customized"] is False

    # edge: an admin who removes every resource should not get the seed back silently
    def test_empty_resources_not_resurrected(self, admin):
        m = ST["seed"]
        r = admin.put(f"{API}/admin/report-menus", json={"options": m["options"], "resources": [], "roster": []})
        assert r.status_code == 200
        pro, _pa, _pb, c, _ = completed_case(API)
        v = pro.get(f"{API}/cases/{c['id']}/legal-report").json()
        admin.post(f"{API}/admin/report-menus/reset")
        assert [x["key"] for x in v["menus"]["resources"]] == [], f"seed resources resurrected: {[x['key'] for x in v['menus']['resources']]}"
