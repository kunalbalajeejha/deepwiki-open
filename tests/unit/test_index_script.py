"""scripts/index.py turns a template and a folder into a wiki job."""

import importlib.util
import json
from pathlib import Path

import pytest

from api.schemas import WikiTaskRequest

SCRIPTS = Path(__file__).parents[2] / "scripts"
spec = importlib.util.spec_from_file_location("index_script", SCRIPTS / "index.py")
index = importlib.util.module_from_spec(spec)
spec.loader.exec_module(index)

TEMPLATES = sorted((SCRIPTS / "templates").glob("*.json"))


@pytest.mark.parametrize("template", TEMPLATES, ids=lambda p: p.stem)
def test_each_template_makes_a_valid_job(tmp_path, template):
    folder = tmp_path / "my-project"
    folder.mkdir()

    body = index.job(folder, index.load_template(template.stem))

    request = WikiTaskRequest(**body)
    assert request.repo == "my-project" and request.type == "local"
    assert request.repo_url == str(folder.resolve())


def test_lists_are_sent_one_per_line_and_empty_ones_left_out(tmp_path):
    body = index.job(tmp_path, {"excluded_dirs": ["a", "b"], "included_dirs": []})

    assert body["excluded_dirs"] == "a\nb"
    assert "included_dirs" not in body


def test_command_line_choices_override_the_template(tmp_path):
    body = index.job(
        tmp_path, {"provider": "litellm", "model": "x"}, name="other", provider="claude-code", model="haiku"
    )

    assert (body["repo"], body["provider"], body["model"]) == ("other", "claude-code", "haiku")


def test_a_template_can_be_a_path(tmp_path):
    mine = tmp_path / "mine.json"
    mine.write_text(json.dumps({"language": "de"}))

    assert index.load_template(str(mine)) == {"language": "de"}


def test_unknown_template_names_the_ones_there_are():
    with pytest.raises(SystemExit, match="swift"):
        index.load_template("nope")


def test_unknown_key_in_a_template_is_refused(tmp_path):
    mine = tmp_path / "mine.json"
    mine.write_text(json.dumps({"exclude_dirs": ["typo"]}))

    with pytest.raises(SystemExit, match="exclude_dirs"):
        index.load_template(str(mine))


def test_possible_secrets_are_flagged(tmp_path):
    (tmp_path / "ok.py").write_text("value = 1\n")
    (tmp_path / "secrets.json").write_text("{}")
    (tmp_path / "config.py").write_text('KEY = "sk-' + "a" * 30 + '"\n')

    flagged = index.possible_secrets(tmp_path, ["ok.py", "secrets.json", "config.py"])

    assert flagged == ["secrets.json", "config.py"]
