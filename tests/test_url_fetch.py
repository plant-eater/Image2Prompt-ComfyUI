import email.message
import io
import socket
import urllib.error

import pytest
from fakes import png_bytes

from image2prompt.errors import Image2PromptError
from image2prompt.url_fetch import MAX_BYTES, default_resolve, fetch_image, is_blocked_ip, validate_url

PUBLIC = lambda host, port: ["93.184.216.34"]  # noqa: E731


class Body(io.BytesIO):
    def __init__(self, data, headers=None):
        super().__init__(data)
        self.headers = email.message.Message()
        for k, v in (headers or {}).items():
            self.headers[k] = v


def redirect(url, location, code=302):
    headers = email.message.Message()
    headers["Location"] = location
    return urllib.error.HTTPError(url, code, "redirect", headers, None)


def code_of(fn):
    with pytest.raises(Image2PromptError) as e:
        fn()
    return e.value.code


@pytest.mark.parametrize("ip", ["127.0.0.1", "10.1.2.3", "192.168.0.1", "172.16.5.5", "169.254.169.254", "100.64.0.1",
                                "0.0.0.0", "::1", "fe80::1", "fe80::1%eth0", "fc00::1", "::ffff:127.0.0.1", "224.0.0.1"])
def test_blocked_ips(ip):
    assert is_blocked_ip(ip)


@pytest.mark.parametrize("ip", ["93.184.216.34", "8.8.8.8", "2606:4700:4700::1111"])
def test_public_ips(ip):
    assert not is_blocked_ip(ip)


@pytest.mark.parametrize("url", ["", "ftp://x/a.png", "file:///etc/passwd", "https://user:pw@example.com/a.png", "https:///a.png", "x" * 3000], ids=range(6))
def test_invalid_urls(url):
    assert code_of(lambda: validate_url(url)) == "url_invalid"


def test_loads_png_and_follows_redirect():
    calls = []

    def open_url(url, timeout):
        calls.append(url)
        if len(calls) == 1:
            raise redirect(url, "/real.png")
        return Body(png_bytes())

    data, mime = fetch_image("https://example.com/a.png", resolve=PUBLIC, open_url=open_url)
    assert mime == "image/png" and data.startswith(b"\x89PNG")
    assert calls == ["https://example.com/a.png", "https://example.com/real.png"]


def test_redirect_to_private_address_is_blocked():
    def open_url(url, timeout):
        raise redirect(url, "http://169.254.169.254/latest/meta-data")

    assert code_of(lambda: fetch_image("https://example.com/a.png", resolve=PUBLIC, open_url=open_url)) == "url_blocked"


def test_hostname_resolving_to_private_ip_is_blocked():
    assert code_of(lambda: fetch_image("https://evil.example/a.png", resolve=lambda h, p: ["93.184.216.34", "10.0.0.5"],
                                       open_url=lambda u, t: Body(png_bytes()))) == "url_blocked"
    assert code_of(lambda: fetch_image("http://localhost:8188/view", open_url=lambda u, t: Body(b""))) == "url_blocked"


def test_too_many_redirects():
    def open_url(url, timeout):
        raise redirect(url, url + "x")

    assert code_of(lambda: fetch_image("https://example.com/a", resolve=PUBLIC, open_url=open_url)) == "url_redirects"


def test_http_error_not_image_and_size_limit():
    def http404(url, timeout):
        raise urllib.error.HTTPError(url, 404, "nf", email.message.Message(), None)

    assert code_of(lambda: fetch_image("https://example.com/a", resolve=PUBLIC, open_url=http404)) == "url_http"
    assert code_of(lambda: fetch_image("https://example.com/a", resolve=PUBLIC, open_url=lambda u, t: Body(b"<html>"))) == "url_not_image"
    big = lambda u, t: Body(b"\x89PNG\r\n\x1a\n" + b"0" * (MAX_BYTES + 1))  # noqa: E731
    assert code_of(lambda: fetch_image("https://example.com/a", resolve=PUBLIC, open_url=big)) == "too_large"
    declared = lambda u, t: Body(png_bytes(), {"Content-Length": str(MAX_BYTES + 1)})  # noqa: E731
    assert code_of(lambda: fetch_image("https://example.com/a", resolve=PUBLIC, open_url=declared)) == "too_large"


def test_timeout():
    def slow(url, timeout):
        raise urllib.error.URLError(TimeoutError("timed out"))

    assert code_of(lambda: fetch_image("https://example.com/a", resolve=PUBLIC, open_url=slow)) == "url_timeout"


@pytest.mark.parametrize("target,code", [
    ("file:///etc/passwd", "url_invalid"),
    ("https://user:pw@example.com/a.png", "url_invalid"),
    ("http://localhost/a.png", "url_blocked"),
    ("http://[::1]/a.png", "url_blocked"),
    ("http://[::ffff:127.0.0.1]/a.png", "url_blocked"),
    ("http://100.64.0.1/a.png", "url_blocked"),
])
def test_redirect_targets_are_checked_like_the_first_url(target, code):
    def open_url(url, timeout):
        raise redirect(url, target)

    assert code_of(lambda: fetch_image("https://example.com/a.png", resolve=PUBLIC, open_url=open_url)) == code


def test_redirect_without_location_is_an_http_error():
    def open_url(url, timeout):
        raise urllib.error.HTTPError(url, 302, "redirect", email.message.Message(), None)

    assert code_of(lambda: fetch_image("https://example.com/a.png", resolve=PUBLIC, open_url=open_url)) == "url_http"


def test_dns_failure_is_a_network_error(monkeypatch):
    def fail(*args, **kwargs):
        raise socket.gaierror("no such host")

    monkeypatch.setattr(socket, "getaddrinfo", fail)
    assert code_of(lambda: default_resolve("nowhere.invalid", 443)) == "url_network"


def test_every_resolved_address_is_checked():
    two = lambda host, port: ["93.184.216.34", "fd00::1"]  # noqa: E731
    assert code_of(lambda: fetch_image("https://example.com/a.png", resolve=two, open_url=lambda u, t: Body(png_bytes()))) == "url_blocked"
