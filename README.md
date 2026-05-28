# linkr

A small CLI bookmark manager with tags and substring search.

Stores everything in a single local JSON file (`~/.linkr/bookmarks.json` by default), so you can version-control it, grep it, or sync it with any tool you already use.

## Install

```bash
git clone https://github.com/Jonahmbeaman/linkr.git
cd linkr
pip install .
```

This installs a `linkr` console script. Requires Python 3.10+.

## Usage

```bash
# save a bookmark
linkr add https://example.com --title "Example" --tags "docs,reference"

# list everything
linkr list

# substring search across title and URL
linkr search example

# add a tag to bookmark #1
linkr tag 1 important

# show only bookmarks with a given tag
linkr filter --tag docs

# remove bookmark #2
linkr rm 2
```

## Tag rules

Tags are case-folded and deduped on the way in. `"Work, work, URGENT"` becomes `["work", "urgent"]`. Same rule applies to `filter --tag` — case doesn't matter.

## Custom store location

Set the `LINKR_STORE` environment variable to point at a different JSON file:

```bash
LINKR_STORE=./project-bookmarks.json linkr add https://example.com
```

Useful for keeping per-project bookmark sets in version control.

## Development

```bash
pip install -e ".[dev]"
pytest -v
```

Test suite covers the store layer, tag normalization, every command, and the error paths.

## License

MIT.
