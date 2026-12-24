#!/usr/bin/env python3
"""Index a folder and write its wiki, using a template from scripts/templates.

    scripts/index.sh /path/to/project --template swift --dry-run
    scripts\\index.bat C:\\code\\project --template node --reindex

The server must be running (scripts/start.sh or start.bat), except for --dry-run.
"""

import argparse
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TEMPLATES = ROOT / "scripts" / "templates"
LISTS = ("excluded_dirs", "excluded_files", "included_dirs", "included_files")
KEYS = {"comprehensive", "language", "provider", "model", *LISTS}

SECRET_NAME = re.compile(r"(^|[._-])(env|secrets?|credentials?)([._-]|$)|GoogleService|\.(pem|key|p8|p12)$", re.I)
SECRET_TEXT = re.compile(
    r"sk-[A-Za-z0-9_-]{20,}|AIza[0-9A-Za-z_-]{30}|BEGIN [A-Z ]*PRIVATE KEY|AKIA[0-9A-Z]{16}|gh[pousr]_[A-Za-z0-9]{30}"
)


def load_template(name: str) -> dict:
    path = Path(name) if name.endswith(".json") else TEMPLATES / f"{name}.json"
    if not path.is_file():
        names = ", ".join(sorted(p.stem for p in TEMPLATES.glob("*.json")))
        sys.exit(f"No template '{name}'. Choose from: {names}, or give the path of a .json file.")
    template = json.loads(path.read_text(encoding="utf-8"))
    if unknown := sorted(set(template) - KEYS):
        sys.exit(f"Unknown keys in {path.name}: {', '.join(unknown)}")
    return template


def job(folder: Path, template: dict, name: str = "", provider: str = "", model: str = "") -> dict:
    """The request the server expects for one wiki job."""
    folder = Path(folder).resolve()
    body = {
        "repo_url": str(folder),
        "type": "local",
        "owner": "local",
        "repo": name or folder.name,
        "comprehensive": template.get("comprehensive", False),
        "language": template.get("language", "en"),
    }
    for key, chosen in (("provider", provider), ("model", model)):
        if value := chosen or template.get(key):
            body[key] = value
    for key in LISTS:
        if template.get(key):
            body[key] = "\n".join(template[key])
    return body


def possible_secrets(folder: Path, files: list[str]) -> list[str]:
    """Files whose name or text looks like it holds a key. A hint, not a guarantee."""
    found = []
    for name in files:
        text = (Path(folder) / name).read_text(encoding="utf-8", errors="replace")
        if SECRET_NAME.search(Path(name).name) or SECRET_TEXT.search(text):
            found.append(name)
    return found


def dry_run(folder: Path, template: dict) -> None:
    """List what would be indexed, without sending anything anywhere."""
    sys.path.insert(0, str(ROOT))
    from dotenv import load_dotenv

    os.chdir(ROOT)
    load_dotenv()
    from api.config import iterate_files

    files = iterate_files(str(folder), **{key: template.get(key) or [] for key in LISTS})
    size = sum((folder / f).stat().st_size for f in files)
    print(f"\n{len(files)} files, {size / 1e6:.1f} MB would be indexed. Largest folders:")
    counts: dict[str, int] = {}
    for f in files:
        top = "/".join(Path(f).parts[:-1][:2]) or "."
        counts[top] = counts.get(top, 0) + 1
    for top, count in sorted(counts.items(), key=lambda item: -item[1])[:10]:
        print(f"  {count:6}  {top}")
    if flagged := possible_secrets(folder, files):
        print("\nThese may hold secrets. Parts of indexed files are sent to the model:")
        for name in flagged[:20]:
            print(f"  {name}")


def call(url: str, body: dict | None = None, method: str | None = None):
    data = json.dumps(body).encode() if body else None
    request = urllib.request.Request(url, data, {"Content-Type": "application/json"}, method=method)
    with urllib.request.urlopen(request, timeout=60) as response:
        return json.load(response)


def forget(base: str, body: dict) -> None:
    """Delete the saved index and wiki so the next job reads the files again."""
    sys.path.insert(0, str(ROOT))
    from api.utils import deepwiki_root

    (Path(deepwiki_root()) / "repo" / "databases" / f"{body['repo']}.pkl").unlink(missing_ok=True)
    query = urllib.parse.urlencode(
        {"owner": "local", "repo": body["repo"], "repo_type": "local", "language": body["language"]}
    )
    try:
        call(f"{base}/api/wiki_cache?{query}", method="DELETE")
    except urllib.error.HTTPError as error:
        if error.code != 404:  # 404: there was no wiki yet
            raise


def run(base: str, body: dict, reindex: bool) -> None:
    task_id = f"local_local_{body['repo']}"
    try:
        active = [task["id"] for task in call(f"{base}/wiki/tasks?status=active")]
    except urllib.error.URLError:
        sys.exit(f"The server is not answering at {base}. Start it with scripts/start.sh or start.bat.")
    if reindex:
        if task_id in active:
            sys.exit(f"A job for {body['repo']} is running. Wait for it to finish, then use --reindex.")
        forget(base, body)

    result = call(f"{base}/wiki/tasks", body)
    page = f"{base}/ui/#repo={urllib.parse.quote(body['repo'])}&lang={body['language']}"
    if result.get("from_cache"):
        print(f"A wiki already exists (use --reindex to make it again): {page}")
        return
    print(f"Started. Watch it at {base}/ui/#task={urllib.parse.quote(result['task_id'])}")

    last = ""
    while True:
        task = call(f"{base}/wiki/tasks/{urllib.parse.quote(result['task_id'])}")
        state = task["status"].replace("_", " ")
        if task["pages_total"]:
            state += f", {task['pages_done']} of {task['pages_total']} articles"
        if state != last:
            print(state, flush=True)
            last = state
        if task["status"] == "failed":
            sys.exit(task["error"] or "The job failed.")
        if task["status"] == "completed":
            print(f"Done: {page}")
            return
        time.sleep(5)


def main() -> None:
    parser = argparse.ArgumentParser(description="Index a folder and write its wiki.")
    parser.add_argument("folder", type=Path)
    parser.add_argument("--template", default="default", help="name in scripts/templates, or a .json path")
    parser.add_argument("--name", default="", help="wiki name (default: the folder's name)")
    parser.add_argument("--provider", default="", help="for example claude-code")
    parser.add_argument("--model", default="", help="for example haiku")
    parser.add_argument("--reindex", action="store_true", help="delete the saved index and wiki first")
    parser.add_argument("--dry-run", action="store_true", help="only list what would be indexed")
    parser.add_argument("--url", default=f"http://127.0.0.1:{os.environ.get('PORT', '8001')}")
    args = parser.parse_args()

    folder = args.folder.expanduser().resolve()
    if not folder.is_dir():
        sys.exit(f"Not a folder: {folder}")
    template = load_template(args.template)
    if args.dry_run:
        dry_run(folder, template)
    else:
        run(args.url.rstrip("/"), job(folder, template, args.name, args.provider, args.model), args.reindex)


if __name__ == "__main__":
    main()
