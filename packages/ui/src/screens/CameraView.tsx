import { useCallback, useEffect, useRef, useState } from "react";
import { t } from "../i18n";
import { compass, degrees, duration, hourMinute, metres, speed } from "../lib/format";
import { hold, nodeName, obeys, openCamera, flying, placeOf, useCanAct, useIsOperator, useStore } from "../store";
import { Charge, ModePill, Row } from "../ui/bits";
import { Icon } from "../ui/Icon";
import type { Seen } from "../view/eye";
import { Hud } from "../view/Hud";
import { Picture, pictureFrom } from "../view/Picture";
import { Decision } from "./Decide";

const w = t.camera;
/** Full view from a drone or a tower. A 360 camera can be turned; the small ones look forward. */
export function CameraView({ kind, id, incident }: { kind: "drone" | "sentinel"; id: string; incident?: string }) {
  const snap = useStore((s) => s.snap!), stale = useStore((s) => s.conn === "lost");
  const d = snap.drones.find((x) => x.id === id), s = snap.site.sentinels.find((x) => x.id === id);
  const all = !!s || !!snap.models.find((m) => m.code === d?.model)?.camera360;
  const operator = useIsOperator(), canAct = useCanAct();
  const pic = pictureFrom(kind, id), close = useRef<HTMLButtonElement>(null);
  const [seen, setSeen] = useState<Seen | null>(null);
  const i = snap.incidents.find((x) => x.id === incident);
  const onView = useCallback((v: Seen) => setSeen(v), []);
  // Nothing behind it can be reached while it covers the panel, also with Tab.
  useEffect(() => {
    const back = document.activeElement as HTMLElement | null, me = close.current!.closest(".camera")!, rest = [...me.parentElement!.children].filter((x) => x !== me && !(x as HTMLElement).inert && !x.matches("dialog,.toasts,.session-end"));
    for (const x of rest) (x as HTMLElement).inert = true;
    close.current!.focus();
    return () => { for (const x of rest) (x as HTMLElement).inert = false; if (back?.isConnected) back.focus({ preventScroll: true }); };
  }, []);
  const name = d?.name ?? s?.name ?? id;
  return (
    <div className="camera" role="dialog" aria-modal="true" aria-label={w.label(name)}>
      {pic.ok ? <Picture kind={kind} id={id} incident={incident} drag={all} onView={onView}><Hud seen={seen} speed={d?.speed} alt={d ? d.alt : s?.heightM} /></Picture>
        : <div className="no-video"><Icon name="camera" size={40} /><p>{pic.why}</p></div>}
      <div className="camera-top"><button ref={close} type="button" onClick={() => openCamera(null)}><Icon name="close" size={16} />{t.common.close}</button><div><h2 tabIndex={-1}>{name}</h2><small>{!pic.ok ? w.dataOnly : all ? w.all : w.front}</small></div></div>
      {operator && <button type="button" className="recall camera-recall" disabled={!canAct} title="Shift + R" onClick={() => useStore.setState({ recall: true })}><Icon name="back" size={16} />{t.recall.button}</button>}
      <section className={`card camera-data ${stale ? "stale" : ""}`} aria-label={w.data}>
        {stale && <p className="notice">{w.stopped}</p>}
        {d && <><p className="status"><ModePill d={d} /><Charge d={d} /></p><dl>{!pic.ok && <><Row label={w.altitude}>{metres(d.alt)}</Row><Row label={t.ops.speed}>{speed(d.speed)}</Row><Row label={t.ops.heading}>{degrees(d.heading)} {compass(d.heading)}</Row></>}<Row label={t.ops.spare}>{duration(Math.floor(Math.max(0, d.spareMin)) * 60)}</Row><Row label={t.ops.heardBy}>{d.link.via ? nodeName(snap, d.link.via) : t.common.nobody}</Row></dl></>}
        {s && <dl><Row label={w.altitude}>{metres(s.heightM)}</Row><Row label={w.network}>{s.internet ? w.yes : w.no}</Row></dl>}
        {d && operator && obeys(d) && flying(d) && <button type="button" className="stop" disabled={!canAct} title="H" onClick={() => void hold([d.id])}><Icon name="hold" size={16} />{t.op.HOLD}</button>}
        {i && <><p className="decide-what"><Icon name="alert" size={16} /><strong>{t.alert[i.class]}</strong><span>{[placeOf(i), hourMinute(i.at)].filter(Boolean).join(" · ")}</span></p><Decision i={i} /></>}
      </section>
    </div>
  );
}
