"""Shot lists for ``scene.directed-film``: when things happen, so templates can cue sound.

The browser engine (``recipes/_lib/vg-film``) and this module compute the same
times from the same shot list: every cut, and the beats inside a shot (the
camera crossing over, a number landing, a claim struck out, a stop reached, a
bar slammed down). They depend on the shots' lengths only, never on the look,
so one set of cues fits every look a template offers.
"""
from __future__ import annotations

from itertools import zip_longest


def _clamp(value: float, low: float, high: float) -> float:
    return min(high, max(low, value))


def plan(shots: list[dict], duration: float) -> list[tuple[float, float]]:
    """Start and end of every shot: its share of the whole duration."""
    total, at, out = sum(shot["seconds"] for shot in shots), 0.0, []
    for shot in shots:
        start = at / total * duration
        at += shot["seconds"]
        out.append((start, at / total * duration))
    return out


def _journey_travel(seconds: float) -> float:
    """Time spent visiting stops before the camera pulls back to the full route."""
    return seconds - _clamp(seconds * 0.24, 1.2, 2.2)


def review_frames(shots: list[dict], frames: int, fps: int) -> list[int]:
    """Pick contact sheet tiles for the internal shots of a composed film."""
    # One scene video reaches the exporter, so it cannot infer the cuts itself.
    # Reserve one settled view of each shot before spending spare tiles on reveals.
    views = []
    for shot, (start, end) in zip(shots, plan(shots, frames / fps)):
        on = end - start
        # A transition can start half a second before the cut. For a late
        # reveal, stay just clear of it to show the completed composition.
        final = end - 0.65
        if shot["kind"] == "journey":
            stops = len(shot["items"])
            step = _journey_travel(on) / stops
            views.append([final, *(start + (i + 0.6) * step for i in range(stops))])
        elif shot["kind"] in ("versus", "correction"):
            views.append([final, start + on / 4])
        elif shot["kind"] == "stack":
            views.append([final, start + on / 2])
        else:
            views.append([start + on * 2 / 3])
    # At most nine shots and twelve tiles (blueprint schema 0.6). Take one
    # from each list in turn, then put the chosen frames in programme order.
    picks = [round(t * fps) for row in zip_longest(*views) for t in row if t is not None]
    return sorted(picks[:12])


def cues(shots: list[dict], duration: float) -> list[dict]:
    """``{"shot", "what", "at"}`` for each moment worth a sound, in seconds from the start."""
    out = []
    for index, (shot, (start, end)) in enumerate(zip(shots, plan(shots, duration))):
        on, moments = end - start, []
        if index:
            moments.append(("cut", 0.0))
        items = len(shot.get("items", []))
        if shot["kind"] == "versus":
            moments.append(("cross", (on - _clamp(on * 0.3, 1.0, 2.0)) / 2))
        elif shot["kind"] == "number":
            moments.append(("land", _clamp(on * 0.42, 1.0, 2.4)))
        elif shot["kind"] == "correction":
            moments.append(("strike", on * 0.34))
        elif shot["kind"] == "journey":
            moments += [("stop", k * _journey_travel(on) / items) for k in range(1, items)]
        elif shot["kind"] == "stack":
            first = 1 if shot.get("text") else 0
            each = (on - _clamp(on * 0.24, 0.9, 1.8)) / (items + first)
            moments += [("bar", (k + first) * each) for k in range(items) if k + first]
        out += [{"shot": index, "what": what, "at": round(start + at, 3)} for what, at in moments]
    return out
