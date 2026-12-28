import { local } from "./storage";
/** Two rising notes, like a swallow calling. Made in the browser; nothing to download. */
let ctx: AudioContext | null = null;
const KEY = "mirador.sound";
/** Nobody has said yes or no on this computer. */
export const soundAsked = () => local().getItem(KEY) !== null;
export const soundOn = () => local().getItem(KEY) === "1";
export function setSound(on: boolean) {
  local().setItem(KEY, on ? "1" : "0");
  if (on) chirp();
}
export function chirp() {
  if (!soundOn()) return;
  ctx ??= new AudioContext();
  void ctx.resume();
  for (const [delay, f0, f1] of [[0, 1180, 1560], [0.16, 1480, 2100]] as const) {
    const t = ctx.currentTime + delay, osc = ctx.createOscillator(), gain = ctx.createGain();
    osc.type = "sine";
    osc.frequency.setValueAtTime(f0, t);
    osc.frequency.exponentialRampToValueAtTime(f1, t + 0.11);
    gain.gain.setValueAtTime(0, t);
    gain.gain.linearRampToValueAtTime(0.16, t + 0.015);
    gain.gain.exponentialRampToValueAtTime(0.001, t + 0.14);
    osc.connect(gain).connect(ctx.destination);
    osc.start(t);
    osc.stop(t + 0.16);
  }
}
