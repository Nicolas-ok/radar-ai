# RADAR

[Leer en castellano](README.es.md) · [Tests](https://github.com/Nicolas-ok/radar-ai/actions/workflows/ci.yml) · [Editorial evaluation](docs/evaluation.md)

**An English and Spanish terminal reader for AI research.** Browse a short edition, read what changed and press `e` to check the source passage. Original passages stay in the language of the paper.

![RADAR showing nine research findings from the week and the limits of a steel design study](docs/pliego-en.png)

*An actual weekly edition reopened offline. Ten of thirteen channels responded. No new finding qualified that day.*

## Try it

On macOS or Linux with Git, Python 3.11+ and [pipx](https://pipx.pypa.io/), run the demo in an isolated environment.

```sh
pipx run --spec git+https://github.com/Nicolas-ok/radar-ai.git radar demo
```

Installation needs network access. The demo itself runs offline, uses fictional studies and leaves your profile untouched. Press **↓** to select the robot study, **Enter** to read it, **e** to inspect the evidence and **q** to quit.

<details>
<summary>Read the fictional robot study</summary>

![Demo showing the result, relevance, possible use and limits of a simulated robot experiment](docs/demo.png)

The robot completed 78% of simulated tasks compared with 46% for the baseline. The authors did not test a physical robot. RADAR keeps that distinction visible.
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

## Language

RADAR uses Spanish for Spanish locales and English otherwise. It checks the first nonempty value of `LC_ALL`, `LC_MESSAGES` and `LANG`. Switch for one run with `radar --lang en` or `radar --lang es`. Use `--lang auto` to follow the terminal again for that run.

To save a preference, set `language = "en"`, `"es"` or `"auto"` under `[preferences]` in `~/.radar/config.toml` (or `$RADAR_HOME/config.toml`). The command line overrides `RADAR_LANG`, which overrides the file. Both languages share the same votes, saved stories and reading history. No translation service is required.

## Discovery in 4.0

Hacker News and Show HN (through Algolia), GitHub Changelog, Hugging Face, NVIDIA Developer and TechCrunch AI join the existing feeds. Disable individual channels under `[sources]` using `hacker_news`, `show_hn`, `github_log`, `hugging_face`, `nvidia_dev` or `tech_ai` set to `false`. Community links open the discussion. RADAR does not fetch sites submitted by users.

The home view ranks approved research alongside tools, capabilities, applications and discoveries. Initial weights are personal affinity (30), practical use (20), recency (20), estimated impact (15), evidence or source type (10) and community interest (5). These are local heuristics, not quality measurements. A separate pass considers prior reading, votes, repeated topics, publishers and overlapping titles. The front page selects news in the chosen language using feed metadata. Research summaries follow the interface language. The weekly archive keeps original articles in both languages. An announcement or a community post is not evidence that RADAR tested a product.

## A first edition

On first launch, the interactive reader can show reviewed news while slower sources finish. Ranking favors the last 48 hours, unread stories and topics you voted for, with up to two articles per news outlet. If The Robot Report returns HTTP 403, RADAR requests its public RSS copy from Feedly and shows a source notice. Only the public feed URL is sent, never your profile. Disable feeds individually under `[sources]` with `xataka_ai`, `xataka_robots`, `robot_report` or `willison` set to `false`.

RADAR checks 23 public channels, groups reports about the same work and selects up to ten findings from today and the past week. The first refresh can take a while. Press `s` to inspect source failures and limits. A quiet week can produce a short or empty edition. The editorial day follows Buenos Aires time.

| Key | Action |
| --- | --- |
| ↑ ↓ / Enter | Preview a finding / open the full story |
| e / o | Inspect the evidence / open the original in a browser |
| + / − | Vote to influence future selections |
| g / Tab | Save a story / browse sections |
| / | Search the current list, including original titles |
| ? / q | Show shortcuts / quit |

`radar --offline` reads the local archive. `radar stats` shows coverage and voting history. Pipe `radar --offline` to another command for plain text. Set `NO_COLOR=1` to disable color.

## Scope and privacy

The default reader uses Python's standard library and local rules. No model or subscription is required. RADAR stores reading history, votes and saved stories in `~/.radar` or `RADAR_HOME`. Public sources see your network requests. Optional models require explicit configuration.

OpenAlex may throttle anonymous requests. Set `OPENALEX_API_KEY` in the environment to use [your own key](https://help.openalex.org/api/authentication/). A persistent HTTP 429 pauses the remaining OpenAlex queries while other sources continue.

Desktop alerts are off by default. They use macOS notifications or Linux `notify-send` when available, with a terminal bell as fallback. Windows is unsupported.

The rules can miss findings and some explanations are specialized. Check the evidence before relying on a claim. See the [evaluation and limitations](docs/evaluation.md), [Spanish manual](README.es.md), [architecture](ARCHITECTURE.md), [security notes](SECURITY.md) and [AGPL-3.0-only license](LICENSE).
