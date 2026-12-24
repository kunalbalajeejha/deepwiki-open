# DeepWiki

Give it a folder on your computer and it writes a wiki about the code in it, with diagrams and links to the source files.

- The web page is served by the Python server. Node.js is not needed.
- Code is indexed on your machine. No embedding service is needed, and the model is in this repository.
- Articles are written by a language model behind an OpenAI-compatible endpoint. You provide that.

## What you need

| | Mac | Windows (64-bit) |
|---|---|---|
| Git | yes | yes |
| Python 3.12 | `brew install python@3.12` or python.org | python.org |
| Visual C++ Redistributable | no | only if ONNX Runtime fails to load |
| An OpenAI-compatible chat endpoint, its API key and a model name | yes | yes |

You also need access to a Python package source (PyPI or an internal mirror) for the install step.

## Scripts

| | Mac and Linux | Windows |
|---|---|---|
| Set up once | `scripts/setup.sh` | `scripts\setup.bat` |
| Start the server | `scripts/start.sh` | `scripts\start.bat` |
| Index a folder | `scripts/index.sh FOLDER` | `scripts\index.bat FOLDER` |

The steps below do the same by hand.

With the server running, `index` writes a wiki from a template in `scripts/templates` (`default`, `swift`, `node`, `python`), which says what to leave out:

```
scripts/index.sh ~/code/app --template swift --dry-run
scripts/index.sh ~/code/app --template swift --provider claude-code --model haiku
```

`--dry-run` lists what would be indexed and flags files that may hold secrets, without sending anything. `--reindex` reads the files again after the code changes. To make your own template, copy one and pass its path to `--template`.

## Install

Get the code, then run the commands for your system from the project folder.

```
git clone https://github.com/kunalbalajeejha/deepwiki-open.git
cd deepwiki-open
git checkout feature/local-llm-endpoint
```

### Mac

```bash
python3.12 -m venv api/.venv
source api/.venv/bin/activate
pip install poetry==2.0.1
cd api
poetry install --only main
cd ..
```

### Windows (Command Prompt)

```bat
py -3.12 -m venv api\.venv
api\.venv\Scripts\activate
pip install poetry==2.0.1
cd api
poetry install --only main
cd ..
```

In PowerShell the same commands work. If activation is blocked, run `Set-ExecutionPolicy -Scope Process RemoteSigned` first.

## Configure (both systems)

Create a file named `.env` in the project folder:

```
LITELLM_BASE_URL=https://your-llm-endpoint/v1
LITELLM_API_KEY=your-key
DEEPWIKI_EMBEDDER_TYPE=openai
DEEPWIKI_CONFIG_DIR=api/config/openrouter
TIKTOKEN_CACHE_DIR=api/models/tiktoken
```

- `LITELLM_API_KEY` must not be empty. If your endpoint needs no key, put any value.
- `DEEPWIKI_EMBEDDER_TYPE=openai` is only the name of the config slot. Embeddings still run locally.
- Set your model name in `api/config/openrouter/generator.json`: replace `openrouter/free` in both places.

## Run (both systems)

With the virtual environment active, from the project folder:

```
python -m uvicorn api.main:app --port 8001
```

Open http://127.0.0.1:8001/ui/ and enter the full path of a folder, for example `/Users/you/project` or `C:\code\project`.

Use **Ask** on any article to question the code. **Deep Research** asks the model in up to five rounds. Use **Codemap** to see how something works as numbered steps linked to the code. Neither is saved.

To write with your Claude subscription instead, install [Claude Code](https://code.claude.com/docs/en/overview), sign in once, and choose the **Claude-code** provider and the `haiku` model under **Options**. Each article is sent its source files, up to about 40,000 tokens. Embeddings stay local; the code sent for writing goes to Anthropic and counts towards your usage limits. This is for your own use on your own machine: do not run it as a service for other people.

Indexes and wikis are saved in `.adalflow` in your home folder (`%APPDATA%\adalflow` on Windows). Delete a folder's file in `repo/databases` there, or use `--reindex`, to index it again after its code changes.

## How indexing works

[FastEmbed](https://github.com/qdrant/fastembed) turns the code into vectors using ONNX Runtime on the CPU. ONNX is the format of the model file, and ONNX Runtime is the library that runs it. Both come with the install step.

The model is stored in three parts to fit GitHub's file size limit. They are joined automatically the first time it is used.

## Licenses

The project is under the MIT License, see [LICENSE](LICENSE). Bundled files:

- `api/models/jina-embeddings-v2-small-en`: [ONNX export](https://huggingface.co/Xenova/jina-embeddings-v2-small-en) of Jina AI's jina-embeddings-v2-small-en (Apache-2.0).
- `api/models/tiktoken`: the `cl100k_base` token table from OpenAI's tiktoken (MIT).
- `api/static/vendor`: browser libraries, each with its license file beside it.
