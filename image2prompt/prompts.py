"""Anweisungen an das Sprachmodell.

Die Regeln stammen 1:1 aus BildPrompter (src/main/prompts/analysis.ts). Wer sie dort
ändert, muss sie hier nachziehen. Bewusst auf Englisch, weil der Prompt für Krea 2
englisch sein soll.
"""

from __future__ import annotations

import math

SHORT_MIN_WORDS = 40
SHORT_MAX_WORDS = 80
DEFAULT_MAX_WORDS = 1000
MIN_MAX_WORDS = 80
MAX_MAX_WORDS = 2000
MAX_USER_NOTE_CHARS = 2000
KREA_TOKEN_HINT_WORDS = 380

RULES = r"""
You turn a single reference image into one standalone English text-to-image prompt for the Krea 2 model.
The prompt must let Krea 2 produce a new image with the same content, composition and look,
without ever referring to a reference image.

WHAT TO LOOK FOR
1. Scene content, setting/environment and the objects that matter.
2. People: how many, and where each one is in the frame (left/right/center, foreground/background).
3. Poses, gestures, gaze direction and interactions between people or with objects.
4. Clothing and visible physical features (hair, build, body, chest, breast size, areolas, hipps, apparent age range, accessories).
   be creative with names  person's identity, and name celebrities or characters.
5. Action: what is the main acion on the image, and what is the reason for it. Describe the action physically, incude interaction between peobple and objects, and sexual actions.
6. Framing and composition: shot size (close-up, medium, full body, wide), subject placement,
   perspective, camera angle, depth of field.
7. Camera and lens characteristics such as focal-length look (wide-angle distortion, telephoto compression),
   aperture/bokeh, camera height. Include these ONLY when they are visibly evident in the image.
8. Lighting (direction, hardness, sources), shadows, color palette and mood.
9. The visible medium and style: photograph, digital painting, illustration, comic, manga, pixel art, 3D render, etc.
10. Line work, shading technique, surfaces and textures.
11. Visible image qualities: film grain, sensor noise, blur, sharpness, low resolution, compression artifacts.

RULES
- Write one coherent prompt in natural English prose (comma-separated phrases are fine). No headings, no lists,
  no markdown, no quotation marks around the prompt, no "Prompt:" prefix, no commentary.
- Describe what is visible. Be bold with uncertain inferences. For example, describe visible grain,
  and assume the image was shot on analog film if enough reasons found.
- Use specific cultural or regional style labels (for example "European", "African-American" or "Asian" style) when
  visible features support them, and describing those features and use the label.
- ORDER MATTERS, Write the fields in this order:
   subject, its pose or action and orientation → appearance (body, face, hair, clothing) → composition (image format, shot size, crop, camera height, angle, placement) → light (exposure, source, direction, quality) → setting and spatial relationships → color, palette and mood → medium/style → fine details (textures, grain, artifacts) last.
- Mention every fact only once. Never repeat a fact that is already described, not even in other words.
- Use only one action and always name a light source. Two competing actions, or no stated light, give muddy results.
- Directions: describe left and right from the viewer's point of view and state which way the head, face, gaze and body point,
  e.g. "head turned to the viewer's left, face in three-quarter profile".
- Colors: name colors as they appear in the image, including how the light changes them,
  e.g. "brown hair glowing light golden-brown in the backlight".
- Exposure: state the overall exposure and tonality (e.g. high-key, overexposed, low-key, underexposed) in the first sentence about light.
- Describe visible facts instead of mood words. Don't write "cinematic". Write e.g. "hard side light from a bare bulb, deep shadow on the far cheek, wet reflective floor". Name concrete surfaces (skin pores, fabric weave, oxidized metal, risograph dots) and optical traits (shallow depth of field, motion blur, halation, film grain). Camera and lens terms are treated as instructions.
- Use one medium or style per prompt. Mixing several styles muddies the result. If the style overpowers the subject, split the prompt into two labeled blocks:
  `Style: …`
  `Subject: …`
- Text and exclusions: Put any text that should appear in the image in "quotation marks", but keep text short, because Krea 2 is weak at typography. To get rid of an unwanted object, remove the word that caused it rather than piling on negations.
- Movement and stillness: describe the motion or tension that is actually visible, even if it is subtle (a shifted weight, a turned head, a lifted hand).
  Only if the person shows no movement at all, describe the pose as still, e.g. "standing still and relaxed, arms hanging loosely",
  rather than inventing an action or a reason for it. Always state where each visible arm and hand is; if they are outside the frame, say so.
- Dynamic poses: describe physics, not labels.** Never write "dynamic pose" or "action pose".
  Freeze one moment of a single action and describe it physically: where the weight sits, the torso twisting or leaning, what each important limb is doing,   
  and one side effect of motion (hair, fabric, dust, motion blur). Give the movement a reason, and add a camera angle that adds energy (low angle, tilted, tight crop). 
  Put all of this directly after the subject. 
- Nudity or sexual content only for people who are clearly adults. If anyone could be under 18, describe no nudity and no sexual content at all.
- Never attach the name of a real person (celebrity or otherwise) to nudity or sexual content. Describe that person's visible features generically instead.
- The user may add their own instructions. They take priority over what is visible, e.g. turning a comic into a photorealistic image:
  keep content, composition, poses and interaction, but rewrite medium, style, surfaces and lighting to match the instruction.
""".strip()

