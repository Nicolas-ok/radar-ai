import unittest

from tests.test_news_english import story


class EvidenceFirst(unittest.TestCase):
    def test_unfamiliar_action_and_limit(self):
        head = "What's new for map makers?"
        action = "Map makers can stitch scans into a single image."
        limit = "However, the feature is limited to desktop accounts."
        b = story(head, "Welcome to our newsletter. " + action + " " + limit)
        self.assertIn(action, b["summary"])
        self.assertIn(limit, b["summary"])
        self.assertIn(limit, " ".join(b["evidence"]))

    def test_no_rewrite_on_contradiction(self):
        head = "A new way to track forests"
        text = "Elm is making a new map available to users in France. However, the rollout has been suspended."
        b = story(head, text)
        self.assertEqual(b["title"], head)
        self.assertIn("suspended", b["summary"])

    def test_sentence_boundaries(self):
        text = "The U.S. Census Bureau published neighborhood maps. These maps show how homes changed since 2018."
        b = story("Neighborhood maps in the U.S.", text)
        self.assertIn("U.S. Census Bureau", b["summary"])

    def test_new_verb_without_a_template(self):
        action = "Tactile tiles guide visitors through dark galleries."
        b = story("A closer look at tactile tiles", "Welcome to the newsletter. " + action)
        self.assertEqual(b["summary"], action)

    def test_heading_not_a_sentence(self):
        text = "Photo by Studio. An audio guide narrates each stage of the journey."
        b = story("Behind the audio guide", text)
        self.assertNotIn("Photo by", b["summary"])

    def test_no_incomplete_condition(self):
        text = "The library indexes archived scores. This works only for scores written after 1990."
        b = story("How the library indexes scores", text)
        self.assertIn("only", b["summary"])

    def test_keep_original_numbers(self):
        text = "A telescope tracked 12 new moons. Six are still awaiting confirmation."
        b = story("Moons discovered", text)
        self.assertIn("12", b["summary"])
        self.assertIn("Six", b["summary"])

    def test_long_headline_uses_supported_clause(self):
        t = "A closer look at the new edition: A pocket printer now prints photographs without ink"
        b = story(
            t, "A pocket printer now prints photographs without ink. It uses thermal paper instead."
        )
        self.assertEqual(b["title"], "A pocket printer now prints photographs without ink")

    def test_keep_headline_qualification(self):
        t = "Early results in mice only: A new treatment restores hearing after exposure to loud noises"
        self.assertEqual(
            story(t, "In lab tests, some animals regained their hearing after treatment.")["title"],
            t,
        )

    def test_unrelated_limit_not_attached(self):
        b = story(
            "A new tool for designers",
            "The editor exports full drawings in three file formats. Our newsletter is available only to members.",
        )
        self.assertNotIn("newsletter", b.get("limit", ""))

    def test_fixed_subject_does_not_need_new_templates(self):
        b = story(
            "What's new in Oak?",
            "Oak unifies calendar entries across devices. You can switch devices without missing a reminder.",
        )
        self.assertEqual(b["title"], "Oak unifies calendar entries across devices")

    def test_dependent_subtitle_is_not_a_headline(self):
        title = "New instruments for visualizing airflow: Built from lessons we learned across the whole team"
        b = story(
            title, "Lessons we learned across the whole team changed how we built our instruments."
        )
        self.assertEqual(b["title"], title)

    def test_limited_followup_retained(self):
        b = story(
            "Pine lets designers share documents",
            "Pine lets designers share documents. For now, sharing requires a paid plan.",
        )
        self.assertIn("paid plan", b["summary"] + " " + b.get("limit", ""))

    def test_keep_antecedent_with_number(self):
        from types import SimpleNamespace

        from radar.extract import refine

        a = "A city launched two recycling programs."
        b = "They reached 75% of local households."
        info = dict(summary=b)
        refine(SimpleNamespace(title="City recycling programs", text=a + " " + b), info)
        self.assertEqual(info["summary"], a + " " + b)

    def test_dont_skip_restrictions_for_action(self):
        title = "A new way to share files"
        text = "This tool works only in a paid preview. It lets developers transfer files while travelling."
        self.assertIn("paid preview", story(title, text)["summary"])

    def test_adjacent_context_precedes_other_attractive_matches(self):
        from types import SimpleNamespace

        from radar.extract import refine

        a = "City teams tested a new tool for sorting glass."
        b = "It reduced sorting time by 25%."
        other = (
            "The tool for sorting glass uses several different sensors inside the conveyor belt."
        )
        info = dict(summary=b)
        refine(
            SimpleNamespace(title="A new tool for sorting glass", text=other + " " + a + " " + b),
            info,
        )
        self.assertEqual(info["summary"], a + " " + b)

    def test_subtitle_retains_original_subject(self):
        t = "Is Orion ready for the next generation of musicians? More than 500 schools have signed up for music lessons"
        self.assertEqual(
            story(
                t,
                "More than 500 schools have signed up for music lessons to participate in testing Orion.",
            )["title"],
            t,
        )

    def test_preserve_specific_result(self):
        from types import SimpleNamespace

        from radar.extract import refine

        before = "It reduced processing costs by more than half."
        info = dict(summary=before)
        refine(
            SimpleNamespace(
                title="Processing costs",
                text="The processing costs are a problem for many of the teams taking part in this experiment. "
                + before,
            ),
            info,
        )
        self.assertIn(before, info["summary"])

    def test_no_contextless_title(self):
        t = "FieldPad in detail for teachers: Build, query and troubleshoot maps on a computer for any city"
        self.assertEqual(
            story(t, "People use FieldPad to query and troubleshoot maps on a computer.")["title"],
            t,
        )

    def test_dont_drop_named_project(self):
        tit = (
            "Blueberry: A compact desktop editor that keeps documents on your own personal computer"
        )
        self.assertEqual(
            story(tit, "The desktop editor keeps documents on a personal computer for students.")[
                "title"
            ],
            tit,
        )

    def test_no_extraneous_spaces(self):
        t = "A new collaboration between two cities"
        x = "Lisbon , Madrid and Paris opened their public data catalogs ."
        b = story(t, x)
        self.assertEqual(
            b["summary"], "Lisbon, Madrid and Paris opened their public data catalogs."
        )
        self.assertIn(x, b["evidence"])

    def test_opinion_is_not_an_access_limit(self):
        from types import SimpleNamespace

        from radar.extract import guard

        first = "The new instruments are already in use."
        info = dict(summary=first, evidence=["Instruments", first])
        guard(SimpleNamespace(text=first + " But some people prefer a different sound."), info)
        self.assertNotIn("limit", info)

    def test_no_replace_specific_question_with_background(self):
        from types import SimpleNamespace

        from radar.extract import refine

        q = "But did you know you can use a telescope to observe the moon?"
        info = dict(summary=q)
        refine(
            SimpleNamespace(
                title="A telescope at home", text="Many people own a telescope at home. " + q
            ),
            info,
        )
        self.assertEqual(info["summary"], q)


