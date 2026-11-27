// Decodificador puro JavaScript (iOS Safari / Mac / Windows / Node.js) para FLOW V.I.D.A.
// Soporta FLOWWAV1 / FLOWMUS1 (modos R, Z, F=pcm_flac, P, J=enigma-pareja) y fórmula universal F_{2c+1,c} / C-4.

const FIXED_TAPS = [
  [],
  [1n],
  [2n, -1n],
  [3n, -3n, 1n],
  [4n, -6n, 4n, -1n],
];

const REV8 = new Uint8Array(256);
for (let i = 0; i < 256; i++) {
  let r = 0;
  for (let b = 0; b < 8; b++) if ((i >> b) & 1) r |= 1 << (7 - b);
  REV8[i] = r;
}

export function floorDiv(a, d) {
  const q = a / d;
  return a % d !== 0n && (a < 0n) !== (d < 0n) ? q - 1n : q;
}

export function hexFromBytes(u8) {
  let out = "";
  for (let i = 0; i < u8.length; i++) out += u8[i].toString(16).padStart(2, "0");
  return out;
}

export async function sha256Hex(u8) {
  if (typeof globalThis.crypto !== "undefined" && globalThis.crypto.subtle) {
    const dig = await globalThis.crypto.subtle.digest("SHA-256", u8);
    return hexFromBytes(new Uint8Array(dig));
  }
  const nodeCrypto = await import("node:crypto");
  return nodeCrypto.createHash("sha256").update(u8).digest("hex");
}

export async function inflateZlib(u8) {
  if (typeof globalThis.DecompressionStream !== "undefined") {
    try {
      const ds = new DecompressionStream("deflate");
      const stream = new Blob([u8]).stream().pipeThrough(ds);
      const buf = await new Response(stream).arrayBuffer();
      return new Uint8Array(buf);
    } catch (_) {
      // Fallback en Node si Blob/DecompressionStream fallara en entorno antiguo
    }
  }
  const nodeZlib = await import("node:zlib");
  return new Uint8Array(nodeZlib.inflateSync(u8));
}

// ===== Fórmula Universal Reversible F_{2c+1, c}, deshacerFFamilia y Toroide C-4 =====

export function F_familia(h, c = 1n, bits = 16) {
  const k = BigInt(bits);
  const mask = (1n << k) - 1n;
  const x = BigInt(h) & mask;
  const a = 2n * BigInt(c) + 1n;
  const cu = BigInt(c);
  return ((a * x + cu) & mask) ^ (x >> 1n);
}

export function deshacer_F_familia(y, c = 1n, bits = 16) {
  const k = BigInt(bits);
  const mask = (1n << k) - 1n;
  const target = BigInt(y) & mask;
  const a = 2n * BigInt(c) + 1n;
  const cu = BigInt(c);
  let h0 = 0n;
  for (let i = 0n; i < k - 1n; i++) {
    const nextBit = ((target >> i) ^ ((a * h0 + cu) >> i)) & 1n;
    h0 |= nextBit << (i + 1n);
  }
  const top = k - 1n;
  const sameTop = ((F_familia(h0, c, bits) >> top) & 1n) === ((target >> top) & 1n);
  return sameTop ? h0 : mask - h0;
}

export function invertirBits(val, bits = 16) {
  const x = BigInt(val);
  if (bits === 8) return BigInt(REV8[Number(x & 0xffn)]);
  if (bits === 16) {
    return (BigInt(REV8[Number(x & 0xffn)]) << 8n) | BigInt(REV8[Number((x >> 8n) & 0xffn)]);
  }
  if (bits === 24) {
    return (
      (BigInt(REV8[Number(x & 0xffn)]) << 16n) |
      (BigInt(REV8[Number((x >> 8n) & 0xffn)]) << 8n) |
      BigInt(REV8[Number((x >> 16n) & 0xffn)])
    );
  }
  if (bits === 32) {
    return (
      (BigInt(REV8[Number(x & 0xffn)]) << 24n) |
      (BigInt(REV8[Number((x >> 8n) & 0xffn)]) << 16n) |
      (BigInt(REV8[Number((x >> 16n) & 0xffn)]) << 8n) |
      BigInt(REV8[Number((x >> 24n) & 0xffn)])
    );
  }
  throw new Error(`bits no soportado: ${bits}`);
}

