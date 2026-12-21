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

## Your morning in five minutes

| To... | In RADAR |
| --- | --- |
| Catch up | Look for **●** beside unread stories added since your last visit. Use **↑ ↓** to preview without marking a story read. |
| Check a claim | Press **Enter** to read and **e** for evidence. The preview includes test conditions when the full quote fits. A promised code release and a repository link have separate labels. |
| Follow a tool | Press **t** while reading, then **m** from Today to see reported changes. **◆** marks unread or updated matches. |
| Find a story again | **g** saves it. In Saved, **↻** marks revisions since saving. From Today, **/** searches the edition, saved stories and reading history. **b** clears the search. |
| Share the finding | **y** copies plain text with available context, limits, date, source and original link. Your votes and reading state stay private. |
| Shape future editions | Vote with **+ / −**. The feedback explains which topics are affected. **d** undoes the last vote or save. |

For scripts, [export the selection](#export-the-selection) as JSON or Markdown, or print only the links.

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

Upgrade with `pipx upgrade radar-lector` or remove with `pipx uninstall radar-lector`. Uninstalling leaves your archive intact. Before upgrading, quit RADAR and back up your [profile directories](#scope-and-privacy). The first launch upgrades older archives to schema 10. Restore your backup to downgrade.

## Language

RADAR uses Spanish for Spanish locales and English otherwise. It checks the first nonempty value of `LC_ALL`, `LC_MESSAGES` and `LANG`. Switch for one run with `radar --lang en` or `radar --lang es`. Use `--lang auto` to follow the terminal again for that run.

Run `radar --lang en --bilingual` to include Spanish and English originals while keeping the interface in English. Set `bilingual = true` under `[preferences]` to remember this choice. Excerpts retain the source language. The editorial filters and ten-story limit still apply.

To save a preference, set `language = "en"`, `"es"` or `"auto"` under `[preferences]` in your [profile’s config.toml](#scope-and-privacy). The command line overrides `RADAR_LANG`, which overrides the file. The interface and curated picks follow your language. Original titles and evidence keep their source language. Both languages share the same votes, saved stories and reading history. No translation service is required.

## How stories earn a place

Press **+** or **−** to raise or lower the priority of a story’s topics. Each vote is shared across recognized topics. The source keeps its weight. Affinity changes when you vote and applies to the next selection, which can happen today. Already assigned slots stay in place. If personalization is off or no topic is recognized, RADAR records the vote without adjusting affinity. Press **i** to inspect topics and editorial criteria or **d** to undo the last vote or save.

RADAR can leave space empty. A number without a clear application or a community link without a useful excerpt can stay in the weekly archive. Press `Tab` to browse it. With automatic refresh on, you can read a provisional selection while slower sources finish. Press `s` for channel details.

English excerpts can include a neighboring sentence to explain what changed, quantify a result or preserve a caveat. The [editorial experiment](docs/research/editorial-english.md) documents the limits of this approach. Press `e` to compare a story with the source text.

### Sources

Hacker News and Show HN (through Algolia), GitHub Changelog, Hugging Face, NVIDIA Developer and TechCrunch AI join the existing feeds. Disable individual channels under `[sources]` using `hacker_news`, `show_hn`, `github_log`, `hugging_face`, `nvidia_dev` or `tech_ai` set to `false`. Community links open the discussion. RADAR does not fetch sites submitted by users.

The home view ranks approved research alongside tools, capabilities, applications and discoveries. Initial weights are personal affinity (30), practical use (20), recency (20), estimated impact (15), evidence or source type (10) and community interest (5). These are local heuristics, not quality measurements. A separate pass considers prior reading, votes, repeated topics, publishers and overlapping titles. The front page selects news in the chosen language using feed metadata. Research summaries follow the interface language. The weekly archive keeps original articles in both languages. An announcement or a community post is not evidence that RADAR tested a product.

### Updates

If a later numbered arXiv abstract announces code with a new GitHub or GitLab repository link, a paper you read can return within the ten slots. Open it to see the link and clear the notice. Reading and Evidence distinguish a planned code release from a repository link supplied by the authors. Plans alone never trigger an alert. RADAR recognizes common English announcements. It does not monitor or verify repositories.

Ranking favors the last 48 hours, unread stories and topics you voted for, with up to two articles per news outlet. If The Robot Report returns HTTP 403, RADAR requests its public RSS copy from Feedly and shows a source notice. Only the public feed URL is sent, never your profile. Disable feeds individually under `[sources]` with `xataka_ai`, `xataka_robots`, `robot_report` or `willison` set to `false`.

RADAR checks 23 public channels, groups reports about the same work and selects up to ten findings from today and the past week. The first refresh can take a while. Press `s` to inspect source failures and limits. A quiet week can produce a short or empty edition. The editorial day follows Buenos Aires time.

In Saved, ↻ marks changes since you saved a story. Select it to see the difference. For versioned publications, RADAR flags a different version or a withdrawal. Earlier saves remain available without a retroactive comparison.

The front page compares the selection with the last edition you opened in the same language. ● marks each unread addition, including older stories from this week. When space permits, the preview shows editorial context without repeating the summary. In My projects, arrows connect up to three observed versions of the same work.

## Follow projects

Open a story with Enter and press `t` to follow the suggested name below the title. Press again to unfollow. Use ← and → (or `[` and `]`) to choose another phrase from the original title.

Press `m` on the front page to see your projects. Press `+` to follow or `-` to remove, type a name and press Enter. Press `b` to return. ◆ marks unread or updated matches and ◇ marks read matches. When space allows, the preview shows changes, personal relevance and suggested checks where applicable.

When a followed tool’s excerpt describes a change, My projects shows the original sentence alongside the type of update. Previews are distinguished from available features. Following a project does not change the front page ranking.

Run `radar watch "My project"`, check `radar projects` and remove a name with `radar unwatch "My project"`. These commands read the local archive. Run `radar sync` to refresh it.

The report matches whole phrases in original titles of approved or withdrawn stories published in the last 30 days. Watches leave votes and ranking unchanged. The report and story detail suggest checks or experiments based on selected English and Spanish compatibility and feature announcements or code releases. These heuristics can misread announcements. RADAR does not run the tools.

## Keyboard shortcuts

| Key | Action |
| --- | --- |
| ↑ ↓ / Enter | Preview a finding / open the full story |
| u | Toggle read or unread in the list, story or evidence view |
| e / o | Inspect the evidence / open the original in a browser |
| y | Copy the selected story with available context, limits and source from the list, reading or evidence view. Requires macOS or Linux with wl-copy, xclip or xsel. |
| + / − | Vote to influence future selections |
| g / Tab | Save a story / browse sections |
| / | Search the current list. Today also includes saved and read stories from any date, without duplicates |
| s / r | Check channel status / refresh due sources |
| ? / q | Show shortcuts / quit |

`radar --offline` reads the local archive. `radar stats` shows coverage and voting history. Pipe `radar --offline` to another command for plain text. Set `NO_COLOR=1` to disable color.

## What changed and how it was tested

When RADAR observes a revision of the same work, or the same URL without a work identifier, the story highlights version, title or text changes. Press **e** to inspect the earlier source and the first textual difference. A wording change need not imply a different result.

Where available, a short original quote highlights hardware, quantization, testing conditions or robot control. These are source claims. RADAR does not infer minimum requirements or verify videos. JSON includes nullable `revision` and `conditions` fields. Project hints distinguish reported issues, announced fixes and compatibility changes when explicit in the original title. Check the cited source before upgrading.

Editorial rules 4.7.0 keep measurements with their tasks, baselines and test conditions when recognized. They distinguish measured results from projections. [Validation notes in Spanish](docs/research/validacion-rad52-57.md) cover the cases recovered and the limits of the evaluation.

Grouping rules account for differences in versions, measurements and test settings before grouping similar stories. Older decisions remain in the archive. When a group splits, the branch retaining the original key keeps its read state, vote and bookmark. Editorial checks and the ten-story ceiling still apply.

## Plain text and links

```sh
radar --plain
radar saved --links
radar --offline --plain --links > edition.txt
```

`--plain` prints the selection and exits even in an interactive terminal. `--links` prints one original URL per line, skipping missing or invalid URLs. Combine both flags to include each URL under its story or show when it is unavailable. Both flags work with today’s edition, `week`, `saved`, `follow` and `demo`. Demo links are fictional.

The current query can differ from the last front page you opened. It does not reserve slots or mark stories as read. Add `--offline` to use only the local archive.

The selected row reverses your terminal’s colors. `NO_COLOR=1` keeps keyboard navigation without styling. Press **e** to see whether the feed supplied only a title or included text, which may be an excerpt. Saving a story does not download the entire site. If **o** cannot launch the browser, RADAR shows the evidence so you can copy the link. Press **b** to return to your previous position.

## Export the selection

```sh
radar --offline --format markdown > edition.md
radar --offline saved --format json > saved.json
radar --offline saved --format markdown --include-text > reading.md
```

Use `--format` instead of `--links` or `--plain` with today’s edition, `week`, `saved`, `follow` or `demo`. Markdown preserves available context and limitations. JSON provides `schema_version`, language, view, a demo flag and an ordered `stories` array, empty when there are no results. Neither format includes votes or profile identifiers.

Add `--include-text` for the primary source text available locally. This may be an excerpt. In JSON, `source_text` is null for title-only items. Use `--offline` to keep the query offline. Marking an item read with **u** acknowledges pending code announcements. Marking it unread does not restore the announcement.

## Scope and privacy

`RADAR_HOME` takes precedence for both configuration and data. Otherwise existing `~/.radar` profiles stay in place. For new profiles with an absolute `XDG_CONFIG_HOME` or `XDG_DATA_HOME`, RADAR stores `config.toml` in `$XDG_CONFIG_HOME/radar` and the archive and reader state in `$XDG_DATA_HOME/radar`. Missing paths default to `~/.config/radar` and `~/.local/share/radar` respectively. Without XDG or an existing profile, the default remains `~/.radar`. No files are moved.

The default reader uses Python's standard library and local rules. No model or subscription is required. RADAR stores reading history, votes and saved stories in the local profile. Public sources see your network requests. Optional models require explicit configuration.

OpenAlex may throttle anonymous requests. Set `OPENALEX_API_KEY` in the environment to use [your own key](https://help.openalex.org/api/authentication/). A persistent HTTP 429 pauses the remaining OpenAlex queries while other sources continue.

Desktop alerts are off by default. They use macOS notifications or Linux `notify-send` when available, with a terminal bell as fallback. Windows is unsupported.

The rules can miss findings and some explanations are specialized. Check the evidence before relying on a claim. See the [evaluation and limitations](docs/research/evaluation.md), [Spanish manual](README.es.md), [architecture](docs/README.md), [security notes](SECURITY.md) and [AGPL-3.0-only license](LICENSE).
