"""Verständliche Fehlermeldungen. Nie den API-Schlüssel oder Anfragedaten einbauen."""

from __future__ import annotations

import json
import re


class Image2PromptError(Exception):
    """Fehler, den ComfyUI dem Anwender direkt anzeigt."""

    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code
        self.message = message


def err(code: str, message: str) -> Image2PromptError:
    return Image2PromptError(code, message)


MISSING_KEY = (
    "Kein Gemini-API-Schlüssel gefunden. Setze die Umgebungsvariable GEMINI_API_KEY "
    "(auf RunPod als Secret) oder lege eine .env-Datei im Ordner des Nodes an (siehe README)."
)


def _retry_seconds(details) -> int | None:
    for d in details or []:
        if isinstance(d, dict) and str(d.get("@type", "")).endswith("RetryInfo"):
            m = re.match(r"^(\d+(?:\.\d+)?)s$", str(d.get("retryDelay", "")))
            if m:
                return max(1, round(float(m.group(1))))
    return None


def _quota_kind(details, message: str) -> str:
    text = json.dumps(details or []) + " " + (message or "")
    if re.search(r"PerDay", text, re.I):
        return "day"
    if re.search(r"PerMinute", text, re.I):
        return "minute"
    return "unknown"


def map_gemini_error(exc: BaseException, model: str) -> Image2PromptError:
    """Übersetzt Fehler des google-genai-SDK. Wechselt nie das Modell."""
    if isinstance(exc, Image2PromptError):
        return exc
    code = getattr(exc, "code", None)
    status = str(getattr(exc, "status", "") or "")
    message = str(getattr(exc, "message", "") or "")
    details = getattr(exc, "details", None)
    if isinstance(details, dict):
        details = details.get("error", {}).get("details", [])

    if isinstance(code, int):
        if code == 400 and ("API_KEY" in message.upper() or "API KEY" in message.upper()):
            return err("invalid_key", "Der Gemini-API-Schlüssel ist ungültig.")
        if code == 400:
            return err("bad_request", "Gemini hat die Anfrage abgelehnt (400). Prüfe Modell und Eingaben.")
        if code == 401:
            return err("invalid_key", "Der Gemini-API-Schlüssel wurde nicht akzeptiert (401).")
        if code == 402:
            return err("payment", "Für dieses Modell ist eine Abrechnung nötig (402).")
        if code == 403:
            return err("permission", "Der Schlüssel hat keine Berechtigung für dieses Modell (403).")
        if code == 404:
            return err("model_not_found", f"Das Modell „{model}“ wurde nicht gefunden (404). Der Node wechselt nicht von selbst auf ein anderes Modell.")
        if code == 408:
            return err("timeout", "Zeitüberschreitung bei Gemini (408).")
        if code == 429:
            seconds = _retry_seconds(details)
            kind = _quota_kind(details, message)
            if kind == "day":
                return err("quota", "Die Tagesquote des Gratistarifs ist aufgebraucht. Morgen erneut versuchen.")
            wait = f" Neuer Versuch in etwa {seconds} s." if seconds else ""
            return err("rate_limit", "Zu viele Anfragen an Gemini (429)." + wait)
        if code == 503:
            return err("overloaded", "Gemini ist gerade überlastet (503). Bitte später erneut versuchen.")
        if code == 504:
            return err("timeout", "Gemini hat nicht rechtzeitig geantwortet (504).")
        if code >= 500:
            return err("server", f"Serverfehler bei Gemini ({code}).")

    name = type(exc).__name__.lower()
    text = str(exc).lower()
    if "timeout" in name or "timed out" in text or "timeout" in status.lower():
        return err("timeout", "Zeitüberschreitung: Gemini hat nicht rechtzeitig geantwortet.")
    if "connect" in name or "connection" in text or "name resolution" in text:
        return err("offline", "Keine Verbindung zu Gemini. Ist der Rechner online?")
    return err("internal", f"Unerwarteter Fehler bei der Gemini-Anfrage ({type(exc).__name__}).")
