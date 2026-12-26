// The same four shots play full-frame and on the closing page. All positions are
// functions of local shot time, including the instant on either side of the cut.
import * as vg from "../../_lib/vg-scene/vg-scene.js";
import { pens } from "./drawing.js";

const TAU = Math.PI * 2;
const { sin, cos } = Math;
const span = (t, a, b) => vg.smooth(vg.invLerp(a, b, t));

// One design unit system per frame shape. Keep portrait lettering below the top
// controls and above the bottom toolbar, including the bottom row of the page.
export function layout(w, h) {
  if (h > 1.2 * w) return {
    w: 720, h: 1280, floor: 965, size: 366, bubble: [359, 302, 590, 242],
    match: [433, 672, 141], burst: [296, 321, 0.9], sky: [537, 504, 82],
    machine: [520, 667, 0.83], bot: [498, 745, 1.08],
  };
  if (w > 1.2 * h) return {
    w: 1280, h: 720, floor: 621, size: 383, bubble: [490, 133, 531, 183],
    match: [849, 299, 144], burst: [327, 252, 1], sky: [990, 192, 97],
    machine: [973, 377, 1.1], bot: [832, 388, 1.4],
  };
  return {
    w: 940, h: 940, floor: 803, size: 432, bubble: [435, 164, 565, 232],
    match: [604, 476, 142], burst: [305, 241, 0.97], sky: [744, 277, 87],
    machine: [712, 529, 1.02], bot: [674, 549, 1.27],
  };
}

function lettering(ctx, params, width, height) {
  const blocks = {};
  for (const key of ["question", "reply", "reaction", "effect"]) {
    const text = params[key].trim();
    if (!text) throw new Error(`motion-comic: ${key} is empty`);
    const effect = key === "effect";
    blocks[key] = vg.fit(ctx, text, {
      maxWidth: effect ? 337 : width * 0.73, maxHeight: effect ? 120 : height * 0.70,
      minSize: effect ? 35 : 28, maxSize: effect ? 102 : 60, maxLines: effect ? 1 : 3,
      weight: 800, leading: 1.04, label: key,
    });
  }
  return blocks;
}

