# Changelog

## 4.5.0

- Essentials now highlights up to three distinct tasks whose excerpts show an action and an outcome or check. The section can be empty. The full edition still has a ten-story limit.
- Prefer concrete steps and adjacent context over promotional introductions. Local Qwen uses the selected excerpt.
- Editorial rules 4.10.0 recognize more Spanish action phrases and reduce the ranking advantage of tutorial announcements.

## 4.4.0

- Prioritize practical AI examples across 35 public channels. Read up to three essentials and seven more picks, with one example per recognized task.
- Optionally translate English news excerpts into Spanish in the background with local Qwen. Press `e` for the original. RADAR adds no prompt templates.

## 4.3.0

### A clearer daily edition

- See unread additions since your previous visit in the same language. Vote feedback explains which topics are affected and when preferences apply.
- Follow a tool from a story with `t`. Open My projects with `m` to see reported changes and the original wording. In Saved, ↻ marks changes since you saved a story.
- Preview findings, limits, sources and test conditions in compact or wide terminals. Code announcements distinguish a planned release from an author-provided link. RADAR does not verify repositories or reproduce results.

### Evidence and reuse

- Editorial rules 4.7.0 keep measurements with their tasks, baselines and conditions. Review the [evaluation and its limits](docs/research/validacion-rad52-57.md).
- Search Today, saved stories and reading history with `/`. Press `y` to copy one story with its context and source. Export selections as links, Markdown or JSON.

### Before upgrading

Close RADAR and back up your profile before running `pipx upgrade radar-lector`. The first launch migrates older archives to schema 10. Existing bookmarks, votes and reading state are preserved. Earlier bookmarks have no retroactive comparison.

## 4.2.0

- Explore six fictional stories offline in English or Spanish, including saving and reading, without creating a profile.
- Track current refresh progress and find another edition when the selected language has no eligible picks.
- Inspect front-page IDs with `radar stats` and trace interactive placement with `radar why ID`. Earlier research candidates are identified separately.
- Archive schema 7 preserves votes, reading history and saved items. Back up the profile before upgrading if you may need to downgrade.
- Recognize feminine and plural forms of “nuevo” in Spanish article selection.

## 4.1.0

Shorter editions, more context in English excerpts and updated bilingual guides.

## 4.0.0

Expanded the daily selection to include technology reporting and developer tools alongside research.
