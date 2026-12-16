# RADAR

[Español](README.es.md) · [Changes](CHANGELOG.md) · [Releases](https://github.com/Nicolas-ok/radar-ai/releases) · [Tests](https://github.com/Nicolas-ok/radar-ai/actions/workflows/ci.yml?query=branch%3Amain) · [Contributing](CONTRIBUTING.md) · [AGPL-3.0](LICENSE)

**A short daily briefing on AI, robotics and developer tools, right in your terminal.** Scan up to ten stories, check the original evidence and vote on what you want to see more often. Your preferences stay on your machine.

Runs on macOS and Linux with Python 3.11+. The default reader needs no API key, model download or subscription.

![RADAR in English with six stories and a preview of warehouse robots unloading trailers](docs/screenshots/pliego-en.png)

*December 15, 2026 · Two new stories and four from the week. Captured from RADAR’s terminal output at 116 × 35. Your selection depends on the feeds, language and votes.*

<details>
<summary>See the compact layout and Spanish edition</summary>

At 80 × 24, the source stays visible and the topic column gives way to the headline.

![Compact English edition with a preview of a community project for 3D scans](docs/screenshots/pliego-compact.png)

The Spanish edition uses the same profile. Article availability varies by language.

![Spanish edition showing one article about Gemini Agent from Xataka](docs/screenshots/pliego.png)

</details>

## Try it

On macOS or Linux with Git, Python 3.11+ and [pipx](https://pipx.pypa.io/), run the demo in an isolated environment.

```sh
pipx run --spec git+https://github.com/Nicolas-ok/radar-ai.git radar demo
```

Installation needs network access. The demo runs offline with six fictional stories in memory. Press **↓**, **g** and **Enter** to select, save and read a story. Press **q** to quit. Demo actions disappear on exit.

<details>
<summary>Watch the keyboard demo</summary>

![Offline terminal demo showing selection, saving and reading](docs/screenshots/demo-en.gif)
</details>

## Keep it

```sh
pipx install git+https://github.com/Nicolas-ok/radar-ai.git
radar
```

<details>
<summary>Install with Python and Git alone</summary>

```sh
git clone https://github.com/Nicolas-ok/radar-ai.git
cd radar-ai
python3 -m venv .venv
.venv/bin/python -m pip install .
.venv/bin/radar demo
.venv/bin/radar
```

Use `.venv/bin/radar` instead of `radar` in the commands below.
</details>

On first launch, RADAR checks public sources. Press **s** for progress. The first full sync can take a few minutes. Later launches use your archive while due channels refresh. A quiet day can have fewer than ten picks or none. Try `radar week` for the wider selection.

Upgrade with `pipx upgrade radar-lector` or remove with `pipx uninstall radar-lector`. Uninstalling leaves your archive intact. Before upgrading, quit RADAR and back up `~/.radar` (or `$RADAR_HOME`). Version 4.2 migrates the archive on first use. Restore your backup to downgrade.

## Language

RADAR uses Spanish for Spanish locales and English otherwise. It checks the first nonempty value of `LC_ALL`, `LC_MESSAGES` and `LANG`. Switch for one run with `radar --lang en` or `radar --lang es`. Use `--lang auto` to follow the terminal again for that run.

To save a preference, set `language = "en"`, `"es"` or `"auto"` under `[preferences]` in `~/.radar/config.toml` (or `$RADAR_HOME/config.toml`). The command line overrides `RADAR_LANG`, which overrides the file. The interface and curated picks follow your language. Original titles and evidence keep their source language. Both languages share the same votes, saved stories and reading history. No translation service is required.

## How stories earn a place

RADAR can leave space empty. A number without a clear application or a community link without a useful excerpt can stay in the weekly archive. Press `Tab` to browse it. With automatic refresh on, you can read a provisional selection while slower sources finish. Press `s` for channel details.

English excerpts can include a neighboring sentence to explain what changed, quantify a result or preserve a caveat. The [editorial experiment](docs/research/editorial-english.md) documents the limits of this approach. Press `e` to compare a story with the source text.

### Sources

Hacker News and Show HN (through Algolia), GitHub Changelog, Hugging Face, NVIDIA Developer and TechCrunch AI join the existing feeds. Disable individual channels under `[sources]` using `hacker_news`, `show_hn`, `github_log`, `hugging_face`, `nvidia_dev` or `tech_ai` set to `false`. Community links open the discussion. RADAR does not fetch sites submitted by users.

The home view ranks approved research alongside tools, capabilities, applications and discoveries. Initial weights are personal affinity (30), practical use (20), recency (20), estimated impact (15), evidence or source type (10) and community interest (5). These are local heuristics, not quality measurements. A separate pass considers prior reading, votes, repeated topics, publishers and overlapping titles. The front page selects news in the chosen language using feed metadata. Research summaries follow the interface language. The weekly archive keeps original articles in both languages. An announcement or a community post is not evidence that RADAR tested a product.

### Updates

If a later numbered arXiv abstract announces code with a new GitHub or GitLab repository link, a paper you read can return within the ten slots. Open it to see the link and clear the notice. RADAR recognizes common English announcements. It does not monitor or verify repositories.

Ranking favors the last 48 hours, unread stories and topics you voted for, with up to two articles per news outlet. If The Robot Report returns HTTP 403, RADAR requests its public RSS copy from Feedly and shows a source notice. Only the public feed URL is sent, never your profile. Disable feeds individually under `[sources]` with `xataka_ai`, `xataka_robots`, `robot_report` or `willison` set to `false`.

RADAR checks 23 public channels, groups reports about the same work and selects up to ten findings from today and the past week. The first refresh can take a while. Press `s` to inspect source failures and limits. A quiet week can produce a short or empty edition. The editorial day follows Buenos Aires time.

## Keyboard shortcuts

| Key | Action |
| --- | --- |
| ↑ ↓ / Enter | Preview a finding / open the full story |
| e / o | Inspect the evidence / open the original in a browser |
| + / − | Vote to influence future selections |
| g / Tab | Save a story / browse sections |
| / | Search the current list, including original titles |
| s / r | Check channel status / refresh due sources |
| ? / q | Show shortcuts / quit |

`radar --offline` reads the local archive. `radar stats` shows coverage and voting history. Pipe `radar --offline` to another command for plain text. Set `NO_COLOR=1` to disable color.

## Scope and privacy

The default reader uses Python's standard library and local rules. No model or subscription is required. RADAR stores reading history, votes and saved stories in `~/.radar` or `RADAR_HOME`. Public sources see your network requests. Optional models require explicit configuration.

OpenAlex may throttle anonymous requests. Set `OPENALEX_API_KEY` in the environment to use [your own key](https://help.openalex.org/api/authentication/). A persistent HTTP 429 pauses the remaining OpenAlex queries while other sources continue.

Desktop alerts are off by default. They use macOS notifications or Linux `notify-send` when available, with a terminal bell as fallback. Windows is unsupported.

The rules can miss findings and some explanations are specialized. Check the evidence before relying on a claim. See the [evaluation and limitations](docs/research/evaluation.md), [Spanish manual](README.es.md), [architecture](docs/README.md), [security notes](SECURITY.md) and [AGPL-3.0-only license](LICENSE).
