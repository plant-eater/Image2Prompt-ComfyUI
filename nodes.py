"""ComfyUI-Nodes im V3-Format. Die eigentliche Logik steckt in image2prompt/."""

from __future__ import annotations

import numpy as np
import torch
from comfy_api.latest import ComfyExtension, io, ui
from typing_extensions import override

from .image2prompt import pipeline, prompts
from .image2prompt.config import DEFAULT_MODEL
from .image2prompt.errors import Image2PromptError
from .image2prompt.image_prep import MAX_UPLOAD_EDGE, bytes_to_array
from .image2prompt.size import DEFAULT_MEGAPIXELS, MAX_MEGAPIXELS, MIN_MEGAPIXELS, describe, matched_size, square_size
from .image2prompt.url_fetch import fetch_image

CATEGORY = "Image2Prompt"


def _to_array(image: torch.Tensor | None) -> np.ndarray | None:
    if image is None:
        return None
    return image[0].detach().cpu().float().numpy()


def _to_tensor(arr: np.ndarray) -> torch.Tensor:
    return torch.from_numpy(np.ascontiguousarray(arr, dtype=np.float32))[None, ...]


def _to_local(arr: np.ndarray) -> torch.Tensor:
    """Bild für das lokale Modell: [1, H, W, C], längste Kante höchstens 1536 px."""
    t = _to_tensor(arr)
    h, w = t.shape[1], t.shape[2]
    scale = MAX_UPLOAD_EDGE / max(h, w)
    if scale < 1:
        size = (max(1, round(h * scale)), max(1, round(w * scale)))
        t = torch.nn.functional.interpolate(t.movedim(-1, 1), size=size, mode="bicubic", antialias=True).movedim(1, -1).clamp(0, 1)
    return t


def _progress():
    try:
        import comfy.utils

        bar = comfy.utils.ProgressBar(len(prompts.DETAILED_SECTIONS))
        return lambda done, _total: bar.update_absolute(done)
    except Exception:  # noqa: BLE001 - Fortschritt ist nur Komfort
        return None


