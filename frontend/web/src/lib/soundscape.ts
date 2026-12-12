// Sleep and focus sounds (Phase 22), made in the browser with the Web Audio API: no recordings to license or download, so
// they work offline and loop without a seam. Each sound is shaped noise: rain and wind are filtered pink noise, waves are
// brown noise that swells and falls about every 12 seconds, the fireplace adds sparse crackles, and so on. Up to 3 sounds
// play together, each with its own volume, and a sleep timer fades everything out over the last minute.
import type { SoundId } from "./mind-content";

export const MAX_SOUNDS = 3;
type Voice = { gain: GainNode; stop: () => void };
type Ctx = AudioContext;

const audioContext = (): (new () => Ctx) | null => typeof window === "undefined" ? null
  : window.AudioContext ?? (window as unknown as { webkitAudioContext?: new () => Ctx }).webkitAudioContext ?? null;
export const soundAvailable = () => !!audioContext();

function noise(ctx: Ctx, kind: "white" | "pink" | "brown" | "crackle", seconds = 6): AudioBuffer {
  const n = ctx.sampleRate * seconds, buffer = ctx.createBuffer(2, n, ctx.sampleRate);
  for (let ch = 0; ch < 2; ch++) {
    const out = buffer.getChannelData(ch);
    let b0 = 0, b1 = 0, b2 = 0, b3 = 0, b4 = 0, b5 = 0, b6 = 0, last = 0, crack = 0;
    for (let i = 0; i < n; i++) {
      const w = Math.random() * 2 - 1;
      if (kind === "white") out[i] = w * 0.5;
      else if (kind === "pink") {   // Paul Kellet's filter
        b0 = 0.99886 * b0 + w * 0.0555179; b1 = 0.99332 * b1 + w * 0.0750759; b2 = 0.969 * b2 + w * 0.153852; b3 = 0.8665 * b3 + w * 0.3104856;
        b4 = 0.55 * b4 + w * 0.5329522; b5 = -0.7616 * b5 - w * 0.016898; out[i] = (b0 + b1 + b2 + b3 + b4 + b5 + b6 + w * 0.5362) * 0.11; b6 = w * 0.115926;
      } else if (kind === "brown") { last = (last + 0.02 * w) / 1.02; out[i] = last * 3.5; }
      else {                       // crackle: rare sharp pops that die away quickly
        if (Math.random() < 0.00035) crack = (Math.random() * 0.7 + 0.3) * (Math.random() < 0.5 ? -1 : 1);
        out[i] = crack * w; crack *= 0.993;
      }
    }
    if (kind !== "crackle") {   // fade the loop's ends into each other so it never clicks
      const fade = Math.floor(ctx.sampleRate * 0.05);
      for (let i = 0; i < fade; i++) { const k = i / fade; out[n - fade + i] = out[n - fade + i] * (1 - k) + out[i] * k; }
    }
  }
  return buffer;
}

function lfo(ctx: Ctx, hz: number, depth: number, target: AudioParam) {
  const osc = ctx.createOscillator(), g = ctx.createGain();
  osc.frequency.value = hz; g.gain.value = depth; osc.connect(g).connect(target); osc.start();
  return osc;
}

/** Builds one sound into `out`; returns what to stop. */
function build(ctx: Ctx, id: SoundId, out: AudioNode, buffers: Map<string, AudioBuffer>): (AudioScheduledSourceNode)[] {
  const buf = (k: "white" | "pink" | "brown" | "crackle") => { if (!buffers.has(k)) buffers.set(k, noise(ctx, k, k === "crackle" ? 5 : 6)); return buffers.get(k)!; };
  const source = (k: "white" | "pink" | "brown" | "crackle", rate = 1) => { const s = ctx.createBufferSource(); s.buffer = buf(k); s.loop = true; s.playbackRate.value = rate; return s; };
  const filter = (type: BiquadFilterType, hz: number, q = 0.7) => { const f = ctx.createBiquadFilter(); f.type = type; f.frequency.value = hz; f.Q.value = q; return f; };
  const gain = (v: number) => { const g = ctx.createGain(); g.gain.value = v; return g; };
  const nodes: AudioScheduledSourceNode[] = [];
  switch (id) {
    case "white": { const s = source("white"); s.connect(filter("lowpass", 9000)).connect(gain(0.35)).connect(out); nodes.push(s); break; }
    case "pink": { const s = source("pink"); s.connect(gain(0.9)).connect(out); nodes.push(s); break; }
    case "brown": { const s = source("brown"); s.connect(filter("lowpass", 800)).connect(gain(0.9)).connect(out); nodes.push(s); break; }
    case "rain": {
      const s = source("pink"), hiss = source("white", 0.9), g = gain(0.8);
      s.connect(filter("highpass", 350)).connect(filter("lowpass", 7000)).connect(g).connect(out);
      hiss.connect(filter("bandpass", 4500, 0.4)).connect(gain(0.12)).connect(out);
      nodes.push(s, hiss, lfo(ctx, 0.23, 0.12, g.gain)); break;
    }
    case "ocean": {
      const s = source("brown"), f = filter("lowpass", 700), g = gain(0.55);
      s.connect(f).connect(g).connect(out);
      nodes.push(s, lfo(ctx, 0.083, 0.45, g.gain), lfo(ctx, 0.083, 350, f.frequency)); break;
    }
    case "wind": {
      const s = source("pink"), f = filter("bandpass", 600, 1.2), g = gain(1.1);
      s.connect(f).connect(g).connect(out);
      nodes.push(s, lfo(ctx, 0.05, 320, f.frequency), lfo(ctx, 0.031, 0.35, g.gain)); break;
    }
    case "stream": {
      const s = source("white"), f = filter("bandpass", 2200, 0.6), g = gain(0.5);
      s.connect(f).connect(g).connect(out);
      nodes.push(s, lfo(ctx, 3.1, 250, f.frequency), lfo(ctx, 0.4, 0.08, g.gain)); break;
    }
    case "fire": {
      const base = source("brown"), crackle = source("crackle");
      base.connect(filter("lowpass", 450)).connect(gain(0.7)).connect(out);
      crackle.connect(filter("highpass", 1800)).connect(gain(0.9)).connect(out);
      nodes.push(base, crackle); break;
    }
    case "fan": {
      const s = source("brown"), air = source("pink");
      s.connect(filter("lowpass", 260)).connect(gain(1)).connect(out);
      air.connect(filter("lowpass", 1400)).connect(gain(0.25)).connect(out);
      nodes.push(s, air); break;
    }
  }
  nodes.forEach(n => { if ((n as AudioBufferSourceNode).buffer !== undefined) n.start(); });
  return nodes;
}