class ContextWindows(unittest.TestCase):
    def test_restore_missing_subject_from_neighbor(self):
        first = "A ceramic membrane removes salt from water without a pump."
        second = "The technique could supply drinking water to remote islands."
        info = story("Drinking water for remote islands", first + " " + second)
        self.assertEqual(info["summary"], first + " " + second)
        self.assertIn(first, " ".join(info["evidence"]))

    def test_pair_headline_echo_with_detail(self):
        first = "A portable camera tracks butterflies in gardens."
        detail = "The camera records wing patterns without trapping the insects."
        info = story("Portable camera tracks butterflies in gardens", first + " " + detail)
        self.assertIn(detail, info["summary"])

    def test_unrelated_and_incomplete_details(self):
        first = "A portable camera tracks butterflies in gardens."
        for tail in ("A submarine maps coral reefs on the ocean floor.", "The camera records"):
            info = story("Portable camera tracks butterflies in gardens", first + " " + tail)
            self.assertNotIn(tail, info["summary"])

    def test_no_caption_in_context(self):
        title = "Rail tunnel construction could begin next spring"
        caption = "Photo credit: Designers present plans for a rail tunnel."
        fact = "The project could begin next spring after a public hearing."
        self.assertNotIn("credit:", story(title, caption + " " + fact)["summary"])

    def test_preserve_setup_before_qualified_followup(self):
        first = "A ferry crossed the lake in January."
        detail = "Few figures are public, but the journey lasted six hours."
        result = story("A ferry crossed the lake in January", first + " " + detail)
        self.assertIn(first, result["summary"])
        self.assertIn(detail, result["summary"])

    def test_do_not_inherit_an_unrelated_intro(self):
        text = "Local farmers grow vegetables and fruit for school lunches. "
        fact = "A teacher shows farmers how to test their soil with a camera."
        self.assertEqual(story("Farmers test soil with a camera", text + fact)["summary"], fact)

    def test_measurement_can_extend_an_already_useful_sentence(self):
        first = "A municipal ferry runs on batteries charged from the dock while passengers board."
        second = "The ferry carries 30 bicycles on each trip."
        info = story("A battery ferry starts service", first + " " + second)
        self.assertIn("30 bicycles", info["summary"])
        self.assertIn(first, info["summary"])

    def test_no_unrelated_counter_or_repeated_introduction(self):
        first = "A field laboratory records the songs of birds on the island."
        other = "In another study, 30 mice learned to recognize shapes."
        from radar.extract import select

        self.assertNotIn(other, select("Field laboratory records birds", first + " " + other))

    def test_avoid_solely_generic_opener(self):
        intro = "Every minute matters in a workshop."
        action = "A ceiling camera records each repair so mechanics can check past work."
        info = story("Recording repairs", intro + " " + action)
        self.assertIn(action, info["summary"])

    def test_unrelated_advertisement_does_not_gain_figures(self):
        lead = "Bright offers a dashboard to manage computers at work."
        ad = "Bright helps 85,000 organizations manage computers for less."
        from types import SimpleNamespace

        from radar.extract import context_window

        info = dict(title="Bright at work: How teams build small clusters", summary=lead, evidence=[lead])
        context_window(SimpleNamespace(title=info["title"], text=lead + " " + ad), info)
        self.assertEqual(info["summary"], lead)

    def test_preserve_original_uncertainty(self):
        fact = "Researchers found that a thin film traps droplets without moving parts."
        possibility = "The technique might help farmers collect water from fog."
        result = story("Farmers might collect water from fog", fact + " " + possibility)
        self.assertIn(fact, result["summary"])
        self.assertIn("might", result["summary"])
