"""The Python server serves the plain HTML UI, so Node is not needed to use it."""

from fastapi.testclient import TestClient

from api.main import app


def test_ui_page_and_its_scripts_are_served():
    client = TestClient(app)

    page = client.get("/ui/")
    assert page.status_code == 200
    assert "DeepWiki" in page.text

    for name in ("marked.umd.js", "purify.min.js", "mermaid.min.js", "prism.bundle.js", "svg-pan-zoom.min.js"):
        assert f"vendor/{name}" in page.text
        assert client.get(f"/ui/vendor/{name}").status_code == 200

    for script in ("links.js", "chat.js", "codemap.js", "progress.js", "sources.js"):
        assert client.get(f"/ui/{script}").status_code == 200
