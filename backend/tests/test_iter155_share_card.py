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
