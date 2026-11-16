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
