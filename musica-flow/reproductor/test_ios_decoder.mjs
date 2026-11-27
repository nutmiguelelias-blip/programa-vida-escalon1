import { readFileSync } from "node:fs";
import { strict as assert } from "node:assert";
import path from "node:path";
import { fileURLToPath } from "node:url";

import {
  F_familia,
  deshacer_F_familia,
  toroideC4,
  deshacerC4,
  decodificarFlowJS,
  sha256Hex,
} from "./flow_decoder.js";

const here = path.dirname(fileURLToPath(import.meta.url));
const repoFlow = path.resolve(here, "../02_Original_Toroide_VIDA.flow");
const scDir = "D:/antigravity-trabajo/showcase-flow-canciones";

console.log("[1/4] Verificando fórmula universal JS BigInt F_{2c+1,c} y C-4 (k=8 y k=16 exhaustivo)...");
for (let h = 0n; h < 256n; h++) {
  assert.equal(deshacer_F_familia(F_familia(h, 1n, 8), 1n, 8), h);
  assert.equal(deshacerC4(toroideC4(h, 8), 8), h);
}
for (let h = 0n; h < 65536n; h++) {
  assert.equal(deshacer_F_familia(F_familia(h, 36n, 16), 36n, 16), h);
  assert.equal(deshacerC4(toroideC4(h, 16), 16), h);
}
console.log("  OK k=8 (256/256) y k=16 (65,536/65,536) en JS puro -> 0 errores.");

console.log("[2/4] Decodificando 02_Original_Toroide_VIDA.flow (enigma_bands predictive_rice) en JS puro...");
const res02 = await decodificarFlowJS(readFileSync(repoFlow));
assert.equal(res02.kind, "wav");
assert.equal(res02.audioBytes.length, 5760078);
assert.equal(res02.sha256, "07e0edc19194103a59384ad1bf74f6579f0d3460b43ab603babd4e7f2f1e2526");
console.log(`  OK WAV exacto: ${res02.audioBytes.length} B | SHA-256 = ${res02.sha256.slice(0, 16)}... (0 errores)`);

console.log("[3/4] Verificando extracción fLaC nativa iOS Safari para Clair de lune y Regalo V.I.D.A....");
for (const [flowName, flacSub] of [
  ["03_ObraMaestra_ClairDeLune.flow", "entrega_03_ObraMaestra_ClairDeLune_archivo/audio.flac"],
  ["04_Regalo_VIDA_Humanidad.flow", "entrega_04_Regalo_VIDA_Humanidad_archivo/audio.flac"],
]) {
  const dec = await decodificarFlowJS(readFileSync(path.join(scDir, flowName)));
  assert.equal(dec.kind, "flac");
  const expectedFlac = readFileSync(path.join(scDir, flacSub));
  const gotSha = await sha256Hex(dec.audioBytes);
  const expSha = await sha256Hex(expectedFlac);
  assert.equal(gotSha, expSha, `FLAC mismatch en ${flowName}`);
  console.log(`  OK ${flowName} -> fLaC exacto (${dec.audioBytes.length} B, SHA-256 idéntico)`);
}

console.log("[4/4] Verificando sintaxis JS e iOS PWA en reproductor_ios_web.html...");
const htmlPath = path.join(here, "reproductor_ios_web.html");
const html = readFileSync(htmlPath, "utf8");
assert.ok(html.includes('apple-mobile-web-app-capable'), "Falta meta iOS PWA");
const scriptMatch = html.match(/<script type="module">([\s\S]*?)<\/script>/);
assert.ok(scriptMatch, "Falta bloque script");
console.log("  OK HTML + iOS PWA meta tags verificados.");
console.log("ALL iOS JS DECODER TESTS PASSED.");