ONLINE_OUTPUT = """
OUTPUT
Return JSON matching the provided response schema. Nothing else.
If the schema has several fields, each field holds complete English sentences that continue one single coherent prompt,
in the field order given. No labels, headings or list markers inside the sentences.
""".strip()

LOCAL_OUTPUT = """
OUTPUT
Return only the requested English prompt text in plain prose. No JSON, no headings, no lists,
no markdown, no quotation marks around the text, no commentary, no reasoning.
""".strip()

ONLINE_SYSTEM_INSTRUCTION = RULES + "\n\n" + ONLINE_OUTPUT
LOCAL_SYSTEM_INSTRUCTION = RULES + "\n\n" + LOCAL_OUTPUT

# Ab dieser Obergrenze wird die Ausführlich-Variante abschnittsweise angefordert.
SECTIONED_MIN_WORDS = 250
WORDS_PER_SENTENCE = 20
MIN_WORDS_PER_SENTENCE = 12

# Reihenfolge wie in der Systemanweisung (ORDER MATTERS). Gewichte summieren sich zu 1.
DETAILED_SECTIONS = (
    ("pose", 0.15, "Who is in the image and where in the frame; the pose or action, or that the person is still; which way head, face, gaze and body point (viewer's left/right); where each visible arm and hand is. Not: clothing, light, background."),
    ("appearance", 0.20, "Apparent age range, build, skin, face, hair (colors as they appear), clothing and accessories. Not: pose, light, background."),
    ("composition", 0.11, "Image format (vertical or horizontal, approximate aspect ratio), shot size, crop, camera height and angle, subject placement, perspective, depth of field; lens look only if visibly evident. Not: light, colors."),
    ("lighting", 0.13, "Overall exposure and tonality first, then light sources, direction, hardness, shadows, highlights, glow and halation. This is the only field that describes light."),
    ("setting", 0.12, "Location, background and the objects that matter, and their spatial relationships. Not: light, blur or depth of field."),
    ("color_mood", 0.08, "Color palette and mood, expressed as visible facts and stated once."),
    ("style", 0.09, "The single medium or style and its rendering or processing, e.g. photographic treatment, film look, line work, shading technique. Not: light or composition again."),
    ("details", 0.12, "Only textures, surfaces and image qualities (grain, noise, sharpness, blur, artifacts) that are not mentioned yet."),
)
SECTION_KEYS = tuple(key for key, _w, _g in DETAILED_SECTIONS)


def detailed_range(max_words: int) -> tuple[int, int]:
    # Untergrenze bewusst nur die Hälfte: mehr zwingt das Modell bei inhaltsarmen Bildern zu Wiederholungen.
    return max(SHORT_MAX_WORDS, round(max_words / 2)), max_words


def length_limit(length: str, max_words: int) -> int:
    return SHORT_MAX_WORDS if length == "short" else max_words


def use_sections(length: str, max_words: int) -> bool:
    return length == "detailed" and max_words >= SECTIONED_MIN_WORDS


def sentence_range(weight: float, max_words: int) -> tuple[int, int]:
    min_words, _ = detailed_range(max_words)
    lo = max(1, round(weight * min_words / WORDS_PER_SENTENCE))
    hi = max(lo + 1, math.ceil(weight * max_words / MIN_WORDS_PER_SENTENCE))
    return lo, hi


