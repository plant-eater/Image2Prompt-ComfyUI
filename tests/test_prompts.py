from pathlib import Path

import pytest

from image2prompt import prompts

APP_PROMPT = Path(__file__).resolve().parents[2] / "BildPrompter" / "src" / "main" / "prompts" / "analysis.ts"


def test_rules_match_the_app_if_available():
    if not APP_PROMPT.exists():
        pytest.skip("BildPrompter nicht neben diesem Projekt")
    source = APP_PROMPT.read_text(encoding="utf-8").replace("\\`", "`")
    assert prompts.RULES in source


def test_both_system_instructions_share_the_rules():
    assert prompts.ONLINE_SYSTEM_INSTRUCTION.startswith(prompts.RULES)
    assert prompts.LOCAL_SYSTEM_INSTRUCTION.startswith(prompts.RULES)
    assert "JSON" in prompts.ONLINE_OUTPUT
    assert "No JSON" in prompts.LOCAL_OUTPUT


def test_weights_sum_to_one_and_sentence_minimum_reaches_target():
    assert abs(sum(w for _k, w, _g in prompts.DETAILED_SECTIONS) - 1) < 1e-9
    for max_words in (250, 1000, 1500, 2000):
        lo, _hi = prompts.detailed_range(max_words)
        total_min = sum(prompts.sentence_range(w, max_words)[0] for _k, w, _g in prompts.DETAILED_SECTIONS)
        assert total_min * prompts.WORDS_PER_SENTENCE >= lo * 0.95


def test_ranges():
    assert prompts.detailed_range(1000) == (714, 1000)
    assert prompts.length_limit("short", 1000) == 80
    assert not prompts.use_sections("detailed", 249)
    assert prompts.use_sections("detailed", 250)
    assert not prompts.use_sections("short", 2000)


def test_schemas():
    schema = prompts.response_schema("detailed", 1000)
    assert schema["required"] == list(prompts.SECTION_KEYS)
    for prop in schema["properties"].values():
        assert prop["type"] == "array" and prop["maxItems"] > prop["minItems"] >= 1
    assert prompts.response_schema("short", 1000)["required"] == ["prompt"]


def test_user_note_is_appended_only_when_present():
    with_note = prompts.build_user_instruction("detailed", 1000, "  Als Foto statt Comic ")
    assert "Additional instructions from the user" in with_note and "Als Foto statt Comic" in with_note
    assert "Additional instructions" not in prompts.build_user_instruction("detailed", 1000, "   ")
    assert "714-1000 words" in prompts.build_user_instruction("detailed", 1000)