class ImageToKreaPrompt(io.ComfyNode):
    @classmethod
    def define_schema(cls) -> io.Schema:
        return io.Schema(
            node_id="Image2Prompt_ImageToKreaPrompt",
            display_name="Bild → Krea-Prompt",
            category=CATEGORY,
            description="Beschreibt ein Bild als englischen Prompt für Krea 2, online mit Gemini oder lokal mit einem Vision-Sprachmodell wie Qwen3-VL.",
            is_output_node=True,
            search_aliases=["image to prompt", "caption", "gemini", "qwen", "krea"],
            inputs=[
                io.Combo.Input("backend", options=pipeline.BACKENDS, default=pipeline.BACKEND_ONLINE,
                               tooltip="Online: Google Gemini mit GEMINI_API_KEY. Lokal: das Modell am Eingang „clip“, z. B. Qwen3-VL aus dem Krea-2-Workflow."),
                io.Combo.Input("length", options=list(pipeline.LENGTHS), default="ausführlich"),
                io.Int.Input("max_words", default=prompts.DEFAULT_MAX_WORDS, min=prompts.MIN_MAX_WORDS, max=prompts.MAX_MAX_WORDS, step=10,
                             tooltip=f"Obergrenze in Wörtern. Für „kurz“ gelten höchstens {prompts.SHORT_MAX_WORDS}. Ab 250 wird der Prompt abschnittsweise erzeugt, damit er lang genug wird."),
                io.String.Input("user_note", multiline=True, default="",
                                tooltip="Eigene Anweisung, Deutsch oder Englisch, z. B. „Mach daraus ein realistisches Foto statt eines Comics“. Höchstens 2000 Zeichen."),
                io.String.Input("model", default=DEFAULT_MODEL, tooltip="Gemini-Modell (nur online). Es wird nie automatisch gewechselt."),
                io.Int.Input("variation", default=0, min=0, max=2**31 - 1, control_after_generate=True,
                             tooltip="Eine neue Zahl erzwingt einen neuen Aufruf. Lokal ist sie zugleich der Seed. Das Feld darunter legt fest, "
                                     "was nach jedem Lauf passiert: randomize = Zufallszahl (Standard), increment = plus eins, fixed = unverändert."),
                io.Boolean.Input("match_size", default=False, label_on="an", label_off="aus",
                                 tooltip="An: width/height folgen dem Seitenverhältnis des Bildes. Aus: quadratisch mit derselben Pixelzahl."),
                io.Float.Input("megapixels", default=DEFAULT_MEGAPIXELS, min=MIN_MEGAPIXELS, max=MAX_MEGAPIXELS, step=0.05,
                               tooltip="Pixelzahl für width/height. Krea 2 unterstützt etwa 1 bis 4 MP (1K bis 2K)."),
                io.Image.Input("image", optional=True, tooltip="Bild, z. B. von „Load Image“. Nur das erste Bild eines Batches wird verwendet."),
                io.String.Input("url", optional=True, default="", tooltip="Bild-URL, wenn kein Bild angeschlossen ist."),
                io.Clip.Input("clip", optional=True, tooltip="Nur lokal: Vision-Sprachmodell, z. B. CLIPLoader mit qwen3vl_4b, Typ krea2."),
            ],
            outputs=[
                io.String.Output("prompt", display_name="prompt"),
                io.Int.Output("word_count", display_name="word_count"),
                io.Image.Output("image", display_name="image"),
                io.Int.Output("width", display_name="width", tooltip="Für die Auflösung im Krea-Workflow, siehe match_size."),
                io.Int.Output("height", display_name="height"),
            ],
        )

    @classmethod
    def execute(cls, backend, length, max_words, user_note, model, variation, match_size=False,
                megapixels=DEFAULT_MEGAPIXELS, image=None, url="", clip=None) -> io.NodeOutput:
        deps = pipeline.Deps(to_local=_to_local, progress=_progress())
        try:
            result = pipeline.run(backend=backend, image=_to_array(image), url=url or "", clip=clip, length=length,
                                  max_words=max_words, user_note=user_note, model=model, variation=variation, deps=deps)
        except Image2PromptError as exc:
            raise RuntimeError(exc.message) from None
        info = f"{result.words} Wörter"
        if result.over_krea_hint:
            info += " · lang: ob Krea 2 lokal alles berücksichtigt, ist nicht dokumentiert"
        out_image = image[:1] if image is not None else _to_tensor(result.image)
        src_h, src_w = result.image.shape[0], result.image.shape[1]
        width, height = matched_size(src_w, src_h, megapixels) if match_size else square_size(megapixels)
        info += f" · Größe {describe(width, height)}" + ("" if match_size else ", match_size aus")
        return io.NodeOutput(result.prompt, result.words, out_image, width, height,
                             ui=ui.PreviewText(f"{result.prompt}\n\n[{info}]"))


class LoadImageFromUrl(io.ComfyNode):
    @classmethod
    def define_schema(cls) -> io.Schema:
        return io.Schema(
            node_id="Image2Prompt_LoadImageFromUrl",
            display_name="Bild aus URL laden",
            category=CATEGORY,
            description="Lädt ein PNG-, JPEG- oder WebP-Bild aus dem Internet. Lokale und private Adressen sind gesperrt.",
            inputs=[io.String.Input("url", default="")],
            outputs=[io.Image.Output("image", display_name="image")],
        )

    @classmethod
    def execute(cls, url) -> io.NodeOutput:
        try:
            data, _mime = fetch_image(url)
            arr = bytes_to_array(data)
        except Image2PromptError as exc:
            raise RuntimeError(exc.message) from None
        return io.NodeOutput(_to_tensor(arr))


class Image2PromptExtension(ComfyExtension):
    @override
    async def get_node_list(self) -> list[type[io.ComfyNode]]:
        return [ImageToKreaPrompt, LoadImageFromUrl]


async def comfy_entrypoint() -> Image2PromptExtension:
    return Image2PromptExtension()