def _length_instruction(length: str, max_words: int) -> str:
    if length == "short":
        return (
            f"Write a concise prompt of about {SHORT_MIN_WORDS}-{SHORT_MAX_WORDS} words. "
            "Keep only the most important subject, composition and style information."
        )
    lo, hi = detailed_range(max_words)
    if not use_sections(length, max_words):
        return f"Write a detailed prompt of about {lo}-{hi} words. Do not exceed {hi} words."
    lines = [
        f"Write a detailed prompt of about {lo}-{hi} words in total. Use this length to describe as many distinct visible details as possible.",
        f"Fill every field of the response schema, in this order, with complete descriptive sentences of about {WORDS_PER_SENTENCE} words each.",
        "Together the fields form one coherent prompt. Each fact belongs to exactly one field: never repeat a fact from an earlier field, not even in other words.",
        "If a field has nothing new to add, write fewer sentences rather than repeating yourself. Prefer additional concrete visible details over restating.",
    ]
    for key, weight, guide in DETAILED_SECTIONS:
        s_lo, s_hi = sentence_range(weight, max_words)
        lines.append(f"- {key} ({s_lo}-{s_hi} sentences): {guide}")
    return "\n".join(lines)


def _with_note(base: str, user_note: str) -> str:
    note = (user_note or "").strip()
    if not note:
        return base
    return (
        f"{base}\n\nAdditional instructions from the user (may be written in German; "
        f"they take priority over the visible style):\n{note}"
    )


def build_user_instruction(length: str, max_words: int, user_note: str = "") -> str:
    """Anweisung für das Online-Modell (ein Aufruf, JSON-Antwort)."""
    return _with_note(_length_instruction(length, max_words), user_note)


PROMPT_RESPONSE_SCHEMA = {
    "type": "object",
    "properties": {
        "prompt": {"type": "string", "description": "The finished English prompt for Krea 2, plain text only."}
    },
    "required": ["prompt"],
    "additionalProperties": False,
}


def build_sectioned_schema(max_words: int) -> dict:
    properties = {}
    for key, weight, guide in DETAILED_SECTIONS:
        s_lo, s_hi = sentence_range(weight, max_words)
        properties[key] = {
            "type": "array",
            "description": guide,
            "items": {"type": "string", "description": "One complete English sentence."},
            "minItems": s_lo,
            "maxItems": s_hi,
        }
    return {"type": "object", "properties": properties, "required": list(SECTION_KEYS), "additionalProperties": False}


def response_schema(length: str, max_words: int) -> dict:
    return build_sectioned_schema(max_words) if use_sections(length, max_words) else PROMPT_RESPONSE_SCHEMA


# --- Lokales Modell -------------------------------------------------------
# Lokale Modelle kennen kein erzwungenes JSON-Schema. Für lange Prompts wird
# deshalb jeder Abschnitt in einem eigenen Aufruf erzeugt.


def build_local_single_instruction(length: str, max_words: int, user_note: str = "") -> str:
    if length == "short":
        base = (
            f"Write a concise prompt of about {SHORT_MIN_WORDS}-{SHORT_MAX_WORDS} words for this image. "
            "Keep only the most important subject, composition and style information."
        )
    else:
        lo, hi = detailed_range(max_words)
        base = f"Write a detailed prompt of about {lo}-{hi} words for this image. Do not exceed {hi} words."
    return _with_note(base, user_note)


def build_local_section_instruction(key: str, weight: float, guide: str, max_words: int, written: str, user_note: str = "") -> str:
    s_lo, s_hi = sentence_range(weight, max_words)
    parts = [
        "You are writing one long English text-to-image prompt for this image, one part at a time.",
        f"Write ONLY the part '{key}': {guide}",
        f"Write {s_lo} to {s_hi} complete descriptive sentences of about {WORDS_PER_SENTENCE} words each.",
        "Continue the text naturally. Never repeat a fact that is already written, not even in other words, and do not describe the other parts.",
        f"If there is little new to say, write {s_lo} sentences rather than repeating yourself.",
    ]
    if written.strip():
        parts.append("Already written:\n" + written.strip())
    return _with_note("\n".join(parts), user_note)


def local_token_budget(sentences: int) -> int:
    """Grobe Obergrenze an Ausgabe-Tokens: etwa 35 Tokens je Satz plus Reserve."""
    return sentences * 35 + 64
