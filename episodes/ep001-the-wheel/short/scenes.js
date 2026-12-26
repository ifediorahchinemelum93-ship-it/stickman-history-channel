// Episode 1 — The Wheel. All times are local to each clip; narration drives the cues.
const film = SM.film();

// A deterministic, illustrative solid wooden wheel with a fixed oak axle.
// The drawing is intentionally schematic, not a measured reconstruction.
function makeWheel(sc, x, y, r, hidden) {
  const g = sc.group({ x, y, layer: "back", hidden });
  const ink = sc.col("ink"), evidence = sc.col("a3"), paper = sc.col("paper");
  const stroke = Math.max(7, r * 0.04);
  SM.el("rect", {
    x: -r * 1.25, y: -r * 0.09, width: r * 2.5, height: r * 0.18,
    rx: r * 0.05, fill: evidence, stroke: ink, "stroke-width": stroke
  }, g.el);
  SM.el("circle", {
    cx: 0, cy: 0, r, fill: paper, stroke: ink, "stroke-width": stroke
  }, g.el);
  [[-0.72, -0.72, 0.72, 0.72], [-0.72, 0.72, 0.72, -0.72]].forEach(v => {
    SM.el("line", {
      x1: v[0] * r, y1: v[1] * r, x2: v[2] * r, y2: v[3] * r,
      stroke: evidence, "stroke-width": stroke * 1.25, "stroke-linecap": "round"
    }, g.el);
  });
  SM.el("rect", {
    x: -r * 0.14, y: -r * 0.14, width: r * 0.28, height: r * 0.28,
    fill: evidence, stroke: ink, "stroke-width": stroke * 0.7
  }, g.el);
  return g;
}

// Custom portrait cards avoid the landscape-oriented automatic title presets.
// The film.json intro/outro entries still provide their durations and SFX.
film.scene("intro", sc => {
  sc._titled = true; // custom card; skip the automatic preset
  const cart = sc.prop("cart", { x: sc.cx, y: 430, size: 210, layer: "ui" });
  cart.pulse(0.35, 1.08);
  const line1 = sc.text("Who invented", { y: 790, size: 100, width: 960 });
  line1.in(0.65, "rise");
  const line2 = sc.text("[the wheel]?", { y: 930, size: 100, width: 960, accent: "a1" });
  line2.in(0.85, "rise");
  const subtitle = sc.text("Episode 1 · evidence vs. certainty", { y: 1100, size: 42, font: "body", weight: 600, color: "muted", width: 900 });
  subtitle.in(1.15, "fade");
  cart.wobble(1.75, 0.6, 4);
  line2.pulse(2.25, 1.04);
});

film.scene("outro", sc => {
  sc._titled = true; // custom portrait follow card
  const cart = sc.prop("cart", { x: sc.cx, y: 420, size: 180, layer: "ui", hidden: true });
  cart.pop(0.1, 0.5);
  const line1 = sc.text("OLDEST SURVIVOR", { y: 720, size: 82, width: 960 });
  line1.in(0.25, "rise");
  const line2 = sc.text("≠ [FIRST INVENTION]", { y: 860, size: 82, width: 960, accent: "a1" });
  line2.in(0.45, "rise");
  const tagline = sc.text("The first wheel's origin is unconfirmed", { y: 1030, size: 42, font: "body", weight: 600, color: "muted", width: 900, lineHeight: 1.25 });
  tagline.in(0.7, "fade");
  const cta = sc.button("Follow for the full episode", { x: sc.cx, y: 1210, size: 42, w: 860 });
  cta.pop(0.95, 0.4);
  cart.wobble(1.5, 0.6, 4);
  cta.pulse(1.8);
  cta.pulse(2.7);
});

film.scene("hook", sc => {
  sc.enter("fade");
  sc.ground();
  const guide = sc.character("scientist", { x: 205, size: 430, face: "dots" });
  const cart = sc.prop("cart", { x: 760, y: sc.groundY - 120, size: 300, hidden: true });
  cart.pop(0.35);

  const date = sc.text("3500 BCE", { y: 360, size: 126, color: "a1" });
  date.in(sc.cue("thirty-five") - 0.15, "slam");
  const unknown = sc.text("FIRST INVENTOR: [UNKNOWN]", { y: 550, size: 58, accent: "a1", width: 940 });
  unknown.in(sc.cue("know") - 0.1, "pop");
  guide.point(760, 1100, sc.cue("invented"));

  unknown.out(sc.cue("oldest") - 0.35, "fade", 0.25);
  const oldest = sc.text("OLDEST SURVIVOR: [A CLUE]", { y: 550, size: 58, accent: "a3", width: 940 });
  oldest.in(sc.cue("oldest") + 0.05, "rise");
  cart.pulse(sc.cue("oldest"));
  guide.shrug(sc.cue("not"));
  guide.point(760, 1100, sc.cue("first"));
  cart.wobble(sc.cue(["wheel", 1]), 0.8, 4);
  sc.camera.push(0.2, sc.dur - 0.4, 1.04);
  sc.exit("wipe-up");
});

