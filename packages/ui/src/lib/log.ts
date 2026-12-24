import type { LogEntry } from "@oroneta/contract";
import { t } from "../i18n";

export const actionText = (a: string) => a.replace(/[._-]/g, " ").replace(/^./, (c) => c.toUpperCase());
const words: Record<string, string> = { ...t.op, ...t.alert, ...t.incidentState };
/** Details in one readable line. Positions stay out; the entry itself keeps them. */
export function detailText(d: Record<string, unknown>, name: (id: string) => string): string {
  const show = (v: unknown): string =>
    typeof v === "string" ? words[v] ?? name(v)
      : typeof v === "number" ? v.toLocaleString(t.locale, { maximumFractionDigits: 2 })
      : typeof v === "boolean" ? (v ? t.log.yes : t.log.no)
      : Array.isArray(v) ? (v.every((x) => typeof x === "number") ? "" : v.map(show).filter(Boolean).join(", "))
      : v && typeof v === "object" ? pairs(v as Record<string, unknown>, " ") : "";
  const pairs = (o: Record<string, unknown>, sep: string) => Object.entries(o).map(([k, v]) => {
    const text = show(v);
    return !text ? "" : typeof v === "number" || typeof v === "boolean" ? `${k} ${text}` : text;
  }).filter(Boolean).join(sep);
  return pairs(d, " · ");
}
/** First entry whose "prev" is not the hash of the one before it, among consecutive entries in ascending order. */
export function brokenLink(asc: Pick<LogEntry, "seq" | "prev" | "hash">[]): number | null {
  for (let i = 1; i < asc.length; i++) if (asc[i]!.seq === asc[i - 1]!.seq + 1 && asc[i]!.prev !== asc[i - 1]!.hash) return asc[i]!.seq;
  return null;
}
