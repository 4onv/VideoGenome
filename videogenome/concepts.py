"""Compare story structures locally, before paying for copy or rendering anything.

The recommendation is an explainable starting point. The arc supplies the job
of each beat. Its truth and avoidance notes travel with it so a reviewer can
decide whether the brief actually supports that way of telling the story.
"""
from __future__ import annotations

import hashlib
import json
import math
import re

from videogenome import arcs, direct, film
from videogenome.compiler import ProductionError
from videogenome.grounding import subject_words
from videogenome.requests import ASPECT, BRIEF, FILM_SECONDS, object_schema, validate_request

PARAMETERS = {
    "brief": {**BRIEF, "minLength": 1}, "seconds": FILM_SECONDS, "aspect": ASPECT,
    "look": {"enum": list(direct.LOOKS)}, "energy": {"enum": list(direct.ENERGIES)},
}

# Specific requests take precedence over broader cues such as "promo". A
# phrase can suggest a structure, never establish the facts for a shot.
_CUES = {
    "myth-and-fact": (r"myth|misconception|people believe|common belief",
                      "Show the claim beside its correction and check the source."),
    "dated-timeline": (r"timeline|milestones|chronology|history",
                       "Track the dated events in order before drawing a conclusion."),
    "numbered-list": (r"(?:3|three) (?:tips|ways|ideas|reasons|items|mistakes|checks)",
                      "Use one stack for the three items and pick one to start with."),
    "before-after-bridge": (r"before(?: and |[-/ ])after|compare|comparison|redesign|versus",
                            "Show both sides together before revealing what connects them."),
    "guide-and-hero": (r"onboarding|walkthrough|getting started|step[- ]by[- ]step",
                       "Start with the viewer's goal and walk through a plan."),
    "origin-story": (r"origin|founded|founders?|began|started|beginnings?",
                     "Start with the first attempt and follow the changes since then."),
    "fall-and-rise": (r"setback|comeback|recovery|recovered|rebuild",
                      "Put the setback in the middle so the recovery has context."),
    "there-and-back": (r"return home|homecoming|round trip|expedition",
                       "Compare the traveller before leaving and after returning."),
    "because-of-that": (r"fable|fairy tale|once upon a time|because of that",
                        "Let one event cause the next and finish on what changed."),
    "problem-agitate-solve": (r"problem|solution|struggle|frustration|pain point|fix",
                              "Show the problem and its consequences before the solution."),
    "how-it-works": (r"how|why|explain|explainer|lesson|process|training|stages",
                     "Open with a question and follow the answer in order."),
    "three-acts": (r"trailer|drama|fiction|short story",
                   "Set up a conflict and resolve it in a separate shot."),
    "hook-payoff": (r"teaser|tease|reveal|announcement",
                    "Make one promise and keep the payoff close to the opener."),
    "attention-interest-desire-action": (r"promo|launch|campaign|recruitment|tickets|sign up|button",
                                         "Introduce the offer, show it in use and close on the action."),
}


def _suggestions(brief: str):
    """First matching cue wins ties. Leave room for generic alternatives."""
    for name, (pattern, reason) in _CUES.items():
        match = re.search(rf"\b(?:{pattern})\b", brief, re.I)
        if not match:
            continue
        if name == "myth-and-fact" and not re.search(r"\b(fact|truth|actually|instead|correction|reality)\b",
                                                       brief[match.end():], re.I):
            continue
        if name == "dated-timeline" and len(set(re.findall(r"\b[12]\d{3}\b", brief))) < 3:
            continue
        yield name, f"Your brief mentions “{match.group()}”. {reason}"
    # A missing cue never licenses an invented claim, date or list count.
    for name in ("hook-payoff", "how-it-works", "three-acts", "problem-agitate-solve",
                 "before-after-bridge", "guide-and-hero", "because-of-that", "there-and-back"):
        yield name, _CUES[name][1]


def fingerprint(board: dict) -> str:
    """Identify the sequence of stagings independently of copy, look and timing."""
    shape = [(beat["shot"], beat.get("items", 3) if beat["shot"] in direct.ITEMS else None)
             for beat in board["beats"]]
    return hashlib.sha256(json.dumps(shape, separators=(",", ":")).encode()).hexdigest()


def _timeline(board: dict, blueprint: dict) -> dict:
    """Use the composed recipe's rounded shot lengths, exactly as the browser does."""
    frames = blueprint["scenes"][0]["duration_frames"]
    fps = blueprint["output"]["fps"]
    shots = blueprint["inputs"]["scene"]["produce"]["request"]["params"]["shots"]
    times = film.plan(shots, frames / fps)

    def boundary(seconds: float) -> int:
        # A shot starts at the first frame at or after the cut. Ignore floating
        # point noise when a cut lands precisely on an integer frame.
        return math.ceil(seconds * fps - 1e-9)

    return {"frames": frames, "seconds": frames / fps, "review_frames": blueprint["output"]["review_frames"],
            "shots": [{**beat, "start_frame": boundary(start), "end_frame": boundary(end)}
                      for beat, (start, end) in zip(board["beats"], times)]}


def compare(brief: str, *, seconds: float | None = None, aspect: str = "9x16", look: str | None = None,
            energy: str | None = None) -> dict:
    """Up to three different, replayable storyboards. No writer, workspace or renderer required."""
    choices = {k: v for k, v in (("look", look), ("energy", energy)) if v is not None}
    request = {"brief": brief, "aspect": aspect, **choices}
    if seconds is not None:
        request["seconds"] = seconds
    validate_request(request, object_schema(PARAMETERS, ("brief",)))
    if not subject_words(brief):
        raise direct.BriefTooThin("Add a subject and what the viewer should learn or do.")
    if seconds is not None:
        seconds = float(seconds)
    library = arcs.discover()
    concepts, tried, seen = [], set(), set()
    for name, reason in _suggestions(brief):
        if name in tried:
            continue
        tried.add(name)
        arc = library[name]
        board = direct.from_arc(name, brief=brief, **choices)
        key = fingerprint(board)
        if key in seen or direct.storyboard_issues(board, brief, seconds):
            continue
        blueprint = direct.compose(board, brief=brief, seconds=seconds, aspect=aspect, author=f"the story arc {name}")
        concepts.append({"arc": name, "title": arc["title"], "summary": arc["summary"], "reason": reason,
                         "truth": arc["truth"], "avoid": arc["avoid"], "fingerprint": key, "storyboard": board,
                         **_timeline(board, blueprint)})
        seen.add(key)
        if len(concepts) == 3:
            break
    if not concepts:
        raise ProductionError("No matching story arc fits this brief and duration. "
                              "Try automatic timing or a custom storyboard.")
    note = "" if len(concepts) == 3 else (
        "Fewer than three distinct structures fit this brief and duration. Try automatic timing for more options.")
    return {"concepts": concepts, "recommended": concepts[0]["arc"], "reviewed": False, "note": note,
            "fps": direct.FPS, "aspect": aspect, "seconds": seconds, "brief_sha256": direct._digest(brief)}
