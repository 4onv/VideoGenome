"""Choosing a film through the workspace, MCP and Studio, before production starts."""
from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock

from videogenome import direct
from videogenome.compiler import ProductionError, read_json
from videogenome.mcp_server import Server
from videogenome.profile import Profile
from videogenome.service import Service, Workspace
from videogenome.studio import Studio

BRIEF = "Explain how the library book exchange works. Volunteers collected 850 books. Join the exchange."


def choice(plan: dict, index: int = 0, brief: str = BRIEF) -> dict:
    candidate = plan["concepts"][index]
    return {"brief": brief, "aspect": plan["aspect"], "brief_sha256": plan["brief_sha256"],
            "comparison_id": plan["comparison_id"], "arc": candidate["arc"], "fingerprint": candidate["fingerprint"],
            "look": candidate["storyboard"]["look"], **({"seconds": plan["seconds"]} if plan["seconds"] else {})}


class FilmChoiceTests(unittest.TestCase):
    def setUp(self) -> None:
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.profile = Mock(spec=Profile, id="offline")
        self.service = Service(self.profile, Workspace(self.root))
        self.server = Server(self.service)
        self.studio = Studio(self.service)
        self.addCleanup(self.studio.jobs.pool.shutdown)
        self.initial = set(self.root.rglob("*"))

    def tearDown(self) -> None:
        # Neither an inspection nor a selection needs a writer, renderer or provider.
        self.assertEqual(self.profile.method_calls, [])
        self.assertEqual(list((self.root / "runs").iterdir()), [])

    def tool(self, name: str, arguments: dict, *, error: bool = False):
        response = self.server.handle({"jsonrpc": "2.0", "id": 1, "method": "tools/call",
                                       "params": {"name": name, "arguments": arguments}})["result"]
        text = response["content"][0]["text"]
        self.assertEqual(response["isError"], error, text)
        if error:
            self.assertNotIn("Internal error", text)
            return text
        return json.loads(text)

    def test_agent_can_choose_a_non_recommended_arc_and_open_its_slots(self) -> None:
        plan = self.tool("compare_films", {"brief": BRIEF, "seconds": 24, "aspect": "16x9"})
        self.assertEqual(set(self.root.rglob("*")), self.initial)
        request = choice(plan, 1)
        self.assertNotEqual(request["arc"], plan["recommended"])
        selected = self.tool("choose_film", request)
        info = self.tool("template", {"id": selected["template"]})
        self.assertEqual(info["formats"][0]["id"], "16x9")
        self.assertTrue(info["slots"])
        self.assertEqual(info["slots_text"], selected["slots_text"])
        self.assertEqual([g["id"] for g in info["quality_gates"] if g["mode"] == "human"],
                         ["story_and_claims_review"])
        self.assertFalse(selected["selection"]["reviewed"])
        folder = self.service.films / selected["template"]
        self.assertEqual(set(self.root.rglob("*")) - self.initial,
                         {folder, folder / "storyboard.json", folder / "blueprint.json"})
        saved = read_json(folder / "storyboard.json")
        self.assertEqual(saved["record"]["selection"], selected["selection"])
        self.assertEqual(saved["storyboard"], plan["concepts"][1]["storyboard"])
        self.assertEqual(saved["settled"]["brief_sha256"], plan["brief_sha256"])

    def test_studio_adds_sample_urls_and_a_look_change_keeps_the_compared_timing(self) -> None:
        status, plan = self.studio.api("POST", "/api/film-concepts", {"brief": BRIEF, "aspect": "1x1"})
        self.assertEqual(status, 200)
        self.assertEqual(set(self.root.rglob("*")), self.initial)
        self.assertEqual(set(plan["looks"]), set(direct.LOOKS))
        for look in plan["looks"].values():
            with self.subTest(style=look["style"]):
                self.assertTrue(look["palette"])
                self.assertEqual(look["preview"]["source"], "bundled")
                for key, extension in (("poster", "jpg"), ("video", "mp4")):
                    self.assertEqual(look["preview"][key].split("?")[0],
                                     f"/media/styles/{look['style']}.{extension}")
        candidate = plan["concepts"][0]
        request = dict(choice(plan), look="paper-print", energy="night")
        status, selected = self.studio.api("POST", "/api/film-choice", request)
        self.assertEqual(status, 200)
        folder = self.service.films / selected["template"]
        board = read_json(folder / "storyboard.json")["storyboard"]
        self.assertEqual(board, dict(candidate["storyboard"], look="paper-print", energy="night"))
        blue = read_json(folder / "blueprint.json")
        self.assertEqual(blue["output"]["review_frames"], candidate["review_frames"])
        self.assertEqual(blue["scenes"][0]["duration_frames"], candidate["frames"])
        original = direct.compose(candidate["storyboard"], brief=BRIEF, aspect="1x1")
        self.assertEqual(blue["inputs"]["scene"], original["inputs"]["scene"])
        self.assertEqual(blue["timeline"], original["timeline"])
        self.assertEqual(blue["inputs"]["look"]["default"], "paper-print")
        self.assertEqual(blue["inputs"]["energy"]["default"], "night")

    def test_later_facts_do_not_overwrite_a_film_with_the_same_title(self) -> None:
        briefs = [BRIEF, BRIEF.replace("850", "930")]
        films = [self.service.choose_film(**choice(self.service.compare_films(b), brief=b)) for b in briefs]
        self.assertEqual(films[0]["title"], films[1]["title"])
        self.assertEqual(films[0]["selection"]["fingerprint"], films[1]["selection"]["fingerprint"])
        self.assertNotEqual(films[0]["template"], films[1]["template"])
        for film, brief, count in zip(films, briefs, (850, 930), strict=True):
            path = self.service.films / film["template"] / "blueprint.json"
            self.assertEqual(direct.settled_inputs(path, brief)["scale_number"], count)
            self.assertEqual(read_json(path)["inputs"]["scale_number"]["default"], count)

    def test_stale_selection_never_creates_a_film(self) -> None:
        plan = self.service.compare_films(BRIEF)
        request = choice(plan)
        for change in ({"brief": BRIEF.replace("850", "930")}, {"aspect": "16x9"}, {"seconds": 24},
                       {"comparison_id": "0" * 64}, {"fingerprint": plan["concepts"][1]["fingerprint"]},
                       {"arc": "unlisted-arc"}):
            with self.subTest(change=change), self.assertRaises(ProductionError):
                self.service.choose_film(**request | change)
        self.assertEqual(set(self.root.rglob("*")), self.initial)

    def test_malformed_requests_are_refused_by_both_interfaces_before_writes(self) -> None:
        request = choice(self.service.compare_films(BRIEF))
        for tool, route, payload in (
            ("compare_films", "film-concepts", {"brief": BRIEF, "provider": "custom"}),
            ("compare_films", "film-concepts", {"brief": BRIEF, "seconds": True}),
            ("choose_film", "film-choice", dict(request, look="not-a-look")),
            ("choose_film", "film-choice", dict(request, storyboard={})),
            ("choose_film", "film-choice", dict(request, fingerprint="short")),
            ("choose_film", "film-choice", dict(request, approved_gates=["story_and_claims_review"])),
        ):
            with self.subTest(payload=payload):
                self.assertIn("Invalid request", self.tool(tool, payload, error=True))
                with self.assertRaisesRegex(ProductionError, "Invalid request"):
                    self.studio.api("POST", f"/api/{route}", payload)
        self.assertEqual(set(self.root.rglob("*")), self.initial)
