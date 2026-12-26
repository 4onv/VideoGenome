"""CLI planning, portable review and selection without a model server."""
from __future__ import annotations

import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from videogenome.__main__ import main
from videogenome.compiler import read_json
from videogenome.create import FillIncomplete

BRIEF = ("Compare the old school garden with the new one. Before the redesign the yard was bare. "
         "Now every class has a planting bed. Invite families to visit.")


class ConceptCommandTests(unittest.TestCase):
    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.source = self.root / "brief.txt"
        self.source.write_text(BRIEF, encoding="utf-8")
        self.report = self.root / "review" / "stories.json"
        self.output = self.root / "film.mp4"
        self.template = self.root / "film.job" / "template"

    def cli(self, *args, status=0):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = main(list(map(str, args)))
        self.assertEqual(code, status, err.getvalue())
        return (err if status else out).getvalue()

    def compare(self, *args):
        self.cli("concepts", "--brief-file", self.source, "--aspect", "16:9", "--energy", "upbeat",
                 "-o", self.report, *args)
        return read_json(self.report)

    def film(self, *args, status=0):
        return self.cli("film", "--brief-file", self.source, "--concepts", self.report,
                        "--arc", "before-after-bridge", "--storyboard-only", "-o", self.output, *args, status=status)

    def test_round_trip_does_not_need_a_writer_or_an_implicit_choice(self):
        with patch("videogenome.profile.Profile.writer", side_effect=AssertionError):
            plan = self.compare("--seconds", "26")
            self.assertEqual(plan["recommended"], "before-after-bridge")
            self.assertEqual(len(plan["looks"]), 10)
            self.film("--look", "paper-print")
        saved = read_json(self.template / "storyboard.json")
        selection = saved["record"]["selection"]
        self.assertEqual(selection["comparison_id"], plan["comparison_id"])
        self.assertEqual(selection["fingerprint"], plan["concepts"][0]["fingerprint"])
        self.assertEqual(selection["frames"], plan["concepts"][0]["frames"])
        self.assertEqual(saved["settled"]["inputs"]["look"], "paper-print")
        self.assertEqual(saved["settled"]["inputs"]["energy"], "upbeat")
        blueprint = read_json(self.template / "blueprint.json")
        self.assertEqual(blueprint["output"]["width"], 1920)
        self.assertEqual(blueprint["output"]["review_frames"], plan["concepts"][0]["review_frames"])
        self.assertFalse(selection["reviewed"])
        self.assertFalse(self.output.exists())

    def test_stdout_is_json_and_printable_page_is_offline_and_escaped(self):
        page = self.root / "sample.html"
        text = self.cli("concepts", "--brief", 'Explain <script>alert("Hi")</script> & herbs in the garden.',
                        "--html", page)
        plan = json.loads(text)
        self.assertEqual(len(plan["concepts"]), 3)
        html = page.read_text(encoding="utf-8")
        self.assertNotIn("<script>", html)
        self.assertIn("&lt;script&gt;", html)
        self.assertIn("Awaiting human review", html)
        self.assertEqual(html.count('src="data:image/jpeg;base64,'), 10)
        self.assertNotIn("https://", html)
        for option in plan["concepts"]:
            self.assertIn("--arc " + option["arc"], html)

    def test_selection_rejects_replaced_brief_aspect_duration_and_unlisted_arc(self):
        self.compare()
        for flag, value in [("--aspect", "1:1"), ("--seconds", "22"), ("--arc", "not-an-option")]:
            with self.subTest(flag=flag):
                self.film(flag, value, status=1)
        self.source.write_text(BRIEF + " The exhibit closes in May.", encoding="utf-8")
        self.assertIn("brief changed", self.film(status=1))
        self.assertFalse(self.template.exists())

    def test_pinned_look_cannot_disagree_with_saved_selection(self):
        self.compare()
        self.film("--look", "flat-pop", "--set", "look=paper-print", status=1)
        self.assertFalse(self.template.exists())
        self.film("--set", "look=flat-pop")
        story = read_json(self.template / "storyboard.json")
        self.assertEqual(story["record"]["selection"]["look"], "flat-pop")

    def test_the_decision_survives_an_incomplete_copy_pass(self):
        self.compare()
        with patch("videogenome.create.create", side_effect=FillIncomplete("Need a name")) as create:
            self.cli("film", "--brief", BRIEF, "--concepts", self.report, "--arc", "hook-payoff",
                     "--look", "luxury-dark", "-o", self.output, status=4)
        template = read_json(self.template / "blueprint.json")
        self.assertEqual(create.call_args.args[:2], (template["id"], BRIEF))
        story = read_json(self.template / "storyboard.json")
        self.assertEqual(story["record"]["selection"]["arc"], "hook-payoff")
        self.assertEqual(story["record"]["selection"]["look"], "luxury-dark")

    def test_modified_or_malformed_comparisons_cannot_supply_a_storyboard(self):
        report = self.compare()
        for bad in [{}, {"version": 1, "concepts": [None]}, {"version": 1, "concepts": [{}]}]:
            self.report.write_text(json.dumps(bad), encoding="utf-8")
            self.film(status=1)
        candidate = report["concepts"][0]
        candidate["storyboard"]["beats"][0]["purpose"] = "Use another opening"
        self.report.write_text(json.dumps(report), encoding="utf-8")
        self.assertIn("edited", self.film(status=1))
        candidate["shots"][0]["end_frame"] += 1
        self.report.write_text(json.dumps(report), encoding="utf-8")
        self.assertIn("edited", self.film(status=1))
        self.assertFalse(self.template.exists())

    def test_rejects_conflicting_inputs_and_protects_the_brief_file(self):
        source = self.root / "notes.json"
        source.write_text(BRIEF, encoding="utf-8")
        self.cli("concepts", "--brief-file", source, "-o", source, status=1)
        self.assertEqual(source.read_text(encoding="utf-8"), BRIEF)
        self.cli("film", "--brief", BRIEF, "--concepts", source, "-o", self.output, status=1)
        self.film("--storyboard", source, status=1)
        self.assertFalse(self.template.exists())
