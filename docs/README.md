# How RADAR works

[User guide](guide.md) · [Guía en español](guide.es.md) · [Quick start](../README.md)

1. Public feeds supply articles and research. A local SQLite archive stores source records and refresh status. A successful request can still carry a notice about incomplete data.
2. The reader evaluates the available text, applies language and editorial checks, ranks eligible stories using local preferences and fills remaining space from the week. Ten is a ceiling. Votes influence future rankings without guaranteeing a place.
3. The interactive reader records the ordered edition separately by date and language. A research candidate in an older archive is not evidence that a reader saw it. Voting, opening and saving are separate actions.
4. The offline demo passes fictional articles and a study through the same selection code, using an in-memory database. It cannot predict live coverage.

## Verify a selection

Run `radar --offline --lang en` and `radar --lang en stats` against the same profile. Use `radar --lang en why ID` with a listed identifier. Rankings can change after votes or a refresh. The evidence screen retains original text. A short excerpt may miss qualifications in the full article.

## Historical work

These documents describe earlier experiments and design decisions. Their source counts, commands and measurements apply to their original versions.

- [Architecture](research/ARCHITECTURE.md) · [Product](research/PRODUCT.md) · [CLI research](research/INVESTIGACION_CLI.md)
- [Editorial criteria](research/EDITORIAL.md) · [English excerpts](research/editorial-english.md)
- [Evaluation](research/evaluation.md) · [Validation](research/VALIDATION.md) · [Spanish reference](research/manual-es.md)

[Installation](../README.md) · [Contributing](../CONTRIBUTING.md)
