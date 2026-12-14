# RADAR

A Spanish-language terminal reader for AI research. Browse up to ten findings from recent publications, inspect the original evidence, and vote locally. The default edition needs no language model, API subscription or cloud account.

## Try it on macOS

From the repository root with Python 3.11 or newer, run

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -e .
.venv/bin/python -m radar demo
```

The demo uses fictional stories in memory. Run `.venv/bin/python -m radar` for public feeds, or add `--offline` to read your local archive. Use arrows to browse, Enter to read, `e` for evidence, `Tab` for sections and `?` for help. Search the current list with `/`.

The reader separates recent findings from the weekly selection. Some studies lack sufficient evidence for a full story. Scientific statements come from the cited sources and may be preliminary. A topic match does not establish that a result was replicated.

[Spanish manual](../README.md) · [Validation](../VALIDATION.md) · [Security](../SECURITY.md)

## License

[GNU Affero General Public License v3.0](../LICENSE) (`AGPL-3.0-only`).