export function makeComic(ctx, width, height, duration, params, seed) {
  const grid = layout(width, height);
  const { w, h, floor, size, bubble: [bx, by, bw, bh], match, sky, machine, bot } = grid;
  const { ink, paper, red, yellow, mint, blue, tone, shade, path, at, box, ellipse, circle, arc,
    rooftop, human, robot } = pens(ctx, params.look, seed);
  const blocks = lettering(ctx, params, bw, bh);
  const other = params.speaker === "human" ? "robot" : "human";
  const shots = [
    { start: 0, line: "question", speaker: params.speaker, still: 1.25 },
    { start: 2.75, line: "reply", speaker: other, still: 1.25 },
    { start: 5.25, line: "effect", still: 1.31 },
    { start: 6.75, line: "reaction", speaker: params.speaker, still: 3.2 },
  ];

  function balloon(shot, target, progress) {
    if (progress <= 0) return;
    const block = blocks[shot.line];
    const x = shot.speaker === "robot" && shot.line === "question" ? w - bx : bx;
    const [tx, ty] = target;
    const rx = Math.min(bw / 2, Math.max(164, block.width * 0.65 + 30));
    const ry = Math.min(bh / 2, block.height * 0.72 + 33);
    at(x, by, vg.ease.outBack(progress, 0.9), 0, () => {
      const dx = vg.clamp((tx - x) * 0.38, -rx * 0.45, rx * 0.45);
      for (const offset of [6, 0]) {
        const colour = offset ? ink : paper;
        ellipse(offset, offset, rx, ry, colour, 8);
        path([[dx - 20 + offset, ry * 0.55], [tx - x + offset, ty - by + offset],
          [dx + 19 + offset, ry * 0.55]], ink, 8, colour);
        ellipse(offset, offset, rx - 3.5, ry - 3.5, colour);
      }
      vg.drawLines(ctx, block, 0, -block.height / 2 + 3, { align: "center", color: ink });
    });
  }

  function button(x, y, radius, press) {
    at(x, y, radius / 100, 0, () => {
      circle(0, 0, 143, ink);
      circle(0, 0, 133, paper);
      circle(0, 0, 121, ink);
      for (let i = 0; i < 8; i++) circle(cos(i * TAU / 8) * 128, sin(i * TAU / 8) * 128, 4, ink);
      circle(0, 7, 100, red);
      circle(0, 10 * (press - 1), 100, yellow, 6);
      arc(0, 10 * (press - 1), 82, -2.61, -1.69, paper, 9);
      if (press < 1) at(0, -8 * (1 - press), 1 - press, 0, () => {
        circle(0, 0, 25, null, 7);
        for (let i = 0; i < 8; i++) {
          const angle = i * TAU / 8;
          path([[cos(angle) * 40, sin(angle) * 40], [cos(angle) * 52, sin(angle) * 52]], ink, 7);
        }
      });
    });
  }

  function controlPanel() {
    const [x, y, scale] = machine;
    box(x - 118 * scale, y, 236 * scale, floor - y, blue, 12, 8);
    at(x, y, scale, 0, () => {
      box(-176, -144, 352, 288, red, 30, 10);
      box(-165, -132, 330, 264, tone, 25, 5);
      for (const dx of [-141, 141]) for (const dy of [-111, 111]) {
        circle(dx, dy, 10, paper, 5);
        path([[dx - 3, dy + 3], [dx + 3, dy - 3]], ink, 3);
      }
      button(0, 0, 84, 0);
    });
  }

  function impact(t) {
    const [x, y, r] = match, [sx, sy, zoom] = grid.burst;
    const press = span(t, 0.26, 0.55);
    box(0, 0, w, h, red);
    box(0, 0, w, h, tone);
    const random = vg.rng(seed + 40);
    for (let i = 0; i < 62; i++) {
      const a = i * TAU / 62 + 0.035 * sin(t * 4);
      const start = 310 + random() * 210 - 132 * press;
      const ray = (angle, distance) => [x + cos(angle) * distance, y + sin(angle) * distance];
      path([ray(a, start), ray(a, 1720), ray(a + 0.037, 1720)], null, 0, i % 2 ? yellow : ink);
    }
    button(x, y, r, press);
    const pull = span(t, 0.67, 1.05);
    const hand = [x - 309 + 209 * press - 264 * pull, y + 142 - 100 * press + 195 * pull];
    const arm = [[-100, h], hand];
    path(arm, ink, 92);
    path(arm, blue, 68);
    at(...hand, 1, -0.5, () => {
      box(-88, -61, 86, 118, mint, 15, 12);
      circle(0, 0, 70, yellow, 12);
      ellipse(17, -35, 27, 9, paper);
    });
    if (t <= 0.55) return;
    at(sx, sy, zoom * vg.tween(t, 0.55, 0.2, vg.ease.outBack), -0.16, () => {
      const points = [];
      for (let i = 0; i < 36; i++) {
        const angle = i * TAU / 36, rad = i % 2 ? 205 : 267 + 16 * sin(i * 7);
        points.push([cos(angle) * rad, sin(angle) * rad * 0.77]);
      }
      path(points, ink, 9, yellow);
      const block = blocks.effect;
      vg.font(ctx, block.size, block.weight, block.family);
      ctx.textAlign = "center";
      ctx.textBaseline = "middle";
      ctx.lineWidth = 13;
      ctx.strokeStyle = ink;
      ctx.strokeText(block.lines[0], 4, 5);
      ctx.strokeText(block.lines[0], 0, 0);
      ctx.fillStyle = paper;
      ctx.fillText(block.lines[0], 0, 0);
    });
  }

  function reveal(t) {
    // At local time zero, the disc occupies precisely the pressed button's bounds.
    const slide = span(t, 0, 1.18);
    const [x, y, r] = match.map((n, i) => vg.lerp(n, sky[i], slide));
    const kind = params.reveal;
    at(x, y, r / 100, 0, () => {
      if (kind === "sun") {
        for (let i = 0; i < 18; i++) {
          const a = i * TAU / 18 + t * 0.15, outer = 130 + slide * (32 + 8 * sin(i * 9 + t * 3));
          const ray = [[cos(a) * 114, sin(a) * 114], [cos(a) * outer, sin(a) * outer]];
          path(ray, red, 12);
          path(ray, yellow, 6);
        }
      }
      circle(0, 0, 100, yellow, 6);
      ctx.save();
      ctx.clip();
      ellipse(36, 118, 135, 72, shade);
      if (kind === "moon") {
        for (const [cx, cy, radius] of [[-83, 25, 25], [2, -74, 13], [78, 35, 19], [49, 56, 9]]) {
          circle(cx, cy, radius, vg.mix(yellow, blue, 0.31));
        }
      }
      if (kind === "planet") {
        for (const dy of [-63, 53]) box(-105, dy, 210, 14, red);
      }
      ctx.restore();
      arc(0, 0, 82, -2.61, -1.69, paper, 9);
      for (const dx of [-35, 35]) arc(dx, -5, 10, Math.PI, TAU, ink, 7);
      arc(0, 8, 19, 0.2, Math.PI - 0.2, ink, 7);
      if (kind === "planet") at(0, 0, 1, -0.31, () => {
        for (const [colour, weight] of [[ink, 19], [mint, 10]]) {
          ctx.beginPath();
          ctx.ellipse(0, 0, 152, 47, 0, -0.88, Math.PI + 0.88);
          ctx.strokeStyle = colour;
          ctx.lineWidth = weight;
          ctx.stroke();
        }
      });
    });
  }

  function panel(shot, t) {
    if (shot.line === "effect") return impact(t);
    const happy = shot.line === "reaction";
    rooftop(t, w, h, floor, happy && params.reveal === "sun");
    const talk = t > (happy ? 1.15 : 0.2) && t < (happy ? 2.44 : 1.6);
    let anchor, enter;
    if (shot.line === "reply") {
      controlPanel();
      if (shot.speaker === "robot") {
        const scale = bot[2], run = span(t, 1.15, 2.39);
        const x = vg.lerp(w * 0.265, machine[0] - 223 * scale, run);
        anchor = robot(t, x, machine[1] + 39 * (1 - run), scale, false, span(t, 1.56, 2.4));
      } else {
        anchor = human(t, w * 0.24, floor, size, false, talk);
      }
      enter = vg.invLerp(0.13, 0.37, t) * (1 - span(t, 2.08, 2.38));
    } else {
      if (happy) reveal(t);
      const humanAnchor = human(t, w * (0.25 - 0.025 * span(t, 0, 2)), floor, size * (happy ? 0.84 : 1),
        happy, talk && shot.speaker === "human");
      // Let the audience see the whole disc before the robot flies back in.
      const lift = happy ? (h + 160 - bot[1]) * (1 - span(t, 0.15, 1.00)) : 0;
      const robotAnchor = robot(t, bot[0] - w * (happy ? 0.12 : 0.045 * span(t, 0.2, 1.6)),
        bot[1] + (happy ? 50 : 0) + lift, bot[2] * (happy ? 0.8 : 1), happy);
      anchor = shot.speaker === "human" ? humanAnchor : robotAnchor;
      enter = happy ? vg.invLerp(1.09, 1.32, t) : vg.invLerp(0.02, 0.26, t);
    }
    balloon(shot, anchor, enter);
  }

  function frame(index, time, x, y, scale) {
    at(x, y, scale, 0, () => {
      const margin = 14;
      ctx.beginPath();
      ctx.rect(margin, margin, w - 2 * margin, h - 2 * margin);
      ctx.save();
      ctx.clip();
      panel(shots[index], time);
      ctx.restore();
      ctx.lineWidth = 8;
      ctx.strokeStyle = ink;
      ctx.strokeRect(margin, margin, w - 2 * margin, h - 2 * margin);
    });
  }

  return (seconds) => {
    const t = seconds * 12 / duration;
    ctx.save();
    ctx.scale(width / w, height / h);
    box(0, 0, w, h, paper);
    if (t < 10) {
      const index = shots.filter(shot => shot.start <= t).length - 1;
      const local = t - shots[index].start;
      if (index === 1 && local < 0.28) {
        frame(0, 2.7, 0, 0, 1);
        frame(index, local, w * (1 - span(local, 0, 0.28)), 0, 1);
      } else frame(index, local, 0, 0, 1);
    } else {
      const k = span(t, 10, 10.55);
      for (let i = 0; i < 3; i++) frame(i, shots[i].still, (i % 2) * w / 2, Math.floor(i / 2) * h / 2, 0.5);
      frame(3, shots[3].still, w * k / 2, h * k / 2, 1 - k / 2);
    }
    ctx.restore();
  };
}
