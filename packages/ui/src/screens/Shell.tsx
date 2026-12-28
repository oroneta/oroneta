import { useEffect, useState, type FormEvent } from "react";
import { t } from "../i18n";
import { api } from "../lib/api";
import { duration, hourMinute } from "../lib/format";
import { queue } from "../lib/state";
import { cameraTarget, showSelected } from "../map/actions";
import { theMap } from "../map/MapView";
import { go, useScreen } from "../router";
import { askEnd, canOperate, clearSelection, staySignedIn, serverNow, compose, dismissToast, canStep, flying, focusOn, hold, stepBy, obeys, takeOver, openCamera, toast, useCanAct, useStore, type Screen } from "../store";
import { Dialog, Password } from "../ui/bits";
import { Icon } from "../ui/Icon";

/** Who works with the keyboard goes on at the title of the incident that has just opened, and not at the start of the page. */
const readCard = () => setTimeout(() => document.querySelector<HTMLElement>(".incident.selected h2")?.focus({ preventScroll: true }), 60);

/** The end of a session is never a surprise: said 15 minutes before, and louder at 5. It stays until the person has proved who they are, or it ends. */
const WARN_MS = 15 * 60_000, SOON_MS = 5 * 60_000;
export function SessionEnd({ over }: { /** A camera covers the panel. */ over?: boolean }) {
  const endsAt = useStore((s) => s.endsAt), needsCode = useStore((s) => s.needsCode), [now, setNow] = useState(Date.now), [ask, setAsk] = useState(false);
  const [password, setPassword] = useState(""), [code, setCode] = useState(""), [error, setError] = useState(""), [busy, setBusy] = useState(false);
  const left = endsAt === null ? Infinity : endsAt - now, near = left < WARN_MS, soon = left < SOON_MS;
  useEffect(() => { const id = setInterval(() => setNow(Date.now()), near ? 1000 : 5000); return () => clearInterval(id); }, [near]);
  // Another window may already have made it longer.
  useEffect(() => { if (near) void askEnd(); }, [near, soon]);
  if (!near) return null;
  const close = () => { setAsk(false); setPassword(""); setCode(""); setError(""); };
  const send = async (e: FormEvent) => {
    e.preventDefault(); setBusy(true); setError("");
    try { await staySignedIn(password, needsCode ? code.trim() : undefined); close(); toast(t.session.done(hourMinute(useStore.getState().endsAt! - Date.now() + serverNow())), "ok"); }
    catch (x) { setError((x as Error).message); }
    setBusy(false);
  };
  const w = t.session, time = duration(left > 60_000 ? Math.ceil(left / 60_000) * 60 : Math.max(0, left / 1000));
  return (
    <>
      <div className={`session-end ${soon ? "soon" : ""} ${over ? "over" : ""}`} role="region" aria-label={w.title}>
        <Icon name="key" size={18} /><p><span className="sr" role="alert">{w.left(duration(soon ? SOON_MS / 1000 : WARN_MS / 1000))} {w.soon}</span><span aria-hidden="true"><strong>{w.left(time)}</strong> <span className="more">{w.soon}</span></span></p>
        <button type="button" className="primary" onClick={() => setAsk(true)}>{w.stay}</button>
      </div>
      {ask && <Dialog title={w.title} onClose={close}><form className="ask" onSubmit={send}>
        <p>{w.text}</p>
        <label>{w.password}<Password autoComplete="current-password" required value={password} onChange={setPassword} /></label>
        {needsCode && <label>{w.code}<input inputMode="text" autoComplete="one-time-code" maxLength={40} required value={code} onChange={(e) => setCode(e.target.value)} /></label>}
        <p className="form-error" role="alert">{error}</p>
        <footer className="actions"><button type="button" onClick={close}>{t.common.cancel}</button><button type="submit" className="primary" disabled={busy || !password}>{busy ? w.going : w.stay}</button></footer>
      </form></Dialog>}
    </>
  );
}

/** alarm: the screen already has the alarm bar, so an incident needs no notice of its own, except over a camera. */
export function Toasts({ alarm }: { alarm?: boolean } = {}) {
  const all = useStore((s) => s.toasts), camera = useStore((s) => s.camera), screen = useScreen();
  // In Operations the queue and the map already show a new incident, and a notice would cover them.
  const toasts = (alarm || screen === "operations") && !camera ? all.filter((x) => !x.incident || x.key) : all;
  const see = (id: number, incident: string) => { dismissToast(id); openCamera(null); focusOn({ kind: "incident", id: incident }); if (screen !== "incidents") { go("operations"); requestAnimationFrame(showSelected); } readCard(); };
  return (
    <div className={`toasts ${!camera && (screen === "operations" || screen === "routes") ? "low" : ""}`} role="status" aria-live="polite">
      {toasts.map((x) => (
        <div key={x.id} className={`toast ${x.incident ? "alarm" : x.tone}`}>
          {x.incident && <Icon name="alert" size={20} />}
          <div>{x.incident && <strong>{x.key ? t.toast.decided : t.toast.newIncident}</strong>}<p>{x.text}</p></div>
          {x.incident ? <footer><button type="button" onClick={() => dismissToast(x.id)}>{t.common.close}</button><button type="button" className="see" onClick={() => see(x.id, x.incident!)}>{t.common.view}</button></footer>
            : <button type="button" className="icon-btn" aria-label={t.common.close} onClick={() => dismissToast(x.id)}><Icon name="close" size={16} /></button>}
        </div>
      ))}
    </div>
  );
}

