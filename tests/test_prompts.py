from image2prompt import prompts


def test_rules_keep_their_safety_clauses():
    """Die Regeln sind die einzige Quelle der Wahrheit. Dieser Test hält die Schutzklauseln fest,
    damit sie bei einer Überarbeitung des Textes nicht versehentlich verloren gehen."""
    assert "only for people who are clearly adults" in prompts.RULES
    assert "could be under 18" in prompts.RULES
    assert "Never attach the name of a real person" in prompts.RULES
    assert "Never write \"dynamic pose\"" in prompts.RULES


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
    assert prompts.detailed_range(1000) == (500, 1000)
    assert not prompts.use_sections("detailed", 249)
    assert prompts.use_sections("detailed", 250)
    assert prompts.use_sections("short", 2000)
    assert not prompts.use_sections("short", 249)


def test_short_is_capped_at_500_words():
    assert prompts.word_limit("short", 1000) == 500
    assert prompts.word_limit("short", 200) == 200
    assert prompts.word_limit("detailed", 1000) == 1000
    assert "250-500 words" in prompts.build_user_instruction("short", 1000)
    assert "100-200 words" in prompts.build_user_instruction("short", 200)
    assert prompts.response_schema("short", 1000) == prompts.build_sectioned_schema(500)


def test_schemas():
    schema = prompts.response_schema("detailed", 1000)
    assert schema["required"] == list(prompts.SECTION_KEYS)
    for prop in schema["properties"].values():
        assert prop["type"] == "array" and prop["maxItems"] > prop["minItems"] >= 1
    assert prompts.response_schema("short", 200)["required"] == ["prompt"]


def test_user_note_is_appended_only_when_present():
    with_note = prompts.build_user_instruction("detailed", 1000, "  Als Foto statt Comic ")
    assert "Additional instructions from the user" in with_note and "Als Foto statt Comic" in with_note
    assert "Additional instructions" not in prompts.build_user_instruction("detailed", 1000, "   ")
    assert "500-1000 words" in prompts.build_user_instruction("detailed", 1000)
