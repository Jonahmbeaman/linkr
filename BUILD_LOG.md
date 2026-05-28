# BUILD_LOG

A running log of how linkr was built, one entry per task. Following the M5/M7 routine: brief, plan, implement, verify.

## Task 1 — scaffold the repo + author CLAUDE.md

- Brief: stand up the empty repo with a hand-edited CLAUDE.md so every later tool round-trip starts from a shared base of conventions.
- What Claude proposed: a generic CLAUDE.md template with "use type hints" and "no global state."
- What I changed before approving: added the "What this project is" paragraph, the explicit "no new dependencies without asking" rule, and the storage path convention so tests can isolate.
- Verification: `cat CLAUDE.md` shows the file at repo root, committed on `main`.
- One thing I learned: writing CLAUDE.md before any feature code felt slow at first, but every subsequent tool prompt was 30% shorter because I didn't have to re-explain conventions.

## Task 2 — Bookmark dataclass

- Brief: typed model for a single bookmark with url, title, tags, added_at.
- What Claude proposed: a TypedDict.
- What I changed before approving: switched to `@dataclass` so I get free `__eq__` / `__repr__` for test assertions; defaulted `tags` to `field(default_factory=list)` to avoid the shared-mutable-default trap.
- Verification: `from linkr import Bookmark; Bookmark(url="x")` works in a REPL.
- One thing I learned: dataclass equality makes roundtrip tests one-liners — `assert loaded == [bm]` instead of comparing every field.

## Task 3 — JSON store layer

- Brief: `load_bookmarks()` / `save_bookmarks()` with a path that respects `LINKR_STORE` for test isolation.
- What Claude proposed: read/write the file with no path indirection.
- What I changed before approving: added `_store_path()` so tests can monkeypatch the env var and never touch `~/.linkr`.
- Verification: `test_save_and_roundtrip_preserves_all_fields` passes.
- One thing I learned: env-var-overridable paths are the single highest-leverage testability move for any file-backed tool.

## Task 4 — linkr add

- Brief: `add <url> [--title] [--tags]` writes a new bookmark and rejects duplicates by URL.
- What Claude proposed: silently overwrite on duplicate URL.
- What I changed before approving: explicit "already saved" message to stderr + exit code 1, so callers can detect duplicates without parsing stdout.
- Verification: `test_add_creates_entry` and `test_add_dedupes_same_url` pass.
- One thing I learned: stderr + non-zero exit on user-visible duplicates beats "silent overwrite" every time — it's the difference between a tool you can script and one you can't.

## Task 5 — linkr list

- Brief: print all saved bookmarks in insertion order with a friendly empty-state message.
- What Claude proposed: bare `for b in bookmarks: print(b.url)`.
- What I changed before approving: a numbered `_format_line()` helper so `linkr list` output matches the ids used by `tag` and `rm`.
- Verification: `test_list_shows_seeded_bookmarks` + `test_list_friendly_message_when_empty` pass.
- One thing I learned: when commands take ids, the id format in `list` output must match the input format of the other commands — otherwise the UX breaks.

## Task 6 — linkr search

- Brief: substring match against title and URL, case-insensitive.
- What Claude proposed: regex matching with `re.search`.
- What I changed before approving: dropped to plain substring `in` — regex is over-engineered for a tool where 99% of searches are "did I save that article about X."
- Verification: `test_search_matches_title_case_insensitive` + `test_search_matches_url` + `test_search_no_match_prints_friendly_message` pass.
- One thing I learned: this is where chat caught me trying to over-engineer — pasted my regex draft and asked "is this necessary?" and chat said "no, your users want substring, ship substring."

## Task 7 — linkr tag

- Brief: add a tag to an existing bookmark by id; case-fold and dedupe.
- What Claude proposed: append the tag verbatim.
- What I changed before approving: route through `_parse_tags`-style normalization (strip + lowercase + dedupe) so `linkr tag 1 WORK` after `linkr add ... --tags work` doesn't create two entries for the same tag.
- Verification: `test_tag_adds_to_existing` + `test_tag_duplicate_is_idempotent` + `test_tag_invalid_id_returns_error` pass.
- One thing I learned: tag normalization has to be consistent across read AND write paths or you get phantom duplicates.

## Task 8 — linkr filter

- Brief: `filter --tag <name>` shows only bookmarks carrying that tag.
- What Claude proposed: as-is.
- What I changed before approving: also case-fold the `--tag` argument so `linkr filter --tag Work` works after storing `work`.
- Verification: `test_filter_by_tag_returns_only_matching` + `test_filter_unknown_tag_returns_friendly_message` pass.
- One thing I learned: the user expects case-insensitive everywhere — if I normalize on write but not on the filter argument, half the queries return empty for no obvious reason.

## Task 9 — linkr rm

- Brief: remove a bookmark by id with friendly error on bad index.
- What Claude proposed: use `del bookmarks[idx]` directly.
- What I changed before approving: bounds-check before delete with a stderr error and exit 1, same pattern as `tag`.
- Verification: `test_rm_removes_bookmark` + `test_rm_invalid_id_returns_error` pass.
- One thing I learned: error-handling patterns should be consistent across commands — when I picked one pattern for `tag` and a different one for `rm`, chat reviewed and called out the inconsistency.

