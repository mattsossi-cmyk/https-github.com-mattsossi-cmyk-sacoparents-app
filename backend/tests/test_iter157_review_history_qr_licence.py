"""Iter157: parent statement review/corrections, menu change history + restore, roster licence checks, QR share code (edge cases beyond iter153/155)."""
import io
import os
import subprocess
import sys
import uuid
from datetime import date, datetime, timedelta, timezone

import pymongo
import pytest
import requests
from PIL import Image

API = os.environ["REACT_APP_BACKEND_URL"].rstrip("/") + "/api"
from casekit import completed_case, finalize_lens, new_case, CaseSpec, new_user  # noqa: E402


def _act(pro, rid, body):
    return pro.post(f"{API}/cases/{rid}/legal-report/action", json=body)


def _login(email, pw="testpass123"):
    s = requests.Session()
    r = s.post(f"{API}/auth/login", json={"email": email, "password": pw})
    if r.status_code != 200:
        pytest.skip(f"login failed for {email}: {r.status_code}")
    return s


# ---------- Statement review (parent side + professional side) ----------
class TestStatementReview:
    def test_not_available_before_builder(self):
        pro, pa, pb, d, _ = completed_case(API)
        r = pa.get(f"{API}/joint/reports/{d['id']}/my-statement")
        assert r.status_code == 200 and r.json()["available"] is False and r.json()["role"] == "a"
        # correction before builder -> 404
        assert pa.post(f"{API}/joint/reports/{d['id']}/my-statement/correction", json={"key": "needs_most", "note": "please fix this item"}).status_code == 404

    def test_full_flow_edge_cases(self):
        pro, pa, pb, d, _ = completed_case(API)
        rid = d["id"]
        assert pro.get(f"{API}/cases/{rid}/legal-report").status_code == 200
        a = pa.get(f"{API}/joint/reports/{rid}/my-statement").json()
        b = pb.get(f"{API}/joint/reports/{rid}/my-statement").json()
        assert a["available"] and a["role"] == "a" and a["can_request"] is True
        assert b["role"] == "b"
        for it in a["items"]:
            assert set(["key", "question", "answer", "missing"]) <= set(it)
        a_ans = {i["key"]: i["answer"] for i in a["items"]}
        b_ans = {i["key"]: i["answer"] for i in b["items"]}
        assert any(a_ans[k] and "alpha" in a_ans[k] for k in a_ans), a_ans
        assert all(not v or "alpha" not in v for v in b_ans.values()), "parent B sees parent A's answers"
        # judge / pro forbidden
        judge = _login("smoke139.judge@qa-smoke-sacp.com")
        assert judge.get(f"{API}/joint/reports/{rid}/my-statement").status_code in (403, 404)
        assert pro.get(f"{API}/joint/reports/{rid}/my-statement").status_code == 403
        key = a["items"][0]["key"]
        url = f"{API}/joint/reports/{rid}/my-statement/correction"
        assert pa.post(url, json={"key": key, "note": "two words"}).status_code == 400
        assert pa.post(url, json={"key": "no_such_key", "note": "please fix this thing"}).status_code == 400
        r = pa.post(url, json={"key": key, "note": "I said weekly not daily."})
        assert r.status_code == 200 and r.json()["corrections"][0]["status"] == "open"
        assert pa.post(url, json={"key": key, "note": "again for the same item"}).status_code == 409
        assert pb.get(f"{API}/joint/reports/{rid}/my-statement").json()["corrections"] == []
        v = pro.get(f"{API}/cases/{rid}/legal-report").json()
        c = v["corrections"][0]
        assert c["parent"] == "Parent A" and c["status"] == "open" and c["topic"] and c["note"].startswith("I said")
        assert any(p.startswith("Parent correction requests: 1 open") for p in v["problems"])
        # finalize refused while open (walk everything else first)
        with pytest.raises(AssertionError):
            finalize_lens(API, pro, rid, "QA Iter157")
        cid = c["id"]
        assert _act(pro, rid, {"action": "resolve_correction", "correction_id": cid, "resolution": "maybe", "note": "this is a note"}).status_code == 400
        assert _act(pro, rid, {"action": "resolve_correction", "correction_id": cid, "resolution": "declined", "note": "no"}).status_code == 400
        assert _act(pro, rid, {"action": "resolve_correction", "correction_id": "deadbeef", "resolution": "declined", "note": "this is a note"}).status_code == 404
        r = _act(pro, rid, {"action": "resolve_correction", "correction_id": cid, "resolution": "declined", "note": "Your statement already says weekly."})
        assert r.status_code == 200
        v = pro.get(f"{API}/cases/{rid}/legal-report").json()
        assert v["corrections"][0]["status"] == "declined" and not any("correction requests" in p for p in v["problems"])
        # resolving twice -> 404
        assert _act(pro, rid, {"action": "resolve_correction", "correction_id": cid, "resolution": "applied", "note": "this is a note"}).status_code == 404
        mine = pa.get(f"{API}/joint/reports/{rid}/my-statement").json()
        assert mine["corrections"][0]["resolution_note"] == "Your statement already says weekly."
        # same item again after resolution is allowed (only one OPEN per item)
        r2 = pb.post(url, json={"key": b["items"][0]["key"], "note": "B wants a change too"})
        assert r2.status_code == 200 and len(r2.json()["corrections"]) == 1 and r2.json()["corrections"][0]["parent"] == "Parent B"
        cid_b = pro.get(f"{API}/cases/{rid}/legal-report").json()["corrections"][-1]["id"]
        assert _act(pro, rid, {"action": "resolve_correction", "correction_id": cid_b, "resolution": "applied", "note": "Updated the summary line."}).status_code == 200
        finalize_lens(API, pro, rid, "QA Iter157")
        assert pa.post(url, json={"key": key, "note": "too late now please"}).status_code == 409
        assert pa.get(f"{API}/joint/reports/{rid}/my-statement").json()["can_request"] is False
        # A still sees only own corrections
        assert all(c["parent"] == "Parent A" for c in pa.get(f"{API}/joint/reports/{rid}/my-statement").json()["corrections"])