export function Recall() {
  const drones = useStore((s) => s.snap?.drones), canAct = useCanAct(), [busy, setBusy] = useState(false);
  const up = (drones ?? []).filter((d) => flying(d) && !d.pilot && d.mode !== "return" && d.mode !== "landing").length;
  const close = () => useStore.setState({ recall: false });
  const send = async () => {
    setBusy(true);
    try {
      const o = await api.order({ op: "RETURN", to: { all: true } });
      clearSelection();
      openCamera(null);
      useStore.setState({ recall: false, sentOrder: o.id });
      go("operations");
    } catch (e) { toast((e as Error).message, "bad"); setBusy(false); }
  };
  return (
    <Dialog title={t.recall.title} onClose={close}>
      <p>{t.recall.text(up)}</p>
      <footer className="actions">{/* On Cancel: Enter by habit must not empty the sky. */}<button type="button" data-first onClick={close}>{t.common.cancel}</button><button type="button" className="danger" disabled={busy || !canAct} onClick={send}>{busy ? t.recall.sending : t.recall.yes}</button></footer>
    </Dialog>
  );
}
/** screens: how many the numbers open. */
export const Help = ({ screens = 0 }: { screens?: number }) => (
  <Dialog title={t.keys.title} onClose={() => useStore.setState({ help: false })}>
    <dl className="keys-list">{t.keys.list(screens).map(([k, w]) => <div key={w}><dt>{k.map((x) => <kbd key={x}>{x}</kbd>)}</dt><dd>{w}</dd></div>)}</dl>
    <p className="quiet">{t.keys.mapHelp}</p>
  </Dialog>
);

const ORDER_KEY = { g: "GO", l: "LOOK", o: "ORBIT", r: "RETURN" } as const;
export function useShortcuts(nav: { id: Screen }[]) {
  useEffect(() => {
    const on = (e: KeyboardEvent) => {
      if (e.metaKey || e.ctrlKey || e.altKey || (e.target as HTMLElement).closest("input:not([type=checkbox]),textarea,select") || document.querySelector("dialog[open]")) return;
      const st = useStore.getState(), k = e.key.toLowerCase(), canAct = st.conn === "live" && canOperate(st.user);
      if (e.key === "Escape") { if (st.camera) openCamera(null); else if (st.compose) compose(null); else clearSelection(); return; }
      if (e.shiftKey && k === "r") { if (canAct) useStore.setState({ recall: true }); return; }
      if (e.key === "?") return useStore.setState({ help: true });
      // W was its key before, and hands remember.
      if ((k === "h" || k === "w") && !e.shiftKey && !e.repeat && canAct) { const ids = st.camera ? (st.camera.kind === "drone" ? [st.camera.id] : []) : st.drones; if (ids.length) { e.preventDefault(); if (!st.camera) go("operations"); void hold(ids); } return; }
      if (st.camera || e.shiftKey || !st.snap) return;
      const target = nav[Number(e.key) - 1];
      if (target) return go(target.id);
      if (k === "n") {
        const q = queue(st.snap.incidents);
        if (!q.length) return toast(t.toast.noOpen);
        focusOn({ kind: "incident", id: q[(q.findIndex((i) => i.id === st.focus?.id) + 1) % q.length]!.id });
        go("operations");
        requestAnimationFrame(showSelected);
        readCard();
      } else if (k === "c") { const c = cameraTarget(); if (c) openCamera(c); else toast(t.toast.pickFirst); }
      else if (k === "f") showSelected();
      else if (k === "m" && canAct && st.drones.length === 1) { const d = st.snap.drones.find((x) => x.id === st.drones[0]); if (d && canStep(d)) { go("operations"); stepBy(d.id); } }
      else if (k === "t" && canAct && !e.repeat && st.drones.length === 1) { const d = st.snap.drones.find((x) => x.id === st.drones[0]); if (d && canStep(d) && !d.manual) { go("operations"); void takeOver(d.id); } }
      else if (k === "0") theMap.current?.goHome();
      else if (k === "a") { const up = st.snap.drones.filter((d) => flying(d) && !d.pilot).map((d) => d.id); if (up.length) { go("operations"); useStore.setState({ drones: up, focus: null, sentOrder: null }); } }
      else if (k in ORDER_KEY && canAct && st.snap.drones.some((d) => st.drones.includes(d.id) && obeys(d))) { e.preventDefault(); go("operations"); compose({ op: ORDER_KEY[k as "g"] }); }
    };
    addEventListener("keydown", on);
    return () => removeEventListener("keydown", on);
  }, [nav]);
}
