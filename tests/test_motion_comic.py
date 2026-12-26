"""Motion comic dialogue, letter timing and button-to-sky continuity."""
from __future__ import annotations

import unittest

from tests.test_fill import blueprint, filler, reply
from tests.test_style_scenes import HAS_BROWSER, advance, open_style
from videogenome.fill import check_values, slot_contracts
from videogenome.layout_check import layout_issues_many

TEMPLATE = "social.motion-comic"


class ComicBriefTests(unittest.TestCase):
    def test_examples_keep_the_approved_punchline_and_leave_review_to_the_user(self) -> None:
        data, _ = blueprint(TEMPLATE)
        for example in data["copy_examples"]:
            inputs = example["inputs"]
            with self.subTest(look=inputs["look"]):
                result = filler(TEMPLATE, example["brief"], [reply(inputs)]).run()
                self.assertEqual(result.status, "complete")
                self.assertEqual(result.job["inputs"]["reaction"], inputs["reaction"])
                self.assertEqual(result.job["approved_gates"], [])
                changed = dict(inputs, reaction="Surprise!")
                issues = check_values(data, slot_contracts(data), changed, example["brief"])
                self.assertTrue(any("reaction" in i["slots"] for i in issues), issues)


# Inspect the actual drawing commands under the renderer's virtual clock.
# Capture the transformed centre and radii to catch differences in either
# placement or scale, even if both objects still have the same local radius.
OBSERVE = """() => {
  const ctx = document.querySelector("canvas").getContext("2d");
  const { ellipse, fillText, strokeRect } = ctx;
  ctx.ellipse = function(x, y, rx, ry, ...args) {
    if (rx === 100 && ry === 100) {
      const m = this.getTransform();
      const p = m.transformPoint({x, y});
      window.draw.discs.push([p.x, p.y, rx * m.a, ry * m.d]);
    }
    return ellipse.call(this, x, y, rx, ry, ...args);
  };
  ctx.fillText = function(line, ...args) {
    window.draw.lines.push(line);
    return fillText.call(this, line, ...args);
  };
  ctx.strokeRect = function(...args) {
    window.draw.panels++;
    return strokeRect.call(this, ...args);
  };
}"""


def frame(page, number):
    page.evaluate("window.draw = {lines: [], discs: [], panels: 0}")
    advance(page, number / 24)
    return page.evaluate("window.draw")


@unittest.skipUnless(HAS_BROWSER, "Playwright required")
class ComicSceneTests(unittest.TestCase):
    def test_dialogue_button_match_and_page_in_all_formats(self) -> None:
        data, _ = blueprint(TEMPLATE)
        for size in [(1280, 720), (720, 1280), (1080, 1080)]:
            for example in data["copy_examples"]:
                p = example["inputs"]
                with self.subTest(size=size, reveal=p["reveal"]), open_style(
                    "scene.motion-comic", p["look"], size=size, duration=12, params=p,
                ) as page:
                    page.evaluate(OBSERVE)
                    for n, line in [(33, "question"), (99, "reply")]:
                        self.assertEqual(" ".join(frame(page, n)["lines"]), p[line])
                    self.assertEqual(frame(page, 126)["lines"], [])
                    last = frame(page, 161)
                    first = frame(page, 162)
                    self.assertEqual(last["lines"], [p["effect"]])
                    self.assertEqual(first["lines"], [])
                    self.assertEqual(len(first["discs"]), 1)
                    self.assertEqual(last["discs"][-1], first["discs"][0])
                    reaction = frame(page, 212)
                    self.assertLess(reaction["discs"][0][2], first["discs"][0][2])
                    self.assertEqual(" ".join(reaction["lines"]), p["reaction"])
                    end = frame(page, 267)
                    self.assertEqual(end["panels"], 4)
                    self.assertEqual(" ".join(end["lines"]),
                                     " ".join(p[key] for key in ("question", "reply", "effect", "reaction")))

    def test_a_single_overwide_word_reports_the_offending_balloon(self) -> None:
        data, _ = blueprint(TEMPLATE)
        inputs = dict(data["copy_examples"][0]["inputs"], question="W" * 28)
        issues, = layout_issues_many([(data, inputs, None)])
        self.assertTrue(issues)
        for issue in issues:
            self.assertIn("question", issue["slots"])
            self.assertIn("does not fit", issue["problem"])
