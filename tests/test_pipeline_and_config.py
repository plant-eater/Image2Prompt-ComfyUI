import ast
import json
import re
from pathlib import Path

import pytest
from fakes import FAKE_KEY, FakeApiError, FakeClient, FakeClip, Resp, image_array, png_bytes

from image2prompt import config, pipeline
from image2prompt.errors import Image2PromptError

ROOT = Path(__file__).resolve().parents[1]


def deps(client=None, key=FAKE_KEY, fetched=None):
    keys = []

    def factory(k):
        keys.append(k)
        return client or FakeClient(Resp(json.dumps({"prompt": "A red fox"})))

    d = pipeline.Deps(get_api_key=lambda: key, create_client=factory,
                      fetch=lambda url: (fetched or png_bytes(), "image/png"))
    return d, keys


def run(d, **kw):
    args = dict(backend=pipeline.BACKEND_ONLINE, image=image_array(), url="", clip=None, length="kurz",
                max_words=100, user_note="", model="gemini-3.5-flash-lite", variation=0, deps=d)
    args.update(kw)
    return pipeline.run(**args)


def test_online_with_image():
    d, keys = deps()
    r = run(d)
    assert r.prompt == "A red fox" and r.words == 3 and keys == [FAKE_KEY]
    assert r.image.shape == (48, 64, 3)


def test_url_used_when_no_image():
    d, _ = deps()
    r = run(d, image=None, url=" https://example.com/a.png ")
    assert r.image.shape == (48, 64, 3)


def test_no_image_and_no_url():
    d, _ = deps()
    with pytest.raises(Image2PromptError) as e:
        run(d, image=None, url="  ")
    assert e.value.code == "no_image"


def test_missing_key_message_points_to_env():
    d, _ = deps(key=None)
    with pytest.raises(Image2PromptError) as e:
        run(d)
    assert e.value.code == "missing_key" and "GEMINI_API_KEY" in e.value.message


def test_key_never_appears_in_errors():
    leaking = FakeClient(exc=FakeApiError(500, f"boom {FAKE_KEY}"))
    for client in (leaking, FakeClient(exc=RuntimeError(f"boom {FAKE_KEY}"))):
        d, _ = deps(client=client)
        with pytest.raises(Image2PromptError) as e:
            run(d)
        assert FAKE_KEY not in str(e.value) and "AIza" not in e.value.message


def test_local_backend_needs_no_key():
    clip = FakeClip(lambda t, n: "A small fox.")
    d, keys = deps(key=None)
    r = run(d, backend=pipeline.BACKEND_LOCAL, clip=clip, length="kurz", variation=7)
    assert r.prompt == "A small fox." and keys == []
    assert clip.generate_calls[0]["seed"] == 7


@pytest.mark.parametrize("kw", [dict(length="mittel"), dict(max_words=79), dict(max_words=2001),
                                dict(user_note="x" * 2001), dict(backend="anders")])
def test_invalid_arguments(kw):
    d, _ = deps()
    with pytest.raises(Image2PromptError):
        run(d, **kw)


def test_api_key_lookup(tmp_path):
    env_file = tmp_path / ".env"
    env_file.write_text('# Kommentar\nexport GEMINI_API_KEY="from-file"\n')
    assert config.get_api_key({"GEMINI_API_KEY": " from-env "}, env_file) == "from-env"
    assert config.get_api_key({}, env_file) == "from-file"
    assert config.get_api_key({}, tmp_path / "missing") is None


def test_nodes_have_no_api_key_input():
    """Feldwerte landen im Workflow und in PNG-Metadaten, ein Schlüssel darf dort nie stehen."""
    source = (ROOT / "nodes.py").read_text(encoding="utf-8")
    ast.parse(source)
    input_ids = [node.args[0].value for node in ast.walk(ast.parse(source))
                 if isinstance(node, ast.Call) and getattr(node.func, "attr", "") == "Input" and node.args
                 and isinstance(node.args[0], ast.Constant)]
    assert "backend" in input_ids and "url" in input_ids
    assert not any("key" in i.lower() for i in input_ids)


def test_workflow_migration_matches_the_input_order():
    """Das Zusatzfeld von `variation` folgt direkt danach; web/workflow_migration.js fügt es an dieser Position ein."""
    source = (ROOT / "nodes.py").read_text(encoding="utf-8")
    names = re.findall(r'io\.\w+\.Input\("(\w+)"', source)
    script = (ROOT / "web" / "workflow_migration.js").read_text(encoding="utf-8")
    index = int(re.search(r"CONTROL_INDEX = (\d+)", script).group(1))
    assert names[index - 1:index + 1] == ["variation", "match_size"]
