import sys

from dotenv import load_dotenv

sys.path.insert(0, "/app/backend")
load_dotenv("/app/backend/.env")
from account_export import clean  # noqa: E402


def test_safety_keys_and_rows_left_out():
    rows = [
        {"source": "safety", "group": "Dimension 1 \u00b7 Safety (Level 4)", "text": "x"},
        {"source": "comm", "text": "keep me"},
        {"assessment": "safety", "steps": []},
        {"assessment": "comm", "steps": [{"step_id": "safety_review_plan"}, {"step_id": "biff", "category": "safety"},
                                         {"step_id": "keep"}]},
        {"label": "Mediation safety pathway from Sam", "files": []},
        {"label": "Report", "files": [{"name": "sacoparents-safety-assessment-level-4.pdf"}]},
        {"event": "on", "source": "safety_screen"},
        {"snapshot": {"safety": {"level": 3}, "dimensions": {"a": 1}}, "safety_flag": False, "safety_level_at_generation": 2},
    ]
    out = clean(rows)
    assert out == [
        {"source": "comm", "text": "keep me"},
        {"assessment": "comm", "steps": [{"step_id": "keep"}]},
        {"snapshot": {"dimensions": {"a": 1}}},
    ]


def test_parenting_content_kept():
    row = {"sections": [{"name": "Safety & Supervision", "rating": "good"}], "note": "emotional safety first"}
    assert clean([row]) == [row]
