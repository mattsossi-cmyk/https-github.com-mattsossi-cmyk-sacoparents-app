"""Safety alerts go first: surveys wait while an alert sends or after a 429; alerts retry harder on 429."""
import asyncio
import os
import sys
from unittest import mock

import httpx
import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from dotenv import load_dotenv  # noqa: E402

load_dotenv(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".env"))

import email_service  # noqa: E402
import survey_routes  # noqa: E402


def _resp(code):
    return httpx.Response(code, json={}, request=httpx.Request("POST", "https://integrations.emergentagent.com"))


@pytest.fixture(autouse=True)
def _reset():
    email_service._quiet_until = 0.0
    with mock.patch.object(email_service.time, "sleep"):
        yield
    email_service._quiet_until = 0.0


def test_alert_retries_through_429_and_pauses_surveys():
    calls = [_resp(429), _resp(429), _resp(202)]
    with mock.patch.object(email_service.httpx, "post", side_effect=calls) as post:
        email_service.send_safety_test_alert(to_email="owner@realmail.org", link_url="https://sacoparentsapp.online/admin/safety")
    assert post.call_count == 3
    assert email_service.low_priority_paused()


def test_survey_429_raises_rate_limited_and_pauses():
    with mock.patch.object(email_service.httpx, "post", side_effect=[_resp(429), _resp(429)]):
        with pytest.raises(email_service.EmailRateLimited):
            email_service.send_post_event_survey(to_email="p@realmail.org", link_url="https://sacoparentsapp.online/s/x")
    assert email_service.low_priority_paused()


class _Cursor:
    def __init__(self, docs):
        self.docs = docs

    def limit(self, _n):
        return self

    def __aiter__(self):
        self._it = iter(self.docs)
        return self

    async def __anext__(self):
        try:
            return next(self._it)
        except StopIteration:
            raise StopAsyncIteration


def _db(docs):
    coll = mock.MagicMock()
    coll.find.return_value = _Cursor(docs)
    coll.update_one = mock.AsyncMock()
    return mock.MagicMock(post_event_surveys=coll)


def test_survey_sweep_waits_while_paused():
    email_service.hold_low_priority(60)
    send = mock.MagicMock()
    with mock.patch.object(email_service, "send_post_event_survey", send):
        asyncio.run(survey_routes._send_due_surveys(_db([{"email": "a@realmail.org", "token": "t1"}])))
    send.assert_not_called()


def test_survey_sweep_stops_after_rate_limit():
    send = mock.MagicMock(side_effect=email_service.EmailRateLimited("x"))
    docs = [{"email": f"{i}@realmail.org", "token": f"t{i}"} for i in range(3)]
    with mock.patch.object(survey_routes, "SURVEY_SEND_GAP_SECONDS", 0), \
            mock.patch.object(email_service, "send_post_event_survey", send):
        asyncio.run(survey_routes._send_due_surveys(_db(docs)))
    assert send.call_count == 1