const CONSTANTES_C4 = [1n, 36n, 221n, 250n];

export function toroideC4(h, bits = 16) {
  let x = BigInt(h);
  for (const c of CONSTANTES_C4) {
    x = invertirBits(F_familia(x, c, bits), bits);
  }
  return x;
}

export function deshacerC4(y, bits = 16) {
  let x = BigInt(y);
  for (let i = CONSTANTES_C4.length - 1; i >= 0; i--) {
    x = deshacer_F_familia(invertirBits(x, bits), CONSTANTES_C4[i], bits);
  }
  return x;
}

// ===== Helpers binarios PCM y Levantamiento de Subbandas =====

function readInt64Planes(data, offset, count, width) {
  const out = new Array(count);
  for (let i = 0; i < count; i++) {
    let w = 0n;
    for (let p = width - 1; p >= 0; p--) {
      w = (w << 8n) | BigInt(data[offset + p * count + i]);
    }
    if (width === 8 && (w & (1n << 63n))) w -= 1n << 64n;
    out[i] = w;
  }
  return out;
}

function unzigzag(code) {
  return (code >> 1n) ^ -(code & 1n);
}

function bandSizes(count) {
  const sizes = [];
  let c = count;
  for (let i = 0; i < 3; i++) {
    if (c < 2) break;
    sizes.push(Math.floor(c / 2));
    c = Math.floor((c + 1) / 2);
  }
  sizes.reverse();
  return [c, ...sizes];
}

function edgeAt(arr, idx) {
  if (idx < 0) return arr[0];
  if (idx >= arr.length) return arr[arr.length - 1];
  return arr[idx];
}

function bandPrediction(even, oddLen) {
  const pred = new Array(oddLen);
  for (let i = 0; i < oddLen; i++) {
    const e_m1 = edgeAt(even, i - 1);
    const e_0 = edgeAt(even, i);
    const e_p1 = edgeAt(even, i + 1);
    const e_p2 = edgeAt(even, i + 2);
    pred[i] = floorDiv(9n * (e_0 + e_p1) - e_m1 - e_p2 + 8n, 16n);
  }
  return pred;
}

function bandUpdate(detail, evenLen) {
  // Replica exacta de: extended = np.pad(detail, (1, evenLen - len(detail)), mode="edge")
  // return (extended[:-1] + extended[1:] + 2) // 4
  const padRight = evenLen - detail.length;
  const extLen = detail.length + 1 + padRight;
  const getExt = (j) => {
    if (j <= 0) return detail[0];
    if (j - 1 < detail.length) return detail[j - 1];
    return detail[detail.length - 1];
  };
  const upd = new Array(evenLen);
  for (let i = 0; i < evenLen; i++) {
    if (i + 1 >= extLen) break;
    upd[i] = floorDiv(getExt(i) + getExt(i + 1) + 2n, 4n);
  }
  return upd;
}

function joinLevel(low, detail) {
  const evenLen = low.length;
  const upd = bandUpdate(detail, evenLen);
  const even = new Array(evenLen);
  for (let i = 0; i < evenLen; i++) even[i] = low[i] - upd[i];
  const pred = bandPrediction(even, detail.length);
  const values = new Array(evenLen + detail.length);
  for (let i = 0; i < evenLen; i++) values[2 * i] = even[i];
  for (let i = 0; i < detail.length; i++) values[2 * i + 1] = detail[i] + pred[i];
  return values;
}

function bandSynthesis(bands) {
  let low = bands[0];
  for (let i = 1; i < bands.length; i++) low = joinLevel(low, bands[i]);
  return low;
}

