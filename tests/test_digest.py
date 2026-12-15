import unittest
from datetime import UTC, datetime

from radar.core import Item
from radar.editorial import decide
from radar.preferences import topics


class Digest(unittest.TestCase):
    def test_news_is_not_a_paper(self):
        now = datetime.now(UTC)
        item = Item(
            "1",
            "Xataka",
            "news",
            now,
            "https://www.xataka.com/robotica-e-ia/prueba",
            None,
            "Un robot aprende a clasificar envases en una planta",
            "La máquina separa envases de distintos tamaños mediante una cámara y dos brazos articulados.",
            feed="xataka_robots",
        )
        self.assertEqual(decide([item], now)[0].status, "weekly")

    def test_cross_language(self):
        item = Item(
            "2", "Example", "news", None, "", None, "Un humanoide mueve cajas en el almacén", ""
        )
        self.assertIn("Robótica", topics(item))

    def test_specific_quote_and_incidental_mention(self):
        from dataclasses import replace

        now = datetime.now(UTC)
        lead = "Hace un año era difícil imaginar un cambio así en los talleres locales."
        quote = "Los robots ordenan piezas de cerámica sin tocar los bordes más delicados."
        item = Item(
            "3",
            "Xataka",
            "news",
            now,
            "https://www.xataka.com/industria/taller",
            None,
            "Los robots ordenan piezas de cerámica en talleres locales",
            lead + " " + quote,
            feed="xataka_robots",
        )
        self.assertEqual(decide([item], now)[0].passage, quote)
        for other in (
            replace(item, title="El barrio estrena una nueva plaza central"),
            replace(item, url="https://example.org/taller"),
            replace(item, feed="untrusted"),
        ):
            self.assertEqual(decide([other], now)[0].status, "reject")

    def test_feed_footer_cannot_be_the_excerpt(self):
        now = datetime.now(UTC)
        title = "Industrial robots sort fragile parts in small warehouses"
        quote = "Optical sensors guide the gripper when an object starts to slip."
        item = Item(
            "4",
            "The Robot Report",
            "news",
            now,
            "https://www.therobotreport.com/sorting/",
            None,
            title,
            quote + " The post " + title + " appeared first on Example.",
            feed="robot_report",
        )
        self.assertEqual(decide([item], now)[0].passage, quote)
