import gzip

import httpx
from fastapi.testclient import TestClient
from app.main import app, resolve_upstream

client = TestClient(app)


def test_prefix_boundary_and_traversal():
    assert resolve_upstream("/auth/oauth/url")
    assert resolve_upstream("/authx") is None
    assert resolve_upstream("/auth/../calendar") is None


def test_encoded_traversal_404():
    assert client.get("/auth/%2e%2e/x").status_code == 404


def test_upstream_down_502(monkeypatch):
    async def boom(self, *a, **k):
        raise httpx.ConnectError("x")
    monkeypatch.setattr(httpx.AsyncClient, "request", boom)
    assert client.get("/auth/x").status_code == 502


def test_timeout_504_and_header_filtering(monkeypatch):
    async def slow(self, *a, **k):
        raise httpx.ReadTimeout("x")
    monkeypatch.setattr(httpx.AsyncClient, "request", slow)
    assert client.get("/auth/x").status_code == 504

    async def ok(self, method, url, headers, content, params):
        assert "host" not in {k.lower() for k in headers}
        r = httpx.Response(200, content=gzip.compress(b"hi"), headers=[("content-encoding", "gzip"), ("set-cookie", "a=1"), ("set-cookie", "b=2")])
        return r
    monkeypatch.setattr(httpx.AsyncClient, "request", ok)
    r = client.get("/auth/x")
    assert "content-encoding" not in r.headers and r.content == b"hi"
    assert r.headers.get_list("set-cookie") == ["a=1", "b=2"]
