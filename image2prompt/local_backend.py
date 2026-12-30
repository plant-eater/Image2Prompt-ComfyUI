"""Lokales Backend: ein Vision-Sprachmodell, das ComfyUI als CLIP geladen hat, z. B. Qwen3-VL
(CLIPLoader mit Typ „krea2“ in der Krea-2-Vorlage). Nutzt dieselbe Schnittstelle wie der
eingebaute Node „Generate Text“: clip.tokenize(…, images=…, system_prompt=…),
clip.generate(…) und clip.decode(…).
"""

from __future__ import annotations

from . import prompts
from .errors import err
from .textclean import clean_prompt, join_paragraphs

SAMPLING = {"temperature": 0.7, "top_k": 64, "top_p": 0.95, "min_p": 0.05, "repetition_penalty": 1.05}


def _generate(clip, text: str, image, max_tokens: int, seed: int) -> str:
    try:
        tokens = clip.tokenize(text, images=[image], system_prompt=prompts.LOCAL_SYSTEM_INSTRUCTION, min_length=1)
    except TypeError:
        raise err("local_unsupported", "Das angeschlossene CLIP-Modell unterstützt keine Bildeingabe. "
                  "Nötig ist ein Vision-Sprachmodell wie Qwen3-VL (CLIPLoader, Typ krea2).") from None
    if not hasattr(clip, "generate"):
        raise err("local_unsupported", "Das angeschlossene CLIP-Modell kann keinen Text erzeugen. "
                  "Nötig ist ein Vision-Sprachmodell wie Qwen3-VL (CLIPLoader, Typ krea2).")
    ids = clip.generate(tokens, do_sample=True, max_length=max_tokens, seed=seed, **SAMPLING)
    text_out = clip.decode(ids)
    # Denkblock abtrennen, falls das Modell einen schreibt.
    if "</think>" in text_out:
        text_out = text_out.split("</think>", 1)[1]
    return clean_prompt(text_out)


def analyze_local(clip, image, length: str, max_words: int, user_note: str = "", seed: int = 0,
                  progress=None) -> str:
    """`image` ist ein einzelnes ComfyUI-Bild (Tensor der Form [1, H, W, C])."""
    if clip is None:
        raise err("local_no_clip", "Für das lokale Modell muss der Eingang „clip“ angeschlossen sein, "
                  "z. B. an den CLIPLoader mit Qwen3-VL (Typ krea2).")

    max_words = prompts.word_limit(length, max_words)
    if not prompts.use_sections(length, max_words):
        budget = prompts.local_token_budget(max(6, round(max_words / 15)))
        text = _generate(clip, prompts.build_local_single_instruction(length, max_words, user_note), image, budget, seed)
        if not text:
            raise err("invalid_response", "Das lokale Modell hat keinen Text geliefert.")
        return text

    paragraphs: list[str] = []
    total = len(prompts.DETAILED_SECTIONS)
    for index, (key, weight, guide) in enumerate(prompts.DETAILED_SECTIONS):
        _lo, hi = prompts.sentence_range(weight, max_words)
        instruction = prompts.build_local_section_instruction(key, weight, guide, max_words, "\n\n".join(paragraphs), user_note)
        paragraphs.append(_generate(clip, instruction, image, prompts.local_token_budget(hi), seed + index))
        if progress:
            progress(index + 1, total)
    return join_paragraphs(paragraphs)
