from datetime import date

import pytest
import requests

from airq.client import RATE_LIMIT_WAIT, ApiError, fetch
from airq.config import AIR_QUALITY, City

CITIES = [City("a", 31.0, 74.0), City("b", 32.0, 73.0)]
DAY = date(2025, 11, 1)


class Response:
    def __init__(self, status, body=None):
        self.status_code, self.body, self.text = status, body, str(body)
        self.ok = status < 400

    def json(self):
        return self.body


class Session:
    def __init__(self, *replies):
        self.replies, self.calls = list(replies), []

    def get(self, url, params, timeout):
        self.calls.append(params)
        reply = self.replies.pop(0)
        if isinstance(reply, Exception):
            raise reply
        return reply


def run(session, **kwargs):
    waits = []
    return fetch(
        AIR_QUALITY, CITIES, DAY, DAY, session=session, sleep=waits.append, **kwargs
    ), waits


def test_all_cities_go_in_one_request():
    session = Session(Response(200, [{}, {}]))
    run(session)
    assert len(session.calls) == 1
    assert session.calls[0]["latitude"] == "31.0,32.0"


def test_retries_then_succeeds():
    session = Session(
        requests.ConnectionError(), Response(503), Response(429), Response(200, [{}, {}])
    )
    result, waits = run(session)
    assert result == [{}, {}]
    assert waits == [2, 4, RATE_LIMIT_WAIT]


def test_bad_request_is_not_retried():
    session = Session(Response(400, "bad variable"))
    with pytest.raises(ApiError, match="bad variable"):
        run(session)
    assert len(session.calls) == 1


def test_gives_up_after_the_last_attempt():
    with pytest.raises(ApiError, match="gave up after 2"):
        run(Session(Response(500), Response(500)), attempts=2)


def test_wrong_number_of_cities_is_an_error():
    with pytest.raises(ApiError, match="asked for 2"):
        run(Session(Response(200, {})))