function unpackPredictiveBand(raw, count) {
  const FRAME = 1024;
  const TAPS = 8;
  const width = Math.min(count, FRAME);
  const blocks = Math.floor((count + width - 1) / width);
  const coded = width - TAPS;
  const dv = new DataView(raw.buffer, raw.byteOffset, raw.byteLength);

  const modes = raw.subarray(0, blocks);
  const params = raw.subarray(blocks, 2 * blocks);
  let adaptiveCount = 0;
  for (let b = 0; b < blocks; b++) if (modes[b] === 5) adaptiveCount++;

  const coeffStart = 2 * blocks;
  const coeffEnd = coeffStart + adaptiveCount * TAPS * 2;
  const headsEnd = coeffEnd + blocks * TAPS * 8;

  const learned = [];
  let loff = coeffStart;
  for (let i = 0; i < adaptiveCount; i++) {
    const row = new Array(TAPS);
    for (let t = 0; t < TAPS; t++) {
      row[t] = BigInt(dv.getInt16(loff, true));
      loff += 2;
    }
    learned.push(row);
  }

  const headsFlat = readInt64Planes(raw, coeffEnd, blocks * TAPS, 8);
  let cursor = headsEnd;
  const unaryBits = dv.getUint32(cursor, true);
  cursor += 4;
  const unaryBytes = Math.floor((unaryBits + 7) / 8);
  const total = coded * blocks;

  const quotients = new Int32Array(total);
  let qIdx = 0;
  let prevPos = -1;
  for (let bitIdx = 0; bitIdx < unaryBits; bitIdx++) {
    const byteVal = raw[cursor + (bitIdx >> 3)];
    if ((byteVal >> (7 - (bitIdx & 7))) & 1) {
      quotients[qIdx++] = bitIdx - prevPos - 1;
      prevPos = bitIdx;
    }
  }
  if (qIdx !== total) throw new Error(`Rice unario inválido: ${qIdx} != ${total}`);
  cursor += unaryBytes;

  const codes = new Array(total);
  for (let b = 0; b < blocks; b++) {
    const pShift = BigInt(params[b]);
    const base = b * coded;
    for (let j = 0; j < coded; j++) {
      codes[base + j] = BigInt(quotients[base + j]) << pShift;
    }
  }

  const distinctParams = Array.from(new Set(params)).filter((k) => k > 0).sort((a, b) => a - b);
  for (const k of distinctParams) {
    const selectedBlocks = [];
    for (let b = 0; b < blocks; b++) if (params[b] === k) selectedBlocks.push(b);
    const n = selectedBlocks.length * coded;
    const end = cursor + Math.floor((k * n + 7) / 8);
    const packed = raw.subarray(cursor, end);
    cursor = end;

    let bitCursor = 0;
    for (const b of selectedBlocks) {
      const base = b * coded;
      for (let j = 0; j < coded; j++) {
        let rem = 0n;
        for (let r = 0; r < k; r++) {
          const bit = (packed[bitCursor >> 3] >> (7 - (bitCursor & 7))) & 1;
          rem = (rem << 1n) | BigInt(bit);
          bitCursor++;
        }
        codes[base + j] |= rem;
      }
    }
  }

  const out = new Array(blocks * width);
  let adapIdx = 0;
  for (let b = 0; b < blocks; b++) {
    const m = modes[b];
    let taps;
    if (m === 5) {
      taps = learned[adapIdx++];
    } else if (m === 0) {
      taps = [];
    } else {
      taps = FIXED_TAPS[m].map((v) => v << 10n);
    }

    const row = new Array(width);
    for (let t = 0; t < TAPS; t++) row[t] = headsFlat[b * TAPS + t];
    const cBase = b * coded;
    for (let i = TAPS; i < width; i++) {
      const res = unzigzag(codes[cBase + (i - TAPS)]);
      let pred = 0n;
      for (let lag = 0; lag < taps.length; lag++) pred += taps[lag] * row[i - 1 - lag];
      row[i] = res + (pred >> 10n);
    }
    const oBase = b * width;
    for (let i = 0; i < width; i++) out[oBase + i] = row[i];
  }
  return out.slice(0, count);
}

