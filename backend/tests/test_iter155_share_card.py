"""Public share card for the SA CoParents app: landing page with Open Graph tags + 1200x630 PNG."""
import io
import os

import requests
from PIL import Image

API = os.environ["REACT_APP_BACKEND_URL"].rstrip("/") + "/api"


def test_share_page_has_open_graph_card():
    r = requests.get(f"{API}/share/sacoparents")
    assert r.status_code == 200 and r.headers["content-type"].startswith("text/html")
    h = r.text
    assert 'property="og:title" content="SA CoParents — Begin with reflection. Build alignment. Create better agreements."' in h
    assert 'property="og:image" content="' in h and "/api/share/sacoparents/card.png" in h
    assert 'name="twitter:card" content="summary_large_image"' in h
    assert 'url=https://sacoparentsapp.online' in h and 'data-testid="share-page-link"' in h


def test_share_card_png_is_1200x630():
    r = requests.get(f"{API}/share/sacoparents/card.png")
    assert r.status_code == 200 and r.headers["content-type"] == "image/png"
    assert Image.open(io.BytesIO(r.content)).size == (1200, 630)


def test_admin_report_menus_roundtrip_and_builder_pickup():
    """Admin edits the menus; a draft report's builder shows the new option/resource/roster entry; reset restores the seed."""
    import uuid
    from casekit import completed_case, new_user
    admin = new_user(API, "professional", "Menus Admin")
    import pymongo, os
    cli = pymongo.MongoClient(os.environ["MONGO_URL"]); db = cli[os.environ["DB_NAME"]]
    me = admin.get(f"{API}/auth/me").json()
    db.users.update_one({"_id": me["id"]}, {"$set": {"role": "admin", "approved": True}}) or db.users.update_one({"id": me["id"]}, {"$set": {"role": "admin", "approved": True}})
    cur = admin.get(f"{API}/admin/report-menus")
    assert cur.status_code == 200, cur.text
    m = cur.json()
    assert [o["key"] for o in m["options"]][:7] == m["seeded_option_keys"] and m["platform"]
    tag = uuid.uuid4().hex[:5]
    body = {"options": m["options"] + [{"key": f"opt{tag}", "name": f"Reunification counseling {tag}", "short": "reunification counseling", "what": "Counseling to rebuild a parent-child relationship."}],
            "resources": m["resources"] + [{"key": f"res{tag}", "name": f"Kids First Class {tag}", "forText": "Parenting class", "contact": "kidsfirst.org", "verified": True, "verified_on": "2026-06-01"}],
            "roster": m["roster"] + [{"key": f"ros{tag}", "name": f"Dana Lee {tag}", "role": "Parenting Facilitator", "credentials": "LPC", "forText": "Facilitation", "contact": "210-555-0100", "disclosure": "None", "verified": True, "verified_on": "2026-06-02"}]}
    # validation: verified without date / verified roster without disclosure / seeded option removed
    bad = {**body, "resources": body["resources"] + [{"key": "nodate", "name": "X", "verified": True}]}
    assert admin.put(f"{API}/admin/report-menus", json=bad).status_code == 400
    bad = {**body, "roster": body["roster"] + [{"key": "nodisc", "name": "Y", "role": "Z", "verified": True, "verified_on": "2026-01-01"}]}
    assert admin.put(f"{API}/admin/report-menus", json=bad).status_code == 400
    assert admin.put(f"{API}/admin/report-menus", json={**body, "options": body["options"][1:]}).status_code == 400
    saved = admin.put(f"{API}/admin/report-menus", json=body)
    assert saved.status_code == 200, saved.text
    assert saved.json()["customized"] is True
    try:
        pro, _pa, _pb, d, _ = completed_case(API)
        v = pro.get(f"{API}/cases/{d['id']}/legal-report").json()
        assert any(o["key"] == f"opt{tag}" for o in v["menus"]["options"])
        names = {r["name"] for r in v["menus"]["resources"]}
        assert f"Kids First Class {tag}" in names and any(n.startswith(f"Dana Lee {tag} · Parenting Facilitator, LPC") for n in names)
        assert all(r.get("verified_on") for r in v["menus"]["resources"])
        # non-admin is refused
        assert pro.get(f"{API}/admin/report-menus").status_code == 403
    finally:
        r = admin.post(f"{API}/admin/report-menus/reset")
        assert r.status_code == 200 and r.json()["customized"] is False and len(r.json()["options"]) == 7


