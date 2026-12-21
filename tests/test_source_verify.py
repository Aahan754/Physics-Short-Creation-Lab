import pytest

from studio import source_verify


def _public_dns(*args, **kwargs):
    return [(2, 1, 6, "", ("93.184.216.34", 443))]


def test_rejects_non_https_and_unapproved_hosts(monkeypatch):
    monkeypatch.setattr(source_verify.socket, "getaddrinfo", _public_dns)
    with pytest.raises(ValueError, match="not HTTPS"):
        source_verify._validate_public_https("http://openstax.org/chapter")
    with pytest.raises(ValueError, match="not HTTPS"):
        source_verify._validate_public_https("https://example.com/article")


def test_redirect_is_validated_before_following(monkeypatch):
    monkeypatch.setattr(source_verify.socket, "getaddrinfo", _public_dns)
    calls = []

    class Redirect:
        status_code = 302
        headers = {"Location": "https://attacker.example/steal"}
        def close(self):
            pass

    def fake_get(url, **kwargs):
        calls.append(url)
        return Redirect()

    monkeypatch.setattr(source_verify.requests, "get", fake_get)
    with pytest.raises(ValueError, match="not HTTPS"):
        source_verify._get_checked("https://openstax.org/start")
    assert calls == ["https://openstax.org/start"]


def test_follows_same_allowlisted_host_redirect(monkeypatch):
    monkeypatch.setattr(source_verify.socket, "getaddrinfo", _public_dns)
    calls = []

    class Redirect:
        status_code = 301
        headers = {"Location": "/final"}
        def close(self):
            pass

    class Page:
        status_code = 200
        headers = {"content-type": "text/html; charset=utf-8"}
        text = "<html><body>" + ("Verified physics source text. " * 30) + "</body></html>"
        def raise_for_status(self):
            pass

    def fake_get(url, **kwargs):
        calls.append((url, kwargs["allow_redirects"]))
        return Redirect() if len(calls) == 1 else Page()

    monkeypatch.setattr(source_verify.requests, "get", fake_get)
    response, final_url = source_verify._get_checked("https://openstax.org/start")
    assert final_url == "https://openstax.org/final"
    assert response.status_code == 200
    assert calls == [
        ("https://openstax.org/start", False),
        ("https://openstax.org/final", False),
    ]


def test_retrieval_requires_two_independent_hosts(monkeypatch):
    monkeypatch.setattr(source_verify.socket, "getaddrinfo", _public_dns)

    class Page:
        status_code = 200
        headers = {"content-type": "text/html"}
        text = "<html><body>" + ("Readable source content. " * 30) + "</body></html>"
        def raise_for_status(self):
            pass

    monkeypatch.setattr(source_verify.requests, "get", lambda *a, **k: Page())
    with pytest.raises(RuntimeError, match="fewer than two independently"):
        source_verify.retrieve_sources([
            "https://openstax.org/one",
            "https://openstax.org/two",
        ])
    result = source_verify.retrieve_sources([
        "https://openstax.org/one",
        "https://phys.libretexts.org/two",
    ])
    assert len(result["sources"]) == 2