async function decodeEnigmaBands(payload, count) {
  const dv = new DataView(payload.buffer, payload.byteOffset, payload.byteLength);
  const sizes = bandSizes(count);
  const bands = [];
  let cursor = 0;
  for (const sz of sizes) {
    const mode = payload[cursor];
    const length = dv.getUint32(cursor + 1, true);
    cursor += 5;
    const bandPayload = payload.subarray(cursor, cursor + length);
    cursor += length;
    if (mode !== 1) throw new Error(`Modo de subbanda no soportado en JS puro (mode=${mode})`);
    const raw = await inflateZlib(bandPayload);
    bands.push(unpackPredictiveBand(raw, sz));
  }
  return bandSynthesis(bands);
}

function decodeRiceChannel(payload, count, bits) {
  const BLOCK_SIZE = 512;
  const dv = new DataView(payload.buffer, payload.byteOffset, payload.byteLength);
  const midpoint = 1n << BigInt(bits - 1);
  const mask = (1n << BigInt(bits)) - 1n;
  const restored = new Array(count);
  let cursor = 0;
  let outPos = 0;

  while (outPos < count) {
    const bCount = Math.min(BLOCK_SIZE, count - outPos);
    const desc = payload[cursor];
    const unaryBits = dv.getUint16(cursor + 1, true);
    cursor += 3;
    const order = desc >> 5;
    const k = desc & 31;
    const coded = bCount - order;

    let warm = new Array(order);
    for (let i = 0; i < order; i++) {
      warm[i] = BigInt(dv.getInt32(cursor, true));
      cursor += 4;
    }
    const unaryBytes = Math.floor((unaryBits + 7) / 8);
    const quotients = new Int32Array(coded);
    let qIdx = 0;
    let prevPos = -1;
    for (let b = 0; b < unaryBits; b++) {
      if ((payload[cursor + (b >> 3)] >> (7 - (b & 7))) & 1) {
        quotients[qIdx++] = b - prevPos - 1;
        prevPos = b;
      }
    }
    cursor += unaryBytes;

    const lowerBytes = Math.floor((coded * k + 7) / 8);
    let vals = new Array(coded);
    let bitPos = 0;
    for (let j = 0; j < coded; j++) {
      let code = BigInt(quotients[j]) << BigInt(k);
      for (let r = 0; r < k; r++) {
        const bit = (payload[cursor + (bitPos >> 3)] >> (7 - (bitPos & 7))) & 1;
        code |= BigInt(bit);
        if (r + 1 < k) code <<= 1n; // Wait: rebuild carefully without extra shift
        bitPos++;
      }
      // Reconstruir exactamente bit a bit con desplazamiento previo
      vals[j] = code;
    }
    // Corregir cálculo exacto cuando k > 0
    if (k > 0) {
      let bp = 0;
      for (let j = 0; j < coded; j++) {
        let rem = 0n;
        for (let r = 0; r < k; r++) {
          const bit = (payload[cursor + (bp >> 3)] >> (7 - (bp & 7))) & 1;
          rem = (rem << 1n) | BigInt(bit);
          bp++;
        }
        vals[j] = unzigzag((BigInt(quotients[j]) << BigInt(k)) | rem);
      }
    } else {
      for (let j = 0; j < coded; j++) vals[j] = unzigzag(BigInt(quotients[j]));
    }
    cursor += lowerBytes;

    const initials = [];
    for (let o = 0; o < order; o++) {
      initials.push(warm[0]);
      const nextWarm = new Array(warm.length - 1);
      for (let i = 0; i < nextWarm.length; i++) nextWarm[i] = warm[i + 1] - warm[i];
      warm = nextWarm;
    }
    for (let o = initials.length - 1; o >= 0; o--) {
      const nextVals = new Array(vals.length + 1);
      let acc = initials[o] & mask;
      nextVals[0] = acc;
      for (let i = 0; i < vals.length; i++) {
        acc = (acc + vals[i]) & mask;
        nextVals[i + 1] = acc;
      }
      vals = nextVals;
    }
    for (let i = 0; i < bCount; i++) {
      restored[outPos++] = ((vals[i] + midpoint) & mask) - midpoint;
    }
  }
  return restored;
}

