import unittest
from datetime import UTC, datetime

from radar.core import Decision, Item
from radar.discovery import brief
from radar.i18n import using


def story(title, text="", lang="en", feed="tech_ai"):
    now = datetime.now(UTC)
    item = Item("n", "Test", "news", now, "", None, title, text, feed=feed)
    with using(lang):
        return brief(Decision(item, (item,), "weekly", (), (), text or title, 11, now))


class NewsEnglish(unittest.TestCase):
    def test_availability_beats_rivalry(self):
        body = "North is making the new Finch assistant available to users in Spain and Italy."
        result = story("North’s new Finch assistant takes on other products", body)
        self.assertIn("Spain", result["title"])
        self.assertIn(body, result["evidence"])
        self.assertNotIn("other products", result["title"])

    def test_no_false_launch(self):
        for text in (
            "North is not making Finch available to users in Italy.",
            "North may make Finch available to users in Italy.",
        ):
            self.assertEqual(
                story("Finch may arrive next year", text)["title"], "Finch may arrive next year"
            )

    def test_named_tool(self):
        result = story(
            "Show HN: Finch – Review PRs offline",
            "You can inspect diffs and add inline comments.",
            feed="show_hn",
        )
        self.assertIn("code changes", result["title"])
        self.assertNotIn("diffs", result["summary"])

    def test_intent_is_not_a_test(self):
        title = "Show HN: A robot that physically move a box"
        result = story(title, feed="show_hn")
        self.assertIn("designed to move", result["title"])
        self.assertIn("headline", result["summary"])
        self.assertEqual(result["evidence"], [title])

    def test_unchanged_original_language(self):
        self.assertIn("PRs", story("Finch – Review PRs offline", lang="es")["title"])

    def test_general_example_and_provenance(self):
        text = (
            "Software agents can now run experiments, using the results to decide what to try next. "
            "The tutorial includes a route-planning example. The agent writes a reusable program."
        )
        info = story("Automating complex searches with software agents", text)
        self.assertIn("route planning", info["title"])
        self.assertTrue(all(x in text for x in info["evidence"][1:]))
        self.assertNotIn(
            "route planning",
            story("A preliminary result", text.replace("can now", "cannot"))["title"],
        )

    def test_full_rss_article(self):
        from radar.feeds import _parse

        body = b"""<rss xmlns:c="urn:test"><channel><item><title>Tools for testing code</title><link>https://github.blog/changelog/demo/</link><pubDate>Mon, 14 Dec 2026 10:00:00 GMT</pubDate><description>Details.</description><c:encoded>Details. This feature runs in a public preview.</c:encoded></item></channel></rss>"""
        self.assertIn("public preview", _parse("github_log", body).items[0].text)

    def test_region_list_with_articles(self):
        result = story(
            "New tools for writers",
            "Elm is making its new editor available to users in the UK, Ireland, and France.",
        )
        self.assertIn("3 markets", result["title"])
        self.assertIn("Ireland", result["summary"])

    def test_unrelated_example_does_not_support_a_claim(self):
        text = "Coding agents can run experiments. This post does not cover a delivery-routing example."
        self.assertEqual(story("A new experiment", text)["title"], "A new experiment")

    def test_random_labels_and_generalization(self):
        from radar.castellano import edition_brief
        from tests.test_quality import finding

        with using("en"):
            for lead in ("With random labels, ", ""):
                info = edition_brief(
                    finding(
                        lead
                        + "Validation accuracy increased from 31% to 57%. Independent test accuracy remained near chance."
                    )
                )
                self.assertEqual("random" in info["summary"].lower(), bool(lead))
                self.assertIn("guess", info["title"])

    def test_action_over_teaser(self):
        info = story(
            "What's next for Meadow?",
            "Meadow now lets designers compare two drafts side by side. It marks changes in blue.",
        )
        self.assertEqual(info["title"], "Meadow now lets designers compare two drafts side by side")
        self.assertIn("marks changes", info["summary"])

    def test_does_not_remove_a_limit(self):
        copy = story(
            "What's next for Meadow?",
            "Meadow now lets designers compare two drafts, but only in the paid preview.",
        )
        self.assertEqual(copy["title"], "What's next for Meadow?")

    def test_no_unsupported_experiment(self):
        info = story(
            "Evaluating forecasts",
            "Software agents can run experiments. A route-planning example failed because the inputs were missing.",
        )
        self.assertEqual(info["title"], "Evaluating forecasts")

    def test_select_useful_sentence(self):
        text = "We are excited to share our latest work. Garden lets designers export sketches without leaving their editor."
        result = story("Garden adds export support", text)
        self.assertTrue(result["summary"].startswith("Garden lets"))
        self.assertIn(result["summary"], result["evidence"])

    def test_keep_release_limit(self):
        text = "This is a limited preview for paid accounts only. Garden lets designers export sketches without leaving their editor."
        result = story("Garden adds export support", text)
        self.assertIn("paid accounts only", result["summary"])

    def test_imperative(self):
        result = story("Show HN: Arbor – Track running jobs from your phone", feed="show_hn")
        self.assertEqual(result["title"], "Arbor lets you track running jobs from your phone")

    def test_compound_adjective_is_not_an_instruction(self):
        title = "Finch – Open-source editor for short videos"
        self.assertEqual(story(title, feed="show_hn")["title"], title)

class PlainOperations(unittest.TestCase):
    def test_two_tasks_and_original_proof(self):
        title = "Warehouse robots do two jobs at one site"
        text = "At North Yard, identical mobile manipulators are handling both truck unloading and palletization."
        result = story(title, text)
        self.assertEqual(result["headline"], "Robots unload trucks and stack goods on pallets at North Yard")
        self.assertIn("unload trucks", result["summary"])
        self.assertIn("stack goods on pallets", result["summary"])
        self.assertIn(text, result["evidence"])
        for caveat in (" in simulation only.", "—but only in trials.", " at reduced speed."):
            limited = text[:-1] + caveat
            self.assertEqual(story(title, limited)["summary"], limited)

    def test_other_tasks_keep_location_and_no_claim_of_speed(self):
        text = "At East Depot, robots perform both package sorting and container loading."
        result = story("A depot puts robots to work", text)
        self.assertEqual(result["headline"], "Robots sort packages and load containers at East Depot")
        self.assertEqual(result["evidence"][-1], text)