film.scene("ljubljana", sc => {
  sc.enter("wipe-up");
  sc.ground();
  const title = sc.text("LJUBLJANA MARSHES", { y: 220, size: 72, color: "a2", width: 960 });
  title.in(0.2, "words");
  const subtitle = sc.text("SLOVENIA · c. 3300 BCE", { y: 340, size: 54, font: "body", weight: 600, color: "muted" });
  subtitle.in(0.5, "rise");

  const wheel = makeWheel(sc, 620, sc.groundY - 235, 235, true);
  wheel.pop(0.6);
  const guide = sc.character("grad", { x: 185, size: 420, face: "dots" });
  guide.point(620, 1080, sc.cue("archaeologists"));
  wheel.pulse(sc.cue("wooden"));

  subtitle.swap("OLDEST KNOWN WOODEN WHEEL", sc.cue("oldest"), 0.4);
  sc.to(subtitle.el, { color: sc.col("a3"), duration: 0.3 }, sc.cue("oldest"));
  wheel.pulse(sc.cue("oldest"));
  guide.nod(sc.cue("oldest"), 2);
  sc.camera.push(0.3, sc.dur - 0.5, 1.05);
  sc.exit("wipe-left");
});

film.scene("distinction", sc => {
  sc.enter("wipe-left");
  sc.ground();
  const title = sc.text("OLD SURVIVOR", { y: 240, size: 76, width: 960 });
  title.in(0.2, "rise");
  const title2 = sc.text("≠ [FIRST INVENTION]", { y: 370, size: 76, width: 960, accent: "a1" });
  title2.in(0.35, "rise");
  const subtitle = sc.text("ORIGIN: [UNCONFIRMED]", { y: 500, size: 54, accent: "a1" });
  subtitle.in(sc.cue(["first", 1]) - 0.2, "pop");

  const wheel = makeWheel(sc, 720, 850, 145, true);
  wheel.pop(0.4);
  const question = sc.prop("question", { x: 720, y: 1210, size: 180, accent: "a1", hidden: true });
  const guide = sc.character("scientist", { x: 200, size: 420, face: "dots" });
  guide.point(720, 850, sc.cue("survivor"));
  wheel.pulse(sc.cue("old"));
  guide.shrug(sc.cue("who"));
  question.pop(sc.cue("who") - 0.1);
  question.pulse(sc.cue(["first", 1]));
  sc.camera.push(0.2, sc.dur - 0.4, 1.04);
  sc.exit("wipe-right");
});

film.scene("origin", sc => {
  sc.enter("wipe-right");
  sc.ground();
  const title = sc.text("AROUND [3500 BCE]", { y: 230, size: 104, accent: "a1" });
  title.in(0.2, "slam");
  const subtitle = sc.text("EARLY USE ≠ [CONFIRMED ORIGIN]", { y: 390, size: 56, width: 940, accent: "a1" });
  subtitle.in(sc.cue("does") - 0.2, "pop");

  const map = sc.prop("map", { x: 720, y: 850, size: 360, hidden: true });
  map.pop(0.5);
  const pins = [[650, 760], [790, 820], [700, 940]].map(([x, y]) =>
    sc.prop("mappin", { x, y, size: 90, accent: "a2", hidden: true })
  );
  const question = sc.prop("question", { x: 720, y: 1240, size: 160, accent: "a1", hidden: true });
  const guide = sc.character("scientist", { x: 200, size: 420, face: "dots" });
  guide.think(0.4, 1.2);
  guide.point(720, 850, sc.cue("vehicles"));
  pins.forEach((pin, i) => pin.pop(sc.cue("several") + i * 0.25));
  guide.shrug(sc.cue("does"));
  question.pop(sc.cue("does") + 0.2);
  question.pulse(sc.cue("mystery"));
  guide.wave(sc.cue("Follow"));
  sc.camera.push(0.2, sc.dur - 0.4, 1.04);
});
