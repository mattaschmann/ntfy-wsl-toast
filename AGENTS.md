# ntfy-wsl-toast

Instructions for how the AI agent operates this project/repo.

## Code Practices

- **DRY (strictly enforced)**: Never duplicate logic, helpers, types, or constants across files. Before writing any function, search the codebase for existing implementations. If two modules need the same behavior, extract it into a shared utility and import it everywhere. Violations of DRY are treated as bugs.
- **Libraries first (strictly enforced)**: Before writing any non-trivial infrastructure (HTTP, validation, CLI parsing, retries), search for an established, well-maintained library that solves the problem. Building a homespun version when a standard library exists is treated as a bug, the same as a DRY violation.
- **Small modules**: Keep files under ~200 lines. When a file grows beyond that, factor out related functions into a new module.
- **Single responsibility**: Each module does one thing. Don't mix HTTP streaming with toast dispatch or config loading with CLI setup.
- **Shared constants**: If a convention exists (priority levels, truncation limits, timeout tuples), define it once in `constants.py` and import it everywhere.
- **No hardcoded magic strings**: Don't hardcode server URLs, topic names, sound names, or limits. Accept them as parameters or pull from constants/config.
- **Type hints everywhere**: All function signatures must be fully typed. Use `pydantic` models for structured data.
- **Best practices by default**: Proper error handling, input validation, typed APIs, separation of concerns. They exist for good reasons and should not be reinvented or ignored.

### Canonical Stack

Use these libraries by default for each concern. Do not introduce alternatives without explicit justification.

| Concern | Library | Notes |
|---------|---------|-------|
| Environment / deps | uv | pyproject.toml, uv.lock, `uv run` |
| HTTP / streaming | httpx | Long-lived streams against ntfy `/json` endpoint |
| Config / validation | pydantic + pydantic-settings | Typed config model, env-var overrides for secrets |
| CLI | typer | `--test`, `--topics`, future flags |
| Logging | stdlib `logging` + `RotatingFileHandler` | Zero deps, log rotation built-in |
| Concurrency | `threading` | One daemon thread per topic |
| Windows toast bridge | `subprocess.Popen` → `powershell.exe` + BurntToast | Non-blocking, fire-and-forget |

### LLM-Targeted Code Documentation

Add short doc blurbs ONLY where they help an LLM agent navigate the codebase faster.

**Where to add docs (high ROI):**
- Module headers — one line: what this module owns and what it exports.
- Non-obvious invariants — e.g. PowerShell single-quote escaping (`'` → `''`), the WSL2→host bridge contract, pydantic-settings env prefix.
- Cross-layer contracts — what the listener guarantees vs. what toast.py expects.
- "Why," not "what" — rationale a reader can't infer from the code alone.

**Where NOT to add docs (negative ROI):**
- Never restate typed signatures that pydantic models already enforce.
- No trivial getter/setter comments.
- No docstrings that just rephrase the function name.
- One-line summaries max; never multi-paragraph.

## Architecture

```
ntfy.sh  →  [httpx stream]  →  listener.py (WSL2)  →  toast.py  →  powershell.exe BurntToast  →  Windows 11 toast
```

- **listener.py** is the engine: subscribes to ntfy topics via `/json` streaming, parses events, retries on failure.
- **toast.py** is a thin host-side render bridge: escapes text, maps priority to sound, fires `powershell.exe` via `Popen`.
- **config.py** (pydantic-settings) is the single source of truth for topics, auth, and tuning knobs. Secrets come from env vars (`NTFY_TOKEN`, `NTFY_PASSWORD`), non-secrets from `config.json`.
- **cli.py** is the entry point: sets up logging, spawns threads, handles `--test` and `--topics`.

## Project Structure

```
ntfy-wsl-toast/
  pyproject.toml
  uv.lock
  config.example.json
  AGENTS.md
  src/ntfy_toast/
    __init__.py
    constants.py      priority→sound map, truncation limits, timeouts
    config.py         pydantic-settings model + loader
    toast.py          powershell/BurntToast bridge
    listener.py       httpx streaming + retry loop
    cli.py            typer app entry point
```

## Install

```bash
uv tool install .          # install from local checkout
uv tool install . --force  # reinstall after code changes
```

This places the `ntfy-wsl-toast` binary on PATH (`~/.local/bin/`).

## Scripts

| Command | Purpose |
|---------|---------|
| `uv run ntfy-wsl-toast` | Start the listener (development, uses local source) |
| `uv run ntfy-wsl-toast --test` | Fire a dummy toast to verify the BurntToast bridge |
| `uv run ntfy-wsl-toast --topics t1,t2` | Override topics from config at runtime |
| `ntfy-wsl-toast` | Run via tool install (after `uv tool install .`) |

## Lint / Typecheck

```bash
uv run ruff check src/
uv run ruff format --check src/
uv run mypy src/
```
