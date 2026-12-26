# RADAR

[Español](README.es.md) · [User guide](docs/guide.md) · [Releases](https://github.com/Nicolas-ok/radar-ai/releases)

A daily briefing on practical AI workflows, tools and research in your terminal. Up to three practical examples of distinct tasks lead the edition when available. Optional [local translation](docs/guide.md#local-translation) makes English excerpts available in Spanish. RADAR checks 35 public channels and picks **up to 10 stories**. Some mornings you’ll get three. When you reach the last one, you’re done.

![RADAR ranks practical AI stories, adjusts topic preferences after a vote and shows the source before saving a story](docs/screenshots/radar-4.5-reddit.gif)

## Try it

On macOS or Linux, you’ll need Python 3.11+, Git and [pipx](https://pipx.pypa.io/).

```sh
pipx run --spec git+https://github.com/Nicolas-ok/radar-ai.git radar demo
```

The first download needs a connection. The demo runs offline with six fictional stories and leaves no profile behind. Use the arrow keys to preview a story, Enter to read it and `q` to quit.

## Install

```sh
pipx install git+https://github.com/Nicolas-ok/radar-ai.git
radar
```

The first refresh can take a few minutes. Press `s` to check which sources have responded. After that, you can read the local archive while RADAR checks for updates.

## Reading an edition

**●** marks unread stories added since your last visit. Votes change the priority of a story’s topics in future selections. A downvote won’t penalize the source.

| Key | Action |
| --- | --- |
| `e` / `o` | Check the evidence or open the original |
| `+` / `-` | Vote and see which topics the vote affects |
| `g` / `Tab` | Save a story or browse sections. In Saved, ↻ marks changes since saving |
| `/` | Search the list. In Today, results also include saved and previously read stories |
| `t` / `m` | Follow a tool while reading or check your projects from Today |
| `y` | Copy the story with its source and any available context and limits |
| `b` / `?` | Go back or see all shortcuts |

## From the shell

```sh
radar week                     # Browse the past seven days
radar --offline                # Read without refreshing
radar saved --links            # Print saved URLs
radar --offline --format json  # Export the current selection
```

RADAR stores your votes, reading history and saved stories locally in SQLite. Public feeds receive requests when you refresh. The default reader needs no account, API key or language model.

[Setup and configuration](docs/guide.md) · [How stories are selected](docs/guide.md#how-stories-earn-a-place) · [Profile and backups](docs/guide.md#scope-and-privacy) · [Changes](CHANGELOG.md) · [Contributing](CONTRIBUTING.md) · [Security](SECURITY.md) · [AGPL-3.0](LICENSE)
