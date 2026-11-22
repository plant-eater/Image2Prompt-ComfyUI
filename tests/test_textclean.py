import pytest

from image2prompt.errors import Image2PromptError
from image2prompt.textclean import clean_prompt, count_words, parse_prompt_response, parse_sectioned_response


def test_clean_prompt():
    assert clean_prompt('```\n**Prompt:** "A red fox"\n```') == "A red fox"
    assert clean_prompt("# Title\nA red fox\nin snow") == "A red fox in snow"
    assert clean_prompt("<think>hmm</think> Prompt: A fox") == "A fox"
    assert clean_prompt("- „Ein Fuchs“") == "Ein Fuchs"


def test_parse_prompt_response():
    assert parse_prompt_response('{"prompt":"A red fox"}') == "A red fox"
    assert parse_prompt_response('```json\n{"prompt":"A fox"}\n```') == "A fox"
    for bad in ["", "nope", "[]", '{"prompt": 1}', '{"prompt": "  "}', None]:
        with pytest.raises(Image2PromptError):
            parse_prompt_response(bad)


def test_parse_sectioned_response_orders_by_keys():
    text = '{"b":["B1."],"a":["**A1.**"," A2. "],"c":[]}'
    assert parse_sectioned_response(text, ["a", "b", "c"]) == "A1. A2.\n\nB1."
    for bad in ['{"a":"x"}', '{"a":[1]}', "{}", '{"a":["  "]}']:
        with pytest.raises(Image2PromptError):
            parse_sectioned_response(bad, ["a"])


def test_count_words():
    assert count_words("a b\n\nc ") == 3
