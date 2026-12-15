# Contributing to RADAR

For a bug report, include your OS, terminal dimensions, Python version, `radar --version`, language and the shortest steps that reproduce the issue. Use fictional examples when possible. For a security issue, follow [SECURITY.md](SECURITY.md).

## Local checks

From the repository root on macOS or Linux with Python 3.11 or later, run the following commands.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -e . ruff
.venv/bin/ruff check .
.venv/bin/python -m unittest discover
.venv/bin/python -m radar demo
```

The tests and demo run offline after installation. For a live check, isolate the profile and run `RADAR_HOME="$(mktemp -d)" .venv/bin/python -m radar`. This contacts public feeds. Never commit profiles, API keys, logs with private URLs or cached articles.

## Pull requests

- Describe the behavior before and after the change. Add a regression test that fails on the previous version.
- For terminal changes, check English and Spanish, 80 × 24 and a wide terminal. Test with `NO_COLOR=1` and with color enabled.
- For editorial changes, keep source excerpts traceable. Use original fixtures and test on independent examples. Report how many items passed the filter separately from how many reached the front page.
- Keep the base reader usable without model downloads. Document any new network requests and preserve existing profiles.

Contributions are distributed under the repository’s [AGPL-3.0-only license](LICENSE).