# ---------- Menu history / restore / licence ----------
@pytest.fixture(scope="module")
def admin():
    return _login("smoke139.admin@qa-smoke-sacp.com")


class TestMenusHistoryLicence:
    def test_non_admin_forbidden(self):
        pro = _login("smoke139.pro@qa-smoke-sacp.com")
        assert pro.get(f"{API}/admin/report-menus/history").status_code == 403
        assert pro.post(f"{API}/admin/report-menus/restore/x").status_code == 403

    def test_history_save_restore_reset_licence(self, admin):
        base = admin.get(f"{API}/admin/report-menus").json()
        assert "credential_alerts" in base
        tag = uuid.uuid4().hex[:5]
        today = datetime.now(timezone.utc).date()
        gone, soon, far = (today - timedelta(days=3)).isoformat(), (today + timedelta(days=45)).isoformat(), (today + timedelta(days=200)).isoformat()
        ro = lambda k, n, exp: {"key": k, "name": n, "role": "Mediator", "disclosure": "None", "verified": True, "verified_on": "2026-01-01", "license_url": "https://www.tdlr.texas.gov/", "license_expires": exp}  # noqa: E731
        v1 = {"options": base["options"], "resources": base["resources"], "roster": base["roster"] + [ro(f"ex{tag}", f"TEST_Exp {tag}", gone), ro(f"so{tag}", f"TEST_Soon {tag}", soon), ro(f"fa{tag}", f"TEST_Far {tag}", far)]}
        try:
            bad1 = {**v1, "roster": v1["roster"] + [{"key": "bad1", "name": "Bad", "license_url": "ftp://x"}]}
            bad2 = {**v1, "roster": v1["roster"] + [{"key": "bad2", "name": "Bad", "license_expires": "11/20/2026"}]}
            assert admin.put(f"{API}/admin/report-menus", json=bad1).status_code == 400
            assert admin.put(f"{API}/admin/report-menus", json=bad2).status_code == 400
            s1 = admin.put(f"{API}/admin/report-menus", json=v1)
            assert s1.status_code == 200, s1.text
            al = {a["key"]: a for a in s1.json()["credential_alerts"]}
            assert al[f"ex{tag}"]["status"] == "expired" and al[f"so{tag}"]["status"] == "expiring" and f"fa{tag}" not in al
            assert admin.get(f"{API}/admin/report-menus").json()["credential_alerts"] == s1.json()["credential_alerts"]
            h = admin.get(f"{API}/admin/report-menus/history").json()
            top = h[0]
            assert top["kind"] == "save" and top["changed"] == ["roster"] and top["saved_by"] == "smoke139.admin@qa-smoke-sacp.com"
            assert top["counts"]["roster"] == len(v1["roster"])
            assert h == sorted(h, key=lambda x: x["saved_at"], reverse=True)
            v1_id = top["id"]
            pro, _pa, _pb, d, _ = completed_case(API)
            names = [r["name"] for r in pro.get(f"{API}/cases/{d['id']}/legal-report").json()["menus"]["resources"]]
            assert not any(f"TEST_Exp {tag}" in n for n in names)
            assert any(f"TEST_Soon {tag}" in n for n in names) and any(f"TEST_Far {tag}" in n for n in names)
            v2 = {**v1, "resources": v1["resources"] + [{"key": f"r{tag}", "name": f"TEST_Res {tag}", "verified": True, "verified_on": "2026-06-01"}]}
            assert admin.put(f"{API}/admin/report-menus", json=v2).status_code == 200
            assert admin.get(f"{API}/admin/report-menus/history").json()[0]["changed"] == ["resources"]
            rest = admin.post(f"{API}/admin/report-menus/restore/{v1_id}")
            assert rest.status_code == 200
            cur = admin.get(f"{API}/admin/report-menus").json()
            assert cur["roster"] == s1.json()["roster"] and cur["resources"] == s1.json()["resources"] and cur["customized"] is True
            h2 = admin.get(f"{API}/admin/report-menus/history").json()[0]
            assert h2["kind"] == "restore" and h2["restored_from"] == v1_id
            assert admin.post(f"{API}/admin/report-menus/restore/nope404").status_code == 404
        finally:
            r = admin.post(f"{API}/admin/report-menus/reset")
            assert r.status_code == 200 and r.json()["customized"] is False
            assert admin.get(f"{API}/admin/report-menus/history").json()[0]["kind"] == "reset"