def test_share_qr_and_handout():
    r = requests.get(f"{API}/share/sacoparents/qr.png")
    assert r.status_code == 200 and r.headers["content-type"] == "image/png" and Image.open(io.BytesIO(r.content)).size == (600, 600)
    h = requests.get(f"{API}/share/sacoparents/handout")
    assert h.status_code == 200 and 'data-testid="handout-qr"' in h.text and "sacoparentsapp.online" in h.text and 'data-testid="handout-print"' in h.text
    try:
        import cv2, numpy as np
        arr = cv2.imdecode(np.frombuffer(r.content, np.uint8), cv2.IMREAD_COLOR)
        val, *_ = cv2.QRCodeDetector().detectAndDecode(arr)
        assert val == "https://sacoparentsapp.online", val
    except ImportError:
        pass


def test_menu_history_restore_and_licence_expiry():
    """Every save lands in the history with who/when/what changed; restore brings an earlier version back; expired licences hide a roster professional."""
    from casekit import completed_case, new_user
    import pymongo, uuid
    admin = new_user(API, "professional", "History Admin")
    db = pymongo.MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]
    me = admin.get(f"{API}/auth/me").json()
    db.users.update_one({"_id": me["id"]}, {"$set": {"role": "admin", "approved": True}}) or db.users.update_one({"id": me["id"]}, {"$set": {"role": "admin", "approved": True}})
    base = admin.get(f"{API}/admin/report-menus").json()
    tag = uuid.uuid4().hex[:5]
    from datetime import date, timedelta
    soon, gone = (date.today() + timedelta(days=30)).isoformat(), (date.today() - timedelta(days=30)).isoformat()
    try:
        v1 = {"options": base["options"], "resources": base["resources"], "roster": base["roster"] + [{"key": f"exp{tag}", "name": f"Expired Pro {tag}", "role": "Mediator", "disclosure": "None", "verified": True, "verified_on": "2026-01-01", "license_url": "https://www.tdlr.texas.gov/", "license_expires": gone},
                                                                                           {"key": f"soon{tag}", "name": f"Soon Pro {tag}", "role": "Mediator", "disclosure": "None", "verified": True, "verified_on": "2026-01-01", "license_url": "https://www.tdlr.texas.gov/", "license_expires": soon}]}
        bad = {**v1, "roster": v1["roster"] + [{"key": "badurl", "name": "Bad", "license_url": "ftp://x"}]}
        assert admin.put(f"{API}/admin/report-menus", json=bad).status_code == 400
        s1 = admin.put(f"{API}/admin/report-menus", json=v1)
        assert s1.status_code == 200, s1.text
        alerts = {a["key"]: a for a in s1.json()["credential_alerts"]}
        assert alerts[f"exp{tag}"]["status"] == "expired" and alerts[f"soon{tag}"]["status"] == "expiring"
        pro, _pa, _pb, d, _ = completed_case(API)
        names = {r["name"] for r in pro.get(f"{API}/cases/{d['id']}/legal-report").json()["menus"]["resources"]}
        assert not any(n.startswith(f"Expired Pro {tag}") for n in names), "expired licence must hide the professional"
        assert any(n.startswith(f"Soon Pro {tag}") for n in names)
        v2 = {**v1, "resources": v1["resources"] + [{"key": f"r{tag}", "name": f"Second Save {tag}", "verified": True, "verified_on": "2026-06-01"}]}
        assert admin.put(f"{API}/admin/report-menus", json=v2).status_code == 200
        hist = admin.get(f"{API}/admin/report-menus/history").json()
        assert hist[0]["kind"] == "save" and "resources" in hist[0]["changed"] and hist[0]["saved_by"] == me["email"]
        first = next(h for h in hist if h["counts"]["resources"] == len(v1["resources"]) and h["kind"] == "save")
        rest = admin.post(f"{API}/admin/report-menus/restore/{first['id']}")
        assert rest.status_code == 200 and not any(r["key"] == f"r{tag}" for r in rest.json()["resources"])
        assert admin.get(f"{API}/admin/report-menus/history").json()[0]["kind"] == "restore"
        assert admin.post(f"{API}/admin/report-menus/restore/nope").status_code == 404
    finally:
        assert admin.post(f"{API}/admin/report-menus/reset").status_code == 200
