# CLAUDE.md

Context Claude reads automatically in this repo.

## What this project is

linkr is a small CLI bookmark manager with tags and substring search,
backed by a single local JSON file. It's a personal-use tool — store
some URLs, tag them, find them later from the terminal instead of
opening another web app.

## Tech stack and why

Single-file Python module (`linkr.py`) plus pyproject.toml so it
installs cleanly with `pip install .` and exposes a `linkr` console
script. Standard library only — `argparse` for the CLI, `json` for
storage, `dataclasses` for the Bookmark model. No external runtime
dependencies on purpose; this is a small enough tool that adding
click / typer / pydantic would be more cost than benefit.

## Conventions Claude should follow

- Use type hints on every function signature.
- Prefer `@dataclass` for data with structure; plain dict only for raw I/O.
- Functions return `int` exit codes; only `main_cli()` calls `sys.exit`.
- Errors that users will see go to `stderr` with a friendly message —
  never raw tracebacks.
- All new commands take an `argparse.Namespace` and return an exit code.
- Tag normalization always: strip + lowercase + dedupe (preserve first-seen order).
- Storage path comes from `_store_path()` so tests can isolate via `LINKR_STORE`.

## Conventions Claude should NOT do

- Don't add a new runtime dependency without asking.
- Don't replace the JSON store with SQLite or anything heavier — the
  whole point is one human-readable file the user can version-control.
- Don't modify tests in `tests/` to make them pass. Tests are the spec.
- Don't print stack traces to users. Catch `RuntimeError` and friendlies in `main()`.
- Don't write global state. Pass arguments through.

## When the spec is vague

By default, build the more ambitious, scalable version of the ask
rather than the minimum that satisfies the literal request. Assume
a fully functional version is wanted — not a stub.
