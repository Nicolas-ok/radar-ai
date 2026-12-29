import unittest
from datetime import UTC, datetime
from types import SimpleNamespace

from radar.core import Item
from radar.discovery import lead, score
from radar.practice import essentials
from radar.reader import priority_heading


def card(title, body, key="sample"):
    item = Item(key, "Author", "news", datetime.now(UTC), "", None, title, body)
    decision = SimpleNamespace(primary=item, passage=lead(item), status="eligible")
    return SimpleNamespace(key=key, decision=decision)


class EditorialTips(unittest.TestCase):
    def test_method_before_promotion(self):
        intro = "Watch my free tutorial to learn how to automate AI testing in minutes."
        steps = "The assistant must run the command without supervision. The report must show which tests failed."
        sample = card("How I use AI for testing", intro + " " + steps)
        self.assertEqual(sample.decision.passage, steps)
        self.assertEqual(essentials([sample]), {"sample"})
        promo = card("How I use AI for testing", intro)
        self.assertFalse(essentials([promo]))
        self.assertLess(score(promo, 24, 0, 0, curated=True), score(sample, 24, 0, 0, curated=True))

    def test_language(self):
        en = card(
            "How I use AI for meeting notes",
            "I use AI to turn meeting notes into tasks and track delivery.",
        )
        es = card(
            "Cómo uso IA para minutas",
            "Uso IA para convertir minutas en tareas y seguir la entrega.",
        )
        self.assertEqual(score(en, 24, 0, 0, curated=True), score(es, 24, 0, 0, curated=True))
        self.assertTrue(essentials([es]))
        en = card(
            "How I use AI to test code", "I use AI for testing and debugging in my coding workflow."
        )
        es = card(
            "Cómo uso la IA para probar código",
            "Uso IA para pruebas y depuración en mi flujo de programación.",
        )
        self.assertEqual(score(en, 24, 0, 0, curated=True), score(es, 24, 0, 0, curated=True))

    def test_optional_tier_and_diversity(self):
        a = card(
            "How I use AI for testing",
            "I use AI to turn failure logs into regression tests and flag errors.",
            "a",
        )
        b = card(
            "How I use AI for automated validation",
            "I use AI to turn error reports into automatic checks and flag failures.",
            "b",
        )
        self.assertEqual(essentials([a, b]), {"a"})
        self.assertEqual(priority_heading(0, 4, 0), "También te puede interesar · 4")
        self.assertEqual(priority_heading(1, 5, 1), "También te puede interesar · 4")

    def test_mentions_are_not_instructions(self):
        for body in (
            "An exclusive live demo of how to turn raw notes into images.",
            "Run autonomous agents. Five tips about monitoring and feedback loops.",
            "Our AI is built into the editor. We turned the project around this week.",
            "A long run cost four dollars before the team checked the result.",
        ):
            self.assertFalse(essentials([card("How I use AI for testing", body)]))

    def test_context(self):
        text = "I use an AI assistant for my shared workspace and customer support. It sorts incoming tickets by urgency and flags missing details."
        self.assertEqual(
            lead(card("How I use AI in my shared workspace", text).decision.primary), text
        )

    def test_real_sequence_instead_of_promo_or_setup(self):
        preface = "Try our product today to turn project notes into actionable insights."
        steps = "Our designer asked the AI assistant to create three layouts from a sketch. She then asked it to compare them with our design guide."
        sample = card("How I use AI for images", preface + " " + steps)
        self.assertEqual(sample.decision.passage, steps)
        setup = card(
            "How I use AI for images",
            "Then run the installer, which checks your disk and downloads the files.",
        )
        self.assertFalse(essentials([setup]))

    def test_incidental_ai(self):
        sample = card(
            "Local open source build tool for desktop",
            "I built this compiler with AI. The local tool runs without a server and can compile small apps.",
        )
        self.assertLess(score(sample, 24, 0, 0, curated=True), 50)

    def test_long_practical_articles_can_share_a_category(self):
        guide = card(
            "How I use AI agents",
            "I have written about agents before. 1. Give the assistant a way to run the app and verify the results. 2. Save the steps.",
            "guide",
        )
        tool = card(
            "How I use AI agents from my browser",
            "I use AI agents for editing. - You can review a change; - You can publish from your phone; - You can roll back.",
            "tool",
        )
        overview = card(
            "Use cases for AI agents",
            "We cover a range of topics. There are three types of assistants: a specialist, a coordinator and a generalist.",
            "overview",
        )
        self.assertEqual(essentials([guide, tool, overview]), {"guide", "tool", "overview"})
