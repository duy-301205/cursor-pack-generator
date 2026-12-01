// Rasterize the identical Maple scene with resvg at its declared 4x size.
const { performance } = require("node:perf_hooks");
const fs = require("node:fs");
const path = require("node:path");
const { Resvg } = require("./.tools/node_modules/@resvg/resvg-js");

const directory = path.join(__dirname, "..", "out", "revision-2");
const svg = fs.readFileSync(path.join(directory, "maple-leaf-pointer.svg"));
const rasterize = () => new Resvg(svg).render().asPng();
const started = performance.now();
for (let i = 0; i < 100; i++) rasterize();
const mean = (performance.now() - started) / 100;
fs.writeFileSync(path.join(directory, "maple-resvg-192.png"), rasterize());
console.log(JSON.stringify({ resvg_ms_per_render_100: mean }));
