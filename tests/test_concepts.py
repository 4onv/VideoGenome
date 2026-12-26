"""Local concept comparison and replay of the actual composed frame schedule."""
from __future__ import annotations

import json
import unittest
from unittest.mock import patch

from videogenome import concepts, direct, film
from videogenome.compiler import ProductionError

BRIEF = "Explain how the willow grows. Roots take up water, buds open and leaves catch the light."


class ConceptTests(unittest.TestCase):
    def test_compare_does_not_call_a_writer_save_a_template_or_approve_the_result(self) -> None:
        with patch.object(direct, "storyboard", side_effect=AssertionError), \
                patch.object(direct, "save", side_effect=AssertionError):
            comparison = concepts.compare(BRIEF)
        self.assertEqual(comparison, json.loads(json.dumps(concepts.compare(BRIEF), allow_nan=False)))
        self.assertEqual(comparison["brief_sha256"], direct._digest(BRIEF))
        self.assertFalse(comparison["reviewed"])
        self.assertIsNone(comparison["seconds"])
        self.assertFalse(comparison["note"])
        options = comparison["concepts"]
        self.assertEqual(len(options), 3)
        self.assertEqual(len({c["fingerprint"] for c in options}), 3)
        self.assertEqual(comparison["recommended"], options[0]["arc"])
        self.assertEqual(options[0]["arc"], "how-it-works")
        self.assertIn("Explain", options[0]["reason"])
        for option in options:
            self.assertTrue(option["truth"])
            self.assertTrue(option["avoid"])
            self.assertEqual(option["storyboard"], direct.from_arc(option["arc"], brief=BRIEF))

    def test_changing_the_look_energy_and_delivery_shape_preserves_the_story_options(self) -> None:
        options = concepts.compare(BRIEF)["concepts"]
        edited = concepts.compare(BRIEF, look="paper-print", energy="night", aspect="1x1")["concepts"]
        for old, new in zip(options, edited, strict=True):
            self.assertEqual(new["storyboard"], dict(old["storyboard"], look="paper-print", energy="night"))
            self.assertEqual(new["fingerprint"], old["fingerprint"])
            self.assertEqual(new["shots"], old["shots"])

    def test_fingerprint_identifies_stagings_and_counts_not_names_or_copy(self) -> None:
        # Without a number shot these two arcs collapse to exactly the same staging.
        brief = "Launch film about how a bakery started."
        origin = direct.from_arc("origin-story", brief=brief)
        launch = direct.from_arc("attention-interest-desire-action", brief=brief)
        self.assertEqual(concepts.fingerprint(origin), concepts.fingerprint(launch))
        choices = [c["arc"] for c in concepts.compare(brief)["concepts"]]
        self.assertIn("origin-story", choices)
        self.assertNotIn("attention-interest-desire-action", choices)
        launch["beats"][2].update(length="long", items=3, purpose="New purpose for this beat")
        self.assertEqual(concepts.fingerprint(origin), concepts.fingerprint(launch))
        launch["beats"][2]["items"] = 4
        self.assertNotEqual(concepts.fingerprint(origin), concepts.fingerprint(launch))

    def test_recommendations_have_evidence_in_the_brief(self) -> None:
        for brief, name in [
            ("Myth: the river freezes solid. Fact: a current runs below the ice.", "myth-and-fact"),
            ("Teaser for a pottery market.", "hook-payoff"),
            ("Getting started with a garden compost bin.", "guide-and-hero"),
            ("History of a ferry. Began in 1901, closed in 1954 and reopened in 2014.", "dated-timeline"),
            ("Three tips for trail runners. Take water, wear layers, check the weather.", "numbered-list"),
        ]:
            with self.subTest(brief=brief):
                self.assertEqual(concepts.compare(brief)["recommended"], name)
        for brief in (BRIEF, "A story about a myth.", "History of a farm from 1980 to 2010.", "Five tips on pears."):
            choices = concepts.compare(brief)["concepts"]
            self.assertFalse({c["arc"] for c in choices} & {"myth-and-fact", "dated-timeline", "numbered-list"})
        self.assertFalse(any(s["shot"] == "number" for c in concepts.compare(BRIEF)["concepts"] for s in c["shots"]))

    def test_frame_ranges_and_review_tiles_match_the_rounded_composition(self) -> None:
        brief = BRIEF + " The plant gained 15 cm last spring."
        result = concepts.compare(brief, seconds=32.52, aspect="16x9")
        self.assertEqual(result["seconds"], 32.52)
        self.assertEqual(result["aspect"], "16x9")
        self.assertEqual(result["fps"], direct.FPS)
        self.assertIn("number", [s["shot"] for s in result["concepts"][0]["shots"]])
        for option in result["concepts"]:
            board = option["storyboard"]
            blueprint, settled = direct.compose_film(board, brief=brief, seconds=result["seconds"],
                                                     aspect=result["aspect"])
            if option["arc"] == "how-it-works":
                self.assertEqual(settled["scale_number"], 15)
            frames = blueprint["scenes"][0]["duration_frames"]
            shots = blueprint["inputs"]["scene"]["produce"]["request"]["params"]["shots"]
            self.assertEqual(option["frames"], frames)
            self.assertEqual(option["seconds"], frames / result["fps"])
            self.assertEqual(option["review_frames"], blueprint["output"]["review_frames"])
            cursor = 0
            for shot, (start, end) in zip(option["shots"], film.plan(shots, option["seconds"]), strict=True):
                self.assertEqual(shot["start_frame"], cursor)
                self.assertTrue(any(cursor <= f < shot["end_frame"] for f in option["review_frames"]))
                for f in range(cursor, shot["end_frame"]):
                    self.assertGreaterEqual(f / result["fps"], start - 1e-9)
                    self.assertLess(f / result["fps"], end - 1e-9)
                cursor = shot["end_frame"]
            self.assertEqual(cursor, frames)

    def test_constrained_timings_never_pad_with_duplicates_or_ignore_the_limit(self) -> None:
        result = concepts.compare(BRIEF, seconds=16)
        self.assertIsInstance(result["seconds"], float)
        self.assertEqual(len(result["concepts"]), 1)
        self.assertTrue(result["note"])
        for seconds in (8, 90):
            with self.assertRaisesRegex(ProductionError, "duration"):
                concepts.compare(BRIEF, seconds=seconds)

    def test_invalid_requests_fail_before_planning(self) -> None:
        with self.assertRaises(direct.BriefTooThin):
            concepts.compare("Make an amazing viral video.")
        for kwargs in ({"brief": "  "}, {"brief": "a" * 12001}, {"aspect": "1:2"}, {"look": ""},
                       {"energy": []}, {"seconds": float("nan")}, {"seconds": 0}, {"seconds": True}):
            with self.subTest(kwargs=list(kwargs)), self.assertRaises(ProductionError):
                concepts.compare(**{"brief": BRIEF, **kwargs})