async function decodeWordsChannel(payload, count, bits) {
  const width = bits / 8;
  const raw = await inflateZlib(payload);
  const mask = (1n << BigInt(bits)) - 1n;
  const midpoint = 1n << BigInt(bits - 1);
  const planes = readInt64Planes(raw, 0, count, width);
  const out = new Array(count);
  let delta = 0n;
  let acc = 0n;
  for (let i = 0; i < count; i++) {
    const res = unzigzag(planes[i]);
    delta = (delta + res) & mask;
    acc = (acc + delta) & mask;
    out[i] = (acc ^ midpoint) - midpoint;
  }
  return out;
}

function tileChannel(samples, total) {
  if (samples.length === total) return samples;
  const out = new Array(total);
  for (let i = 0; i < total; i++) out[i] = samples[i % samples.length];
  return out;
}

function packSamplesBytes(samples, bits) {
  const width = bits / 8;
  const out = new Uint8Array(samples.length * width);
  for (let i = 0; i < samples.length; i++) {
    let v = samples[i];
    if (bits === 8) {
      out[i] = Number(v + 128n) & 0xff;
    } else {
      for (let lane = 0; lane < width; lane++) {
        out[i * width + lane] = Number((v >> BigInt(8 * lane)) & 0xffn);
      }
    }
  }
  return out;
}

function unpackChannelBytes(u8, bits) {
  const width = bits / 8;
  const count = Math.floor(u8.length / width);
  const out = new Array(count);
  const sign = 1n << BigInt(bits - 1);
  for (let i = 0; i < count; i++) {
    if (bits === 8) {
      out[i] = BigInt(u8[i]) - 128n;
    } else {
      let v = 0n;
      for (let lane = 0; lane < width; lane++) {
        v |= BigInt(u8[i * width + lane]) << BigInt(8 * lane);
      }
      out[i] = (v ^ sign) - sign;
    }
  }
  return out;
}

function signedResidue(val, bits) {
  const half = 1n << BigInt(bits - 1);
  const mask = 2n * half - 1n;
  return ((val + half) & mask) - half;
}