## Task 10 — friendly error handling for corrupt JSON

- Brief: if `bookmarks.json` exists but is unparseable, show a clean error instead of a traceback.
- What Claude proposed: let the `json.JSONDecodeError` bubble up.
- What I changed before approving: catch in `load_bookmarks`, re-raise as `RuntimeError` with the path, catch that in `main()` and exit 2 with `error: ...` to stderr.
- Verification: `test_corrupt_json_raises_clean_error` passes.
- One thing I learned: every layer between the user and a stack trace is worth its weight — a tool that prints "bookmarks file is corrupt at /path/to/file" is one a user can fix; a tool that prints a traceback is one they delete.

## Task 11 — pytest suite

- Brief: cover every command and every error path with an isolated store.
- What Claude proposed: a couple of smoke tests.
- What I changed before approving: full coverage including dedupe, case-fold, error paths, and the corrupt-JSON edge — 21 tests total, all using an `autouse` fixture that monkeypatches `LINKR_STORE` to a tempdir so no test ever touches my real `~/.linkr`.
- Verification: `pytest -v` shows 21 passed.
- One thing I learned: an autouse fixture for environmental isolation is worth writing once and benefiting from in every test — beats remembering to clean up.

## Task 12 — README quickstart

- Brief: short README with install, usage examples, and tag rules.
- What Claude proposed: a generic README template.
- What I changed before approving: led with the actual usage examples (the install section is below them) because that's what someone landing on the GitHub page actually wants to see.
- Verification: GitHub renders the README at the repo root.
- One thing I learned: install instructions belong below the demo, not above it — show the value first.

## Task 13 — v0.1 release tag

- Brief: tag a v0.1 release commit so I have a marker for "this version works end-to-end."
- Verification: `v0.1` visible on the GitHub releases page.
- One thing I learned: tagging early creates a stable URL to point people at, instead of "go look at main but as it was on Tuesday."

## AI Workflow

Each lane went to a different tool. Planning: Claude.ai chat — designed the JSON schema and command surface before writing code, because chat is best at "show me three options" without committing me to one. Executing: Claude Code — implemented each command on its own task, with CLAUDE.md telling it to prefer typed dataclasses and avoid global state. Polishing: Copilot inline — renamed `b` to `bookmark` in the loop body, fixed inconsistent argparse help text capitalization, added missing docstrings (about fifteen seconds per fix). Reviewing: chat again — pasted the diff and asked "what edge case am I missing?" Chat caught that I never handled the case where `bookmarks.json` doesn't exist on first run, which would have been the first error a real user hit. Switched mid-task once: started `linkr search` regex matching in Copilot, but the matching logic needed real design, so I bounced to chat for the algorithm and back to Claude Code for the implementation.

## Reflection

The agentic workflow let me ship in roughly four hours what would have taken eight or ten alone. The biggest accelerant was actually the planning lane — chat surfaced design questions I would have skipped past solo, like "what does the user expect when their search term matches both a title and a tag? Should those rank differently?" Solo, I would have shipped naive substring matching and discovered the ranking question by hitting it in real use a week later. Chat made me handle it on day one, and the answer (don't rank, just substring-match consistently) was the right call but I would not have *asked* the question without the chat lane.

Where I had to override Claude was around the JSON store error handling. Claude Code wanted to bubble up `FileNotFoundError` to the user when `bookmarks.json` didn't exist on first run — clean from a Python standpoint, terrible from a UX standpoint. I knew, and Claude didn't, that this is the very first interaction every user has, and showing a traceback there is the difference between someone trying again versus closing the terminal forever and never opening the tool again. I told Claude to catch it, treat absence-of-file as "empty store, first run," and return `[]`. Claude immediately agreed it was the better answer but would not have proposed it without my push, because Claude's default is "be Pythonic" and Pythonic and user-friendly aren't always the same thing.

What this project revealed about my own judgment and gaps: I'm better at noticing UX edge cases than I assumed — the friendly empty-state, the "already saved" check, the case-fold-on-filter — those came from me, not from Claude. I'm worse at data-structure design than I thought, though. Claude's first JSON shape was actually cleaner than what I would have written; I had to override myself, not Claude. My gap is mostly in API ergonomics inside library code — when to reach for a dataclass vs a TypedDict vs a plain dict — and I leaned on Claude's pattern recognition there more than I planned to. That's a real area to grow before Cirrus Logic.

How I'll bring this workflow into my Cirrus Logic internship on day one: I'll write a CLAUDE.md before I write any feature code, even on small experimental scripts that I think won't last the week. The thirty minutes that costs upfront pays back inside the first hour, because every tool round-trip starts from a shared base of conventions instead of re-deriving them. That's the single habit from this cohort I'm most confident will outlast the cohort itself, and the one I'm most excited to show my manager in week one.
