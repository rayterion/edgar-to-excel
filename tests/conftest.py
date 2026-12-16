import httpx
import pytest

import coletar


def on_the_network(request) -> bool:
    return request.node.get_closest_marker("network") is not None


@pytest.fixture(autouse=True)
def block_network(request, monkeypatch):
    """Only tests marked 'network' may open a real connection."""
    if on_the_network(request):
        return

    def refuse(transport, outgoing):
        raise RuntimeError(f"This test is offline but tried to reach {outgoing.url}")

    monkeypatch.setattr(httpx.HTTPTransport, "handle_request", refuse)


@pytest.fixture(autouse=True)
def no_pause(request, monkeypatch):
    """Offline tests do not need the pause that keeps us polite with the SEC."""
    if not on_the_network(request):
        monkeypatch.setattr(coletar, "PAUSE_SECONDS", 0)
