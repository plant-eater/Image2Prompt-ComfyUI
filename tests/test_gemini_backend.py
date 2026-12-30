import json

import pytest
from fakes import FakeApiError, FakeClient, Resp, sectioned_json

from image2prompt import prompts
from image2prompt.errors import Image2PromptError
from image2prompt.gemini_backend import analyze_online


def run(client, length="detailed", max_words=1000, note=""):
    return analyze_online(client, "gemini-3.5-flash-lite", b"\xff\xd8\xffJPEG", "image/jpeg", length, max_words, note)


def test_sends_image_instruction_schema_and_joins_sections_in_order():
    client = FakeClient(Resp(sectioned_json(2), finish="STOP"))
    out = run(client)
    call = client.models.calls[0]
    assert call["model"] == "gemini-3.5-flash-lite"
    parts = call["contents"][0]["parts"]
    assert parts[0]["inline_data"] == {"mime_type": "image/jpeg", "data": b"\xff\xd8\xffJPEG"}
    assert "500-1000 words" in parts[1]["text"]
    cfg = call["config"]
    assert cfg["system_instruction"] == prompts.ONLINE_SYSTEM_INSTRUCTION
    assert cfg["response_mime_type"] == "application/json"
    assert cfg["response_json_schema"]["required"] == list(prompts.SECTION_KEYS)
    assert cfg["http_options"]["timeout"] == 90_000
    paragraphs = out.split("\n\n")
    assert len(paragraphs) == 8
    assert paragraphs[0] == "pose sentence 0. pose sentence 1."
    assert paragraphs[-1].startswith("details")


def test_below_250_words_uses_single_prompt_schema():
    client = FakeClient(Resp(json.dumps({"prompt": "A red fox"})))
    assert run(client, length="short", max_words=200) == "A red fox"
    assert client.models.calls[0]["config"]["response_json_schema"]["required"] == ["prompt"]


@pytest.mark.parametrize("resp,code", [
    (Resp("{}", block="SAFETY"), "blocked"),
    (Resp("{}", finish="PROHIBITED_CONTENT"), "blocked"),
    (Resp("{}", finish="MAX_TOKENS"), "truncated"),
    (Resp(""), "invalid_response"),
])
def test_block_and_truncation(resp, code):
    with pytest.raises(Image2PromptError) as e:
        run(FakeClient(resp), length="short")
    assert e.value.code == code


@pytest.mark.parametrize("exc,code", [
    (FakeApiError(400, "API key not valid"), "invalid_key"),
    (FakeApiError(404, "not found"), "model_not_found"),
    (FakeApiError(429, "x", [{"@type": "type.googleapis.com/google.rpc.QuotaFailure", "violations": [{"quotaId": "GenerateRequestsPerDayPerProject"}]}]), "quota"),
    (FakeApiError(429, "x", [{"@type": "type.googleapis.com/google.rpc.RetryInfo", "retryDelay": "17s"}]), "rate_limit"),
    (FakeApiError(503), "overloaded"),
    (TimeoutError("timed out"), "timeout"),
])
def test_error_mapping(exc, code):
    with pytest.raises(Image2PromptError) as e:
        run(FakeClient(exc=exc), length="short")
    assert e.value.code == code


def test_404_names_model_and_never_switches():
    client = FakeClient(exc=FakeApiError(404))
    with pytest.raises(Image2PromptError) as e:
        run(client)
    assert "gemini-3.5-flash-lite" in e.value.message
    assert len(client.models.calls) == 1


def test_retry_delay_in_message():
    with pytest.raises(Image2PromptError) as e:
        run(FakeClient(exc=FakeApiError(429, "", [{"@type": "x.RetryInfo", "retryDelay": "17s"}])))
    assert "17 s" in e.value.message
