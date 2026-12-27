"""An offline, printable comparison of the shot plans and bundled look samples."""
from __future__ import annotations

import base64
import re
from html import escape

from videogenome import previews

CSS = """
*{box-sizing:border-box}
body{margin:0 auto;max-width:1260px;padding:3rem 4%;background:#faf9f5;color:#182927;
font:16px/1.48 system-ui,sans-serif;overflow-wrap:anywhere}
header{border-top:5px solid #182927;padding-top:1rem}
h1,h2,h3,p{margin:0 0 .7rem}h1{font-size:clamp(2rem,4vw,3.8rem);line-height:1.04;max-width:26ch}
h2{font-size:1.45rem;margin-top:2rem}h3{font-size:1.25rem}
small,code,time{font:500 .84rem/1.4 ui-monospace,monospace}
.kicker{font-weight:750;text-transform:uppercase;letter-spacing:.11em;font-size:.75rem;color:#036450}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,305px),1fr));gap:1rem;align-items:start}
article,figure{border:1px solid #c9d1c9;border-radius:.65rem;background:white;padding:1.05rem;margin:0}
.pick{border:2px solid #08795f}article p{font-size:.92rem}article code{display:block;color:#365551}
.track{display:flex;height:1rem;gap:2px;margin:1.35rem 0 1rem}
.track span{background:#08795f}.track span:nth-child(3n+2){background:#e9963a}
.track span:nth-child(3n){background:#604878}.track span:last-child{background:#243736}
ol{list-style:none;padding:0;margin:0 0 1rem}li{display:flex;align-items:baseline;gap:.8rem;
padding:.6rem 0;border-bottom:1px solid #dfe4df;font-size:.88rem}
time{min-width:4.4rem;color:#365551}li b{display:block}
aside{background:#eef1e8;padding:1rem;border-radius:.5rem;font-size:.9rem}
.gallery{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,203px),1fr));gap:.8rem}
figure{padding:.65rem}img{width:100%;height:auto;display:block;border-radius:.3rem}
figcaption{margin-top:.55rem;font-size:.93rem}figcaption code{display:block}
.palette{display:flex;gap:3px;margin:.45rem 0}.palette span{flex:1;height:.55rem;border:1px solid #0001}
footer{border-top:1px solid #9faea2;margin-top:2rem;padding-top:1rem;font-size:.9rem}
@media print{body{padding:0;font-size:11pt}article,figure{break-inside:avoid}
.grid,.gallery{grid-template-columns:repeat(2,1fr)}h2{break-after:avoid}}
"""


def _story(candidate: dict, fps: int, number: int, recommended: bool) -> str:
    beats, bars = [], []
    for shot in candidate["shots"]:
        length = shot["end_frame"] - shot["start_frame"]
        bars.append(f'<span style="flex:{length}"></span>')
        beats.append(
            f'<li><time>{shot["start_frame"] / fps:.2f}s</time>'
            f'<div><b>{escape(shot["role"])} · {escape(shot["shot"])}</b>{escape(shot["purpose"])}</div></li>')
    label = "Recommended" if recommended else "Alternative"
    return f"""<article class="{'pick' if recommended else 'option'}">
<p class="kicker">{number:02} / {label}</p>
<h3>{escape(candidate['title'])}</h3>
<p>{escape(candidate['reason'])}</p>
<small>{candidate['seconds']:.2f}s · {candidate['frames']} frames · {len(beats)} shots</small>
<div class="track" aria-hidden="true">{''.join(bars)}</div>
<ol>{''.join(beats)}</ol>
<p><b>Check the brief</b><br>{escape(candidate['truth'])}</p>
<p><b>Avoid this structure</b><br>{escape(candidate['avoid'])}</p>
<code>--arc {escape(candidate['arc'])}</code>
</article>"""


def _look(name: str, look: dict, samples: dict) -> str:
    # Only embed a known bundle path. A style description never supplies a file.
    sample = samples.get(look["style"], {})
    image = ""
    if (sample.get("recipe") == "scene.directed-film" and sample.get("preset") == name
            and re.fullmatch(r"[a-z0-9-]+", look["style"])):
        path = previews.PREVIEW_ROOT / "styles" / (look["style"] + ".jpg")
        if path.is_file():
            encoded = base64.b64encode(path.read_bytes()).decode("ascii")
            image = f'<img src="data:image/jpeg;base64,{encoded}" alt="{escape(look["description"])}">'
    palette = "".join(f'<span style="background:{c}"></span>' for c in look["palette"]
                      if re.fullmatch("#[0-9a-fA-F]{6}", c))
    return (f'<figure>{image}<figcaption><b>{escape(look["title"])}</b>'
            f'<div class="palette" aria-hidden="true">{palette}</div>'
            f'<code>--look {escape(name)}</code></figcaption></figure>')


def report_html(plan: dict) -> str:
    """Render a fresh, validated plan. A shared file can contain text from the brief."""
    stories = "".join(_story(c, plan["fps"], n, c["arc"] == plan["recommended"])
                      for n, c in enumerate(plan["concepts"], 1))
    samples = previews.manifest()["styles"]
    gallery = "".join(_look(name, look, samples) for name, look in plan["looks"].items())
    title = escape(plan["concepts"][0]["storyboard"]["title"])
    note = f'<aside>{escape(plan["note"])}</aside>' if plan["note"] else ""
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; img-src data:; style-src 'unsafe-inline'">
<title>{title} · Story options</title><style>{CSS}</style></head>
<body><header><p class="kicker">VideoGenome / Story planning</p><h1>{title}</h1>
<p>{escape(plan['aspect'].replace('x', ':'))} · {plan['fps']} fps · Awaiting human review</p></header>
<main><h2>Choose the story</h2>
<p>Each bar shows the relative time for each shot. Times below it mark the start of each shot.</p>
{note}<div class="grid">{stories}</div>
<h2>Choose the look</h2>
<p>The pictures show the same garden example in each look. Your own copy comes later.</p>
<div class="gallery">{gallery}</div></main>
<footer>Use one <code>--arc</code> and one <code>--look</code> with <code>videogenome film --concepts</code>,
the saved JSON and the original brief. Check the facts, copy, visuals and rights before publication.</footer>
</body></html>
"""