# ---------- QR share code ----------
class TestQR:
    def test_qr_png(self):
        r = requests.get(f"{API}/share/sacoparents/qr.png")
        assert r.status_code == 200 and r.headers["content-type"] == "image/png"
        assert Image.open(io.BytesIO(r.content)).size == (600, 600)
        open("/tmp/qr.png", "wb").write(r.content)

    def test_card_png_has_qr_block(self):
        r = requests.get(f"{API}/share/sacoparents/card.png")
        im = Image.open(io.BytesIO(r.content)).convert("RGB")
        assert im.size == (1200, 630)
        im.crop((110, 340, 350, 580)).save("/tmp/card_qr.png")
        assert im.getpixel((230, 344)) == (255, 255, 255)  # white QR panel bottom-left

    def test_handout_and_logo(self):
        r = requests.get(f"{API}/share/sacoparents/handout")
        assert r.status_code == 200 and "text/html" in r.headers["content-type"]
        assert 'data-testid="handout-qr"' in r.text and 'data-testid="handout-print"' in r.text and "sacoparentsapp.online" in r.text
        lg = requests.get(f"{API}/share/sacoparents/logo.png")
        assert lg.status_code == 200 and lg.headers["content-type"] == "image/png" and len(lg.content) > 1000

    def test_qr_decodes(self):
        if not os.path.isdir("/tmp/qrdec"):
            pytest.skip("no QR decoder")
        code = "import sys;sys.path.insert(0,'/tmp/qrdec');import cv2;d=cv2.QRCodeDetector();print([d.detectAndDecode(cv2.imread(p))[0] for p in ('/tmp/qr.png','/tmp/card_qr.png')])"
        out = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, timeout=60)
        assert out.returncode == 0, out.stderr[-500:]
        assert out.stdout.strip() == "['https://sacoparentsapp.online', 'https://sacoparentsapp.online']", out.stdout
