import pytest
from fakes import FakeClip

from image2prompt import prompts
from image2prompt.errors import Image2PromptError
from image2prompt.local_backend import analyze_local

IMG = object()


def test_detailed_generates_one_paragraph_per_section():
    clip = FakeClip()
    progress = []
    out = analyze_local(clip, IMG, "detailed", 1000, "Als Foto", seed=5, progress=lambda d, t: progress.append((d, t)))
    assert len(clip.tokenize_calls) == 8
    assert out.count("\n\n") == 7
    text, kwargs = clip.tokenize_calls[0]
    assert kwargs["images"] == [IMG]
    assert kwargs["system_prompt"] == prompts.LOCAL_SYSTEM_INSTRUCTION
    assert "pose" in text and "Als Foto" in text
    # Ab dem zweiten Abschnitt steht das bisher Geschriebene im Auftrag.
    assert "Already written" in clip.tokenize_calls[1][0] and "call 1" in clip.tokenize_calls[1][0]
    assert [c["seed"] for c in clip.generate_calls] == list(range(5, 13))
    assert all(c["do_sample"] for c in clip.generate_calls)
    assert progress[-1] == (8, 8)


def test_below_250_words_is_a_single_call():
    clip = FakeClip(lambda t, n: "<think>planning</think>Prompt: A red fox in snow")
    assert analyze_local(clip, IMG, "short", 200) == "A red fox in snow"
    assert len(clip.tokenize_calls) == 1
    assert "100-200 words" in clip.tokenize_calls[0][0]


def test_short_uses_sections_capped_at_500_words():
    short, detailed_500 = FakeClip(), FakeClip()
    analyze_local(short, IMG, "short", 1000)
    analyze_local(detailed_500, IMG, "detailed", 500)
    assert len(short.tokenize_calls) == 8
    assert short.tokenize_calls == detailed_500.tokenize_calls
    assert short.generate_calls == detailed_500.generate_calls


def test_missing_clip():
    with pytest.raises(Image2PromptError) as e:
        analyze_local(None, IMG, "short", 1000)
    assert e.value.code == "local_no_clip"


def test_clip_without_image_support():
    class OldClip:
        def tokenize(self, text):
            return []

    with pytest.raises(Image2PromptError) as e:
        analyze_local(OldClip(), IMG, "short", 1000)
    assert e.value.code == "local_unsupported"


def test_clip_without_generate():
    class EncoderOnly:
        def tokenize(self, text, **kw):
            return []

    with pytest.raises(Image2PromptError) as e:
        analyze_local(EncoderOnly(), IMG, "short", 1000)
    assert e.value.code == "local_unsupported"
