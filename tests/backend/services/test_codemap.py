import json
from types import SimpleNamespace

import pytest

from api.schemas import CodeMap, CodeMapRequest
from api.services import codemap
from api.services.codemap import _ground_citations, read_repo_file

GBK_SOURCE = "def main():\n    # 读取配置文件\n    load_config()\n"


def _write_gbk_file(tmp_path):
    (tmp_path / "main.py").write_bytes(GBK_SOURCE.encode("gbk"))


def test_read_repo_file_decodes_gbk(tmp_path):
    _write_gbk_file(tmp_path)

    assert read_repo_file(str(tmp_path), None, "main.py") == GBK_SOURCE


def test_ground_citations_in_gbk_file(tmp_path):
    _write_gbk_file(tmp_path)
    codemap = CodeMap.model_validate(
        {
            "title": "Startup",
            "sections": [
                {
                    "id": "1",
                    "title": "Load config",
                    "steps": [
                        {
                            "id": "1a",
                            "label": "Read the config file",
                            "citation": {
                                "file_path": "main.py",
                                "start_line": 10,
                                "end_line": 10,
                                "snippet": "    # 读取配置文件\n    load_config()",
                            },
                        }
                    ],
                }
            ],
        }
    )

    _ground_citations(codemap, str(tmp_path))

    citation = codemap.sections[0].steps[0].citation
    assert (citation.start_line, citation.end_line) == (2, 3)


SKELETON = {
    "title": "T",
    "summary": "S",
    "sections": [
        {
            "id": "1",
            "title": "One",
            "steps": [
                {"id": "1a", "label": "first", "citation": {"file_path": "a.py", "snippet": "second = 2"}}
            ],
        },
        {"id": "2", "title": "Two", "steps": []},
    ],
}


async def _run(monkeypatch, tmp_path, enrichment):
    """Run the pipeline with the model and the index faked; return the events."""
    (tmp_path / "a.py").write_text("first = 1\nsecond = 2\n")
    loads = []

    async def retrieve(*args, **kwargs):
        return []

    rag = SimpleNamespace(acall=retrieve, db_manager=SimpleNamespace(repo_paths={"save_repo_dir": str(tmp_path)}))

    async def prepare(request):
        loads.append(request)
        return rag

    replies = iter([json.dumps(SKELETON), enrichment])

    class Streamer:
        async def respond_stream(self, prompt):
            yield next(replies)

    monkeypatch.setattr(codemap, "prepare_repo_index", prepare)
    monkeypatch.setattr(codemap, "get_model_config", lambda *args: {"model_kwargs": {}})
    monkeypatch.setattr(codemap.ChatStreamer, "create", lambda **kwargs: Streamer())
    request = CodeMapRequest(repo_url=str(tmp_path), type="local", question="q")
    events = [json.loads(line) async for line in codemap.generate_codemap(request)]
    assert len(loads) == 1  # through the shared cache of loaded indexes
    return events


@pytest.mark.asyncio
async def test_steps_are_sent_before_guides_and_diagrams(monkeypatch, tmp_path):
    enrichment = json.dumps({"sections": [{"id": "1", "guide": "G", "diagram": "graph LR"}]})
    events = await _run(monkeypatch, tmp_path, enrichment)

    early, final = [e for e in events if e["type"] == "codemap"]
    writing = next(i for i, e in enumerate(events) if e.get("phase") == "diagrams")
    assert early["partial"] and events.index(early) < writing
    assert early["data"]["sections"][0]["guide"] == ""
    assert early["data"]["sections"][0]["steps"][0]["citation"]["start_line"] == 2
    assert not final.get("partial")


@pytest.mark.asyncio
async def test_guides_are_merged_into_the_steps_by_section(monkeypatch, tmp_path):
    enrichment = json.dumps({"sections": [{"id": "2", "guide": "G2"}, {"id": "1", "guide": "G1", "diagram": "D1"}]})
    events = await _run(monkeypatch, tmp_path, enrichment)

    sections = events[-2]["data"]["sections"]
    assert [(s["title"], s["guide"], s["diagram"]) for s in sections] == [("One", "G1", "D1"), ("Two", "G2", "")]
    assert sections[0]["steps"][0]["label"] == "first"


@pytest.mark.parametrize("enrichment", ["", "{}", '{"sections": [{"id": "9", "guide": "x"}]}'])
@pytest.mark.asyncio
async def test_a_useless_second_reply_keeps_the_steps(monkeypatch, tmp_path, enrichment):
    monkeypatch.setattr(codemap, "ENRICH_ATTEMPTS", 1)
    events = await _run(monkeypatch, tmp_path, enrichment)

    assert any(e.get("degraded") for e in events)
    assert events[-2]["data"]["sections"][0]["steps"][0]["label"] == "first"
