import type { Mode, ModelCode, OrderStatus } from "@oroneta/contract";
import { t } from "../i18n";

const num = (n: number, digits = 0) => n.toLocaleString(t.locale, { minimumFractionDigits: digits, maximumFractionDigits: digits });
/** SI symbols are the same in every language; only the number is formatted. */
const unit = (n: number, symbol: string, digits = 0) => `${num(n, digits)} ${symbol}`;
export const whole = (n: number) => num(n);
export const pct = (n: number, digits = 0) => new Intl.NumberFormat(t.locale, { style: "percent", minimumFractionDigits: digits, maximumFractionDigits: digits }).format(n / 100);
export const metres = (m: number) => (m >= 1000 ? unit(m / 1000, "km", 1) : unit(Math.round(m), "m"));
export const speed = (ms: number) => unit(ms, "m/s", 1);
export const degrees = (d: number) => `${num(Math.round(((d % 360) + 360) % 360) % 360)}°`;
export const latency = (ms: number) => (ms >= 1000 ? unit(ms / 1000, "s", 1) : unit(Math.round(ms), "ms"));
export const confidence = (c: number) => pct(c <= 1 ? c * 100 : c);

export function duration(s: number): string {
  const v = Math.max(0, Math.round(s)), h = Math.floor(v / 3600), m = Math.floor((v % 3600) / 60), r = v % 60;
  if (h) return m ? `${h} h ${m} min` : `${h} h`;
  if (m) return r ? `${m} min ${r} s` : `${m} min`;
  return `${r} s`;
}
export const ago = (at: number, now: number) => (now - at < 2000 ? t.unit.now : t.unit.ago(duration((now - at) / 1000)));

/** Times are shown in the zone of the site, wherever the operator sits. */
let zone: string | undefined;
let clockFmt = new Intl.DateTimeFormat(t.locale, { timeStyle: "medium" }), dateFmt = clockFmt, shortFmt = clockFmt, dayFmt = clockFmt;
const dayOf = (at: number) => dayFmt.format(at);
export function setZone(z: string | undefined) {
  if (z === zone && dateFmt !== clockFmt) return;
  zone = z;
  clockFmt = new Intl.DateTimeFormat(t.locale, { timeStyle: "medium", timeZone: z });
  shortFmt = new Intl.DateTimeFormat(t.locale, { timeStyle: "short", timeZone: z });
  dayFmt = new Intl.DateTimeFormat(t.locale, { dateStyle: "short", timeZone: z });
  dateFmt = new Intl.DateTimeFormat(t.locale, { day: "numeric", month: "short", hour: "2-digit", minute: "2-digit", second: "2-digit", timeZone: z });
}
setZone(undefined);
export const clock = (at: number) => clockFmt.format(at);
export const hourMinute = (at: number) => shortFmt.format(at);
export const dateTime = (at: number) => dateFmt.format(at);
/** A time alone when it is today at the site, and with its date when it is not. */
export const when = (at: number, now: number) => (dayOf(at) === dayOf(now) ? clock(at) : dateTime(at));
export const compass = (d: number) => t.compass[Math.round((((d % 360) + 360) % 360) / 45) % 8]!;

export type Tone = "ok" | "warn" | "bad" | "idle" | "info";
export const MODE_TONE: Record<Mode, Tone> = { nest: "idle", takeoff: "ok", route: "ok", hold: "info", observe: "info", return: "warn", landing: "warn", lost: "bad", fault: "bad" };
export const ORDER_TONE: Record<OrderStatus, Tone> = { queued: "idle", sent: "info", partial: "warn", accepted: "ok", done: "ok", rejected: "bad", expired: "bad" };
export const MODEL_NAME: Record<ModelCode, string> = { QN020: "Nano", QN035: "Micro", QN060: "Mini", QN100: "Plus", QN210: "Pro" };
/** Share of time a node may transmit, by ARIS region. Only regions whose limit we know. */
export const DUTY_LIMIT: Record<string, { limit: number; radio: string }> = { EU868: { limit: 1, radio: "FSK50 · 868.3 MHz" }, EU869: { limit: 10, radio: "LoRa · 869.525 MHz" } };