/** A small mixer: toggle sounds, set each one's volume, fade out after a set time. */
export class Soundscape {
  private ctx: Ctx | null = null;
  private master: GainNode | null = null;
  private voices = new Map<SoundId, Voice>();
  private buffers = new Map<string, AudioBuffer>();
  private timer: ReturnType<typeof setTimeout> | null = null;

  private ensure(): Ctx | null {
    if (this.ctx) { if (this.ctx.state === "suspended") void this.ctx.resume(); return this.ctx; }
    const C = audioContext(); if (!C) return null;
    this.ctx = new C(); this.master = this.ctx.createGain(); this.master.gain.value = 0.8; this.master.connect(this.ctx.destination);
    return this.ctx;
  }
  playing(): SoundId[] { return [...this.voices.keys()]; }
  has(id: SoundId) { return this.voices.has(id); }

  /** Starts a sound (false when 3 already play or audio is unavailable) or stops it. */
  toggle(id: SoundId, volume = 0.7): boolean {
    if (this.voices.has(id)) { this.stopOne(id); return true; }
    if (this.voices.size >= MAX_SOUNDS) return false;
    const ctx = this.ensure(); if (!ctx || !this.master) return false;
    if (this.timer === null) this.master.gain.setTargetAtTime(0.8, ctx.currentTime, 0.1);
    const g = ctx.createGain(); g.gain.setValueAtTime(0, ctx.currentTime); g.gain.linearRampToValueAtTime(volume, ctx.currentTime + 1.5); g.connect(this.master);
    const nodes = build(ctx, id, g, this.buffers);
    this.voices.set(id, { gain: g, stop: () => { nodes.forEach(n => { try { n.stop(); } catch { /* already stopped */ } }); g.disconnect(); } });
    return true;
  }
  volume(id: SoundId, v: number) { const voice = this.voices.get(id); if (voice && this.ctx) voice.gain.gain.setTargetAtTime(Math.max(0, Math.min(1, v)), this.ctx.currentTime, 0.05); }
  private stopOne(id: SoundId) {
    const voice = this.voices.get(id); if (!voice || !this.ctx) return;
    this.voices.delete(id); voice.gain.gain.setTargetAtTime(0, this.ctx.currentTime, 0.25); setTimeout(voice.stop, 1200);
  }
  /** Fades everything out over the last minute of `minutes`, then stops. 0 cancels the timer. */
  sleepTimer(minutes: number, onEnd?: () => void) {
    if (this.timer) clearTimeout(this.timer); this.timer = null;
    if (!minutes) return;
    const fadeAt = Math.max(0, minutes * 60 - 60) * 1000;
    this.timer = setTimeout(() => {
      if (this.ctx && this.master) this.master.gain.setTargetAtTime(0, this.ctx.currentTime, 15);
      this.timer = setTimeout(() => { this.stopAll(); onEnd?.(); }, 60000);
    }, fadeAt);
  }
  stopAll() {
    if (this.timer) clearTimeout(this.timer); this.timer = null;
    for (const id of [...this.voices.keys()]) this.stopOne(id);
  }
  close() { this.stopAll(); setTimeout(() => { void this.ctx?.close().catch(() => undefined); this.ctx = null; }, 1500); }
}
