/** A decision waits a few seconds before it goes, so that a wrong click can be undone. Until the server has it, nothing on screen says that it was sent. */
import type { Incident } from "@oroneta/contract";
import { t } from "./i18n";
import { api, ApiError } from "./lib/api";
import { applyLive, undecided } from "./lib/state";
import { local, tabOnly } from "./lib/storage";
import { nodeName, placeOf, toast, useStore } from "./store";

export const UNDO_MS = 5000;
/** A timer that fires much later than this was asleep with the computer. The place may be very different by then: the person decides again. */
const LATE_MS = 10_000;
export type Verdict = "confirmed" | "dismissed";
export interface Pending { incident: string; state: Verdict; note: string; until: number; sending?: true }
interface Kept { email: string; tab: string; at: number; list: Pending[] }

const PREFIX = "mirador.pending.", { getState: get, setState: set } = useStore;
const tab = (() => { try { const old = tabOnly().getItem("mirador.tab"), id = old ?? Math.random().toString(36).slice(2); tabOnly().setItem("mirador.tab", id); return id; } catch { return "0"; } })();
const incidentOf = (id: string) => get().snap?.incidents.find((i) => i.id === id);
const nameOf = (i: Incident) => [t.alert[i.class], placeOf(i)].filter(Boolean).join(", ");

/** What has not gone yet is also written down, for when the page closes in those seconds. */
function keep() {
  const list = Object.values(get().pending), email = get().user?.email;
  if (list.length && email) local().setItem(PREFIX + tab, JSON.stringify({ email, tab, at: Date.now(), list } satisfies Kept));
  else local().removeItem(PREFIX + tab);
}
const drop = (id: string) => { set((s) => ({ pending: Object.fromEntries(Object.entries(s.pending).filter(([k]) => k !== id)) })); keep(); };
/** It did not go: said on the incident until somebody decides, and in a notice wherever the person is. */
function unsent(p: Pending, why: string) {
  const i = incidentOf(p.incident);
  if (i && !undecided(i)) return;
  set((s) => ({ unsent: { ...s.unsent, [p.incident]: why } }));
  toast(`${t.decide.notSent(i ? nameOf(i) : p.incident)} ${why}`, "bad");
}

/** Somebody else was first. The same decision needs no more than a word. A different one stays until it is read: this person believed the contrary. */
function other(p: Pending, i: Incident) {
  const s = get().snap, by = i.decidedBy ? (s ? nodeName(s, i.decidedBy) : i.decidedBy) : t.incident.person, theirs = i.state === "dismissed" ? "dismissed" : "confirmed";
  if (theirs === p.state) return toast(t.decide.same[theirs](by, nameOf(i)), "info");
  set((x) => ({ overruled: { ...x.overruled, [i.id]: { mine: p.state, theirs, by } } }));
  toast(`${nameOf(i)}. ${t.decide.differ(by, theirs, p.state)}`, "bad", i.id, `other:${i.id}`);
}

export function decideSoon(incident: string, state: Verdict, note = "") {
  if (get().pending[incident] || get().conn !== "live") return;
  const until = Date.now() + UNDO_MS;
  set((s) => ({ pending: { ...s.pending, [incident]: { incident, state, note, until } }, unsent: Object.fromEntries(Object.entries(s.unsent).filter(([k]) => k !== incident)) }));
  keep();
  setTimeout(() => void send(incident, until), UNDO_MS);
}
export function undoDecision(incident: string) { if (!get().pending[incident]?.sending) drop(incident); }

async function send(id: string, until: number) {
  const p = get().pending[id];
  if (!p || p.until !== until || p.sending) return;
  if (Date.now() - until > LATE_MS) { drop(id); return unsent(p, t.decide.late); }
  set((s) => ({ pending: { ...s.pending, [id]: { ...p, sending: true } } }));
  try {
    const i = await api.decide(id, p.state, p.note);
    if (!get().pending[id]) return;
    set((s) => ({ snap: applyLive(s.snap, { t: "incident", data: i }) }));
    drop(id);
    toast(p.state === "confirmed" ? t.incident.confirmed : t.incident.dismissed, "ok");
  } catch (e) {
    if (!get().pending[id]) return;
    drop(id);
    const status = e instanceof ApiError ? e.status : -1;
    // Somebody else was first: it is decided, and the server says by whom.
    if (status === 409) { const i = incidentOf(id); if (i && !undecided(i)) other(p, i); else toast((e as Error).message, "info"); } else unsent(p, status === 0 ? t.decide.noAnswer : (e as Error).message);
  }
}

/** What was waiting in a page that has closed. */
function recover() {
  const email = get().user?.email;
  for (const key of Object.keys(local()).filter((k) => k.startsWith(PREFIX))) {
    let k: Kept | null = null;
    try { k = JSON.parse(local().getItem(key)!) as Kept; } catch { /* Not ours. */ }
    if (!k?.list || Date.now() - k.at > 24 * 3_600_000) { local().removeItem(key); continue; }
    if (k.email !== email) continue;
    // Another tab may still be open, and about to send it.
    const alive = k.tab !== tab ? k.at + UNDO_MS + LATE_MS - Date.now() : 0;
    if (alive > 0) { setTimeout(() => { if (get().snap) recover(); }, alive + 200); continue; }
    local().removeItem(key);
    for (const p of k.list) if (incidentOf(p.incident)) unsent(p, t.decide.left);
  }
}

useStore.subscribe((s, o) => {
  if (s.snap && !o.snap && s.user) recover();
  const waiting = Object.values(o.pending).filter((p) => !p.sending);
  if (!waiting.length) return;
  if (!s.user && o.user) { for (const p of waiting) if (!s.pending[p.incident]) { const i = o.snap?.incidents.find((x) => x.id === p.incident); toast(`${t.decide.notSent(i ? nameOf(i) : p.incident)} ${t.decide.left}`, "bad"); } return; }
  if (s.conn === "lost" && o.conn !== "lost") { for (const p of waiting) { drop(p.incident); unsent(p, t.decide.lost); } return; }
  // Another person decided in those seconds.
  if (s.snap && s.snap !== o.snap) for (const p of waiting) { const i = s.snap.incidents.find((x) => x.id === p.incident); if (i && !undecided(i) && s.pending[p.incident]) { drop(p.incident); other(p, i); } }
});
if (typeof addEventListener === "function") addEventListener("beforeunload", (e) => { if (Object.keys(get().pending).length) e.preventDefault(); });
