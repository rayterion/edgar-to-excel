import json
from pathlib import Path

import httpx
import pytest

import coletar

FIXTURES = Path(__file__).parent / "fixtures"


def load_fixture(name):
    return json.loads((FIXTURES / name).read_text())


@pytest.fixture(autouse=True)
def no_pause(monkeypatch):
    """Tests never hit the network, so they do not need the rate-limit pause."""
    monkeypatch.setattr(coletar, "PAUSE_SECONDS", 0)


def fake_client(routes, requests_seen=None):
    """An httpx.Client that answers from a {url: (status, fixture name)} dict."""
    def answer(request):
        if requests_seen is not None:
            requests_seen.append(request)
        status, fixture = routes.get(str(request.url), (404, None))
        body = load_fixture(fixture) if fixture else {}
        return httpx.Response(status, json=body)

    return httpx.Client(transport=httpx.MockTransport(answer),
                        headers={"User-Agent": "Test Agent test@example.org"})
