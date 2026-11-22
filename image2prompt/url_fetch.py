"""Bild per URL laden, mit SSRF-Schutz wie in BildPrompter.

- nur http und https, keine Zugangsdaten in der URL
- jede aufgelöste Adresse muss öffentlich sein (keine lokalen, privaten oder reservierten Netze)
- Weiterleitungen werden einzeln geprüft, höchstens 3
- höchstens 20 MB, Zeitlimit 15 s, Inhalt muss PNG, JPEG oder WebP sein

Restrisiko: Die geprüfte IP wird für die Verbindung nicht festgehalten (DNS-Rebinding).
Auf RunPod heißt „lokal“ übrigens das Netz des Pods, nicht dein Rechner.
"""

from __future__ import annotations

import ipaddress
import socket
import urllib.error
import urllib.parse
import urllib.request

from .errors import err
from .image_prep import detect_mime

MAX_BYTES = 20 * 1024 * 1024
MAX_REDIRECTS = 3
TIMEOUT_S = 15
MAX_URL_LENGTH = 2048
USER_AGENT = "ComfyUI-Image2Prompt"


def validate_url(url: str) -> urllib.parse.SplitResult:
    if not isinstance(url, str) or not url.strip() or len(url) > MAX_URL_LENGTH:
        raise err("url_invalid", "Die URL ist leer oder zu lang.")
    parts = urllib.parse.urlsplit(url.strip())
    if parts.scheme not in ("http", "https"):
        raise err("url_invalid", "Nur http- und https-URLs sind erlaubt.")
    if not parts.hostname:
        raise err("url_invalid", "Die URL enthält keinen Host.")
    if parts.username or parts.password:
        raise err("url_invalid", "URLs mit Zugangsdaten sind nicht erlaubt.")
    return parts


def is_blocked_ip(ip: str) -> bool:
    addr = ipaddress.ip_address(ip.split("%", 1)[0])
    if isinstance(addr, ipaddress.IPv6Address) and addr.ipv4_mapped:
        addr = addr.ipv4_mapped
    return not addr.is_global or addr.is_multicast or addr.is_reserved or addr.is_unspecified


def default_resolve(host: str, port: int) -> list[str]:
    try:
        infos = socket.getaddrinfo(host, port, type=socket.SOCK_STREAM)
    except socket.gaierror:
        raise err("url_network", f"Der Host „{host}“ wurde nicht gefunden.") from None
    return sorted({info[4][0] for info in infos})


def assert_host_allowed(parts: urllib.parse.SplitResult, resolve=default_resolve) -> None:
    host = parts.hostname or ""
    port = parts.port or (443 if parts.scheme == "https" else 80)
    try:
        ips = [str(ipaddress.ip_address(host))]
    except ValueError:
        if host.lower() == "localhost" or host.lower().endswith(".localhost"):
            raise err("url_blocked", "Lokale Adressen sind nicht erlaubt.") from None
        ips = resolve(host, port)
    if not ips or any(is_blocked_ip(ip) for ip in ips):
        raise err("url_blocked", "Die URL zeigt auf eine lokale oder private Adresse. Das ist aus Sicherheitsgründen gesperrt.")


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):  # noqa: D401
        return None


_opener = urllib.request.build_opener(_NoRedirect)


def default_open(url: str, timeout: float):
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": "image/png,image/jpeg,image/webp"})
    return _opener.open(req, timeout=timeout)


def fetch_image(url: str, resolve=default_resolve, open_url=default_open, timeout: float = TIMEOUT_S) -> tuple[bytes, str]:
    """Gibt (Bytes, MIME-Typ) zurück oder wirft Image2PromptError."""
    current = url.strip() if isinstance(url, str) else url
    for _hop in range(MAX_REDIRECTS + 1):
        parts = validate_url(current)
        assert_host_allowed(parts, resolve)
        try:
            response = open_url(current, timeout)
        except urllib.error.HTTPError as exc:
            if exc.code in (301, 302, 303, 307, 308) and exc.headers.get("Location"):
                current = urllib.parse.urljoin(current, exc.headers["Location"])
                continue
            raise err("url_http", f"Der Server antwortete mit HTTP {exc.code}.") from None
        except (TimeoutError, socket.timeout):
            raise err("url_timeout", "Zeitüberschreitung beim Laden der URL.") from None
        except (urllib.error.URLError, OSError) as exc:
            reason = getattr(exc, "reason", exc)
            if isinstance(reason, (TimeoutError, socket.timeout)):
                raise err("url_timeout", "Zeitüberschreitung beim Laden der URL.") from None
            raise err("url_network", "Die URL konnte nicht geladen werden (Netzwerkfehler).") from None

        with response:
            length = response.headers.get("Content-Length")
            if length and length.isdigit() and int(length) > MAX_BYTES:
                raise err("too_large", "Das Bild ist größer als 20 MB.")
            chunks, total = [], 0
            while True:
                chunk = response.read(64 * 1024)
                if not chunk:
                    break
                total += len(chunk)
                if total > MAX_BYTES:
                    raise err("too_large", "Das Bild ist größer als 20 MB.")
                chunks.append(chunk)
        data = b"".join(chunks)
        mime = detect_mime(data)
        if mime is None:
            raise err("url_not_image", "Unter der URL liegt kein PNG-, JPEG- oder WebP-Bild.")
        return data, mime
    raise err("url_redirects", f"Zu viele Weiterleitungen (mehr als {MAX_REDIRECTS}).")
