// Original artwork for the rooftop stage. Keep the rig in character-height units.
import * as vg from "../../_lib/vg-scene/vg-scene.js";
import * as rig from "../../_lib/vg-story/rig.js";
import * as stage from "../../_lib/vg-story/stage.js";

const TAU = Math.PI * 2;
const { sin, cos } = Math;
const span = (t, a, b) => vg.smooth(vg.invLerp(a, b, t));

// Each row assigns the same roles to a different set of printing inks.
const PALETTES = {
  colour: ["#15162c", "#fff8e6", "#ff5541", "#ffcf37", "#4be5c2", "#2f4180", "#ffa674", "#8958a1", "#73dfdf"],
  ink: ["#161616", "#fffdf4", "#878787", "#f7f4e9", "#cacaca", "#454545", "#eeeade", "#898989", "#bcbab2"],
  risograph: ["#123441", "#fff2cc", "#f95746", "#ffd580", "#5bc3b2", "#12596c", "#ffb78e", "#d87566", "#9edecb"],
};

export function pens(ctx, look, seed) {
  const [ink, paper, red, yellow, mint, blue, skin, dusk, sky] = PALETTES[look];
  const colours = { ink, skin, shirt: red, shirtShade: vg.mix(red, ink, 0.35), hair: ink, pants: blue, shoe: yellow };

  function finish(fill, width = 0, stroke = ink) {
    if (fill) { ctx.fillStyle = fill; ctx.fill(); }
    if (width) {
      ctx.lineJoin = ctx.lineCap = "round";
      ctx.lineWidth = width;
      ctx.strokeStyle = stroke;
      ctx.stroke();
    }
  }

  function box(x, y, w, h, colour, radius = 0, stroke = 0) {
    ctx.beginPath();
    ctx.roundRect(x, y, w, h, radius);
    finish(colour, stroke);
  }

  function ellipse(x, y, rx, ry, colour, width = 0) {
    ctx.beginPath();
    ctx.ellipse(x, y, rx, ry, 0, 0, TAU);
    finish(colour, width);
  }

  function circle(x, y, r, colour, width = 0) {
    ellipse(x, y, r, r, colour, width);
  }

  function arc(x, y, r, start, end, colour, width) {
    ctx.beginPath();
    ctx.arc(x, y, r, start, end);
    finish(null, width, colour);
  }

  function path(points, colour, width = 0, fill = null) {
    ctx.beginPath();
    for (const [x, y] of points) ctx.lineTo(x, y);
    if (fill) ctx.closePath();
    finish(fill, width, colour);
  }

  function star(x, y, r, colour, points = 4) {
    const outline = [];
    for (let j = 0; j < points * 2; j++) {
      const angle = j * Math.PI / points, radius = j % 2 ? r * 0.3 : r;
      outline.push([x + radius * sin(angle), y - radius * cos(angle)]);
    }
    path(outline, null, 0, colour);
  }

  function at(x, y, scale, rotation, draw) {
    ctx.save();
    ctx.translate(x, y);
    ctx.scale(scale, scale);
    ctx.rotate(rotation);
    draw();
    ctx.restore();
  }

  function screen(colour, strength, spacing) {
    const tile = document.createElement("canvas");
    tile.width = tile.height = spacing;
    const g = tile.getContext("2d");
    g.fillStyle = vg.rgba(colour, strength);
    g.beginPath();
    g.arc(spacing / 2, spacing / 2, spacing * 0.24, 0, TAU);
    g.fill();
    return ctx.createPattern(tile, "repeat");
  }
  const tone = screen(ink, look === "colour" ? 0.19 : 0.37, look === "risograph" ? 12 : 8);
  const shade = screen(red, 0.56, 9);

  function rooftop(t, w, h, floor, day) {
    const random = vg.rng(seed + 47);
    const gradient = ctx.createLinearGradient(0, 0, 0, floor);
    gradient.addColorStop(0, day ? sky : vg.mix(blue, ink, 0.48));
    gradient.addColorStop(1, day ? paper : dusk);
    box(0, 0, w, h, gradient);
    box(0, 0, w, h, tone);
    if (day) {
      for (let i = 0; i < 7; i++) {
        const x = i * w / 5 - 140 + 15 * t;
        at(x, floor * (0.25 + 0.35 * random()), 0.7 + random() / 2, 0, () => {
          box(-90, 0, 180, 28, paper, 14);
          circle(-46, -4, 25, paper);
          circle(-3, -18, 42, paper);
          circle(46, 0, 25, paper);
        });
      }
    } else {
      for (let i = 0; i < 86; i++) {
        const x = random() * w, y = random() * floor, r = 1 + random() ** 4 * 13;
        if (r > 6) star(x, y, r * (0.75 + 0.28 * sin(t * 3 + i)), i % 3 ? paper : yellow);
        else circle(x, y, r * 0.52, paper);
      }
    }
    for (const near of [false, true]) {
      // Scrolling can bring another building into view. Keep the two layers
      // independent, with the same buildings on either side of the sunrise.
      const buildings = vg.rng(seed + (near ? 93 : 79));
      const base = vg.mix(day ? sky : blue, ink, near ? 0.5 : 0.14);
      let x = -210 - t * (near ? 19 : 7);
      while (x < w) {
        const width = 60 + buildings() * 95;
        const top = floor - (near ? 30 : 105) - buildings() * floor * 0.21;
        if (buildings() < 0.45) {
          const antenna = x + width * 0.45;
          path([[antenna, top], [antenna, top - 48]], base, 6);
          path([[antenna - 16, top - 34], [antenna + 16, top - 34]], base, 4);
          circle(antenna, top - 48, 4, day ? ink : red);
        }
        box(x, top, width, h - top, base);
        box(x, top, width, 6, near ? ink : base);
        for (let i = 14; i < width - 9; i += 24) {
          for (let y = top + 18; y < floor; y += 28) {
            if (buildings() > 0.57) {
              const light = buildings() > 0.55 ? yellow : dusk;
              box(x + i, y, 10, 14, day ? paper : light);
            }
          }
        }
        x += width + 4;
      }
    }
    box(0, floor - 13, w, h - floor + 13, ink);
    box(0, floor - 6, w, 33, day ? skin : dusk);
    box(0, floor + 33, w, h - floor, day ? red : vg.mix(ink, dusk, 0.5));
    box(0, floor + 33, w, h - floor, tone);
    for (let x = 25; x < w; x += 145) path([[x, floor - 6], [x - 12, floor + 27], [x - 12, h]], ink, 4);
  }

  function human(t, x, floor, size, happy, speaking) {
    const time = rig.hold(t, 12);
    const jump = happy ? sin(Math.PI * vg.invLerp(0.47, 1.14, time)) : 0;
    const point = span(time, 0.28, 0.85) - 0.28 * span(time, 1.55, 2.45);
    const pose = {
      x: 0, lift: jump * 0.20, facing: 1, lean: 0.025 + 0.05 * sin(time * 2),
      head: -0.21 - 0.1 * sin(time * 3), look: 1, brow: happy ? 0.4 : -0.7, mouth: happy ? "grin" : "frown",
      squash: 1 + 0.018 * sin(time * 4) - (happy ? 0.11 * (sin(Math.PI * vg.invLerp(0.2, 0.47, time))
        + sin(Math.PI * vg.invLerp(1.14, 1.49, time))) : 0),
      aL: [-0.36 - jump * 1.78, -0.18 - jump * 0.47],
      aR: [0.32 + point * 1.25, -0.1 + point * 0.55 + 0.18 * sin(time * 6)],
      lL: [-0.18 - 0.27 * jump, 0.06], lR: [0.17 + 0.28 * jump, -0.06],
    };
    const { parts, joints } = rig.humanParts(pose, {
      closed: rig.blinking(time, seed), talk: speaking ? sin(time * 17) > -0.2 : null,
    });
    const map = stage.toScreen({ cx: x, ground: floor, s: size });
    ellipse(x, floor + 5, size * (0.27 - 0.1 * jump), 12, vg.rgba(ink, 0.6));
    for (const group of stage.groups(parts)) {
      for (const s of group.shapes) if (s.o !== false) stage.paint(ctx, s, map, size, ink, { grow: 0.013 });
      for (const s of group.shapes) stage.paint(ctx, s, map, size, colours[s.c]);
    }
    const [cx, cy] = map(joints.chest);
    at(cx, cy, size / 400, 0, () => {
      path([[-26, 2], [-105, -19 + 8 * sin(time * 5)], [-93, -2], [-129, 12 + 9 * sin(time * 4)], [-29, 26]], ink, 6, mint);
      box(-41, -6, 82, 27, mint, 12, 6);
      star(0, 62, 20, paper, 5);
    });
    const [hx, hy] = map(joints.head);
    return [hx + size * 0.18, hy - size * 0.04];
  }

  function robot(t, x, y, scale, happy, reach = 0) {
    const time = rig.hold(t, 12), cy = y + 12 * sin(time * 4);
    at(x, cy, scale, (happy ? 0.21 : 0.11) * sin(time * 4) * (1 - reach), () => {
      path([[0, -51], [0, -103]], ink, 9);
      circle(0, -105, 14, red, 7);
      for (const side of [-1, 1]) box(side * 86 - 12, -28, 24, 52, yellow, 9, 7);
      path([[-30, 93], [0, 140 + sin(time * 17) * 11], [30, 93]], ink, 6, yellow);
      path([[-14, 97], [0, 120 + sin(time * 17) * 6], [14, 97]], null, 0, paper);
      box(-51, 33, 102, 62, mint, 20, 8);
      path([[-14, 77], [14, 77]], ink, 6);
      for (const side of [-1, 1]) {
        const end = side === 1 ? [94 + reach * 112, 79 - 75 * reach] : [-97, 79 + sin(time * 4) * 13 - (happy ? 90 : 0)];
        const arm = [[side * 45, 54], [side * (72 + (side === 1 ? 65 * reach : 0)), 75], end];
        path(arm, ink, 21);
        path(arm, dusk, 8);
        circle(...end, 16, yellow, 7);
      }
      box(-85, -64, 170, 123, paper, 38, 9);
      box(-68, -46, 136, 87, ink, 29);
      for (const side of [-1, 1]) {
        const dx = side * 30 + (reach ? 12 : -9);
        if (happy) path([[dx - 10, 2], [dx, -12], [dx + 10, 2]], mint, 9);
        else box(dx - 7, -23, 14, 34, mint, 7);
      }
    });
    return [x + 56 * scale, cy - 69 * scale];
  }

  return { ink, paper, red, yellow, mint, blue, tone, shade, path, at, box, ellipse, circle, arc, rooftop, human, robot };
}