export async function decodificarFlowJS(flowBytes) {
  const u8 = flowBytes instanceof Uint8Array ? flowBytes : new Uint8Array(flowBytes);
  if (u8.length < 49) throw new Error("Archivo .flow demasiado corto");
  const magic = String.fromCharCode(...u8.subarray(0, 8));
  if (magic !== "FLOWWAV1" && magic !== "VIDAWV01" && magic !== "FLOWMUS1") {
    throw new Error(`Firma no reconocida: ${magic}`);
  }
  const dv = new DataView(u8.buffer, u8.byteOffset, u8.byteLength);
  const originalSize = Number(dv.getBigUint64(8, true));
  const expectedSha = hexFromBytes(u8.subarray(16, 48));
  const mode = String.fromCharCode(u8[48]);
  const body = u8.subarray(49);

  if (mode === "R" || mode === "Z") {
    const raw = mode === "R" ? body : await inflateZlib(body);
    const actualSha = await sha256Hex(raw);
    if (actualSha !== expectedSha) throw new Error("SHA-256 no coincide");
    return { kind: magic === "FLOWMUS1" ? "opaque" : "wav", audioBytes: raw, sha256: actualSha, storage: mode === "R" ? "literal" : "deflate" };
  }

  if (mode !== "P" && mode !== "J" && mode !== "F") {
    throw new Error(`Modo de almacenamiento desconocido: ${mode}`);
  }

  // PCM_HEADER = <IHHQQQ (32 bytes)
  const bdv = new DataView(body.buffer, body.byteOffset, body.byteLength);
  const rate = bdv.getUint32(0, true);
  const channels = bdv.getUint16(4, true);
  const bits = bdv.getUint16(6, true);
  const prefix = Number(bdv.getBigUint64(8, true));
  const suffix = Number(bdv.getBigUint64(16, true));
  const compressedSize = Number(bdv.getBigUint64(24, true));

  const containerData = await inflateZlib(body.subarray(32, 32 + compressedSize));
  const payload = body.subarray(32 + compressedSize);
  const frames = Math.floor((originalSize - prefix - suffix) / (channels * (bits / 8)));

  if (mode === "F") {
    // pcm_flac: payload es un flujo fLaC estándar nativo decodificable por Safari iOS AudioContext
    return {
      kind: "flac",
      audioBytes: payload,
      containerPrefix: containerData.subarray(0, prefix),
      containerSuffix: containerData.subarray(prefix),
      expectedWavSha256: expectedSha,
      storage: "pcm_flac",
      pcm: { rate, channels, bits, frames, durationSeconds: frames / rate },
    };
  }

  // P o J: decodificación nativa 100 % en JS puro sin FFmpeg
  const chSamples = [];
  let cursor = 0;
  for (let c = 0; c < channels; c++) {
    const cdv = new DataView(payload.buffer, payload.byteOffset + cursor, 17);
    const method = payload[cursor];
    const storedCount = Number(cdv.getBigUint64(1, true));
    const payloadLen = Number(cdv.getBigUint64(9, true));
    cursor += 17;
    const chPayload = payload.subarray(cursor, cursor + payloadLen);
    cursor += payloadLen;

    let decoded;
    if (method === 0) decoded = unpackChannelBytes(chPayload, bits);
    else if (method === 1) decoded = await decodeWordsChannel(chPayload, storedCount, bits);
    else if (method === 3) decoded = unpackChannelBytes(await inflateZlib(chPayload), bits);
    else if (method === 4) decoded = await decodeWordsChannel(chPayload, storedCount, bits);
    else if (method === 7) decoded = decodeRiceChannel(chPayload, storedCount, bits);
    else if (method === 8) decoded = await decodeEnigmaBands(chPayload, storedCount);
    else throw new Error(`Método de canal no soportado en navegador (method=${method})`);

    chSamples.push(tileChannel(decoded, frames));
  }

  if (mode === "J" && channels === 2) {
    const left = chSamples[0];
    const diff = chSamples[1];
    const right = new Array(frames);
    for (let i = 0; i < frames; i++) right[i] = signedResidue(left[i] + diff[i], bits);
    chSamples[1] = right;
  }

  const width = bits / 8;
  const chBytes = chSamples.map((s) => packSamplesBytes(s, bits));
  const pcmLen = frames * channels * width;
  const wav = new Uint8Array(containerData.length + pcmLen);
  wav.set(containerData.subarray(0, prefix), 0);
  let wp = prefix;
  for (let f = 0; f < frames; f++) {
    for (let c = 0; c < channels; c++) {
      for (let lane = 0; lane < width; lane++) {
        wav[wp++] = chBytes[c][f * width + lane];
      }
    }
  }
  wav.set(containerData.subarray(prefix), wp);

  const actualSha = await sha256Hex(wav);
  if (actualSha !== expectedSha) {
    throw new Error(`SHA-256 WAV no coincide: esperado ${expectedSha}, obtenido ${actualSha}`);
  }
  return {
    kind: "wav",
    audioBytes: wav,
    sha256: actualSha,
    storage: mode === "J" ? "pcm_left_difference" : "pcm",
    pcm: { rate, channels, bits, frames, durationSeconds: frames / rate },
  };
}
