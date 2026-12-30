"""ComfyUI-Image2Prompt: Bild → Krea-2-Prompt mit Gemini oder einem lokalen Vision-Sprachmodell."""

# ComfyUI lädt diesen Ordner als Paket. pytest importiert die Datei dagegen ohne Paket;
# dann gibt es keine Nodes zu registrieren (und kein comfy_api).
if __package__:
    from .nodes import comfy_entrypoint

    WEB_DIRECTORY = "./web"

    __all__ = ["comfy_entrypoint", "WEB_DIRECTORY"]
