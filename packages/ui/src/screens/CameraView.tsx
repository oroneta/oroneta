import type { LatLon } from "@oroneta/contract";
import { useCallback, useEffect, useRef, useState } from "react";
import { t } from "../i18n";
import { compass, degrees, duration, metres, speed } from "../lib/format";
import { isOpen } from "../lib/state";
import { nodeName, openCamera, useStore } from "../store";
import { Charge, ModePill, Row } from "../ui/bits";
import { Icon } from "../ui/Icon";
import type { Seen } from "../view/eye";
import { Picture, pictureFrom } from "../view/Picture";

const w = t.camera;
/** Full view from a drone or a tower. A 360 camera can be turned; the small ones look forward. */
export function CameraView({ kind, id, look }: { kind: "drone" | "sentinel"; id: string; look?: LatLon }) {
  const snap = useStore((s) => s.snap!), stale = useStore((s) => s.conn === "lost");
  const d = snap.drones.find((x) => x.id === id), s = snap.site.sentinels.find((x) => x.id === id);
  const all = !!s || !!snap.models.find((m) => m.code === d?.model)?.camera360;
  const pic = pictureFrom(kind, id), close = useRef<HTMLButtonElement>(null);
  const [seen, setSeen] = useState<Pick<Seen, "heading" | "fov"> | null>(null);
  const [incident] = useState(() => look && snap.incidents.find((i) => isOpen(i) && i.pos[0] === look[0] && i.pos[1] === look[1])?.id);
  const onView = useCallback((v: Seen) => setSeen(v), []);
  useEffect(() => { const back = document.activeElement as HTMLElement | null; close.current?.focus(); return () => back?.focus?.(); }, []);
  const name = d?.name ?? s?.name ?? id;
  return (
    <div className="camera" role="dialog" aria-modal="true" aria-label={w.label(name)}>
      {pic.ok ? <Picture kind={kind} id={id} incident={incident} drag={all} onView={onView}>{seen && <Strip heading={seen.heading} fov={seen.fov} />}</Picture>
        : <div className="no-video"><Icon name="camera" size={40} /><p>{pic.why}</p></div>}
      <div className="camera-top"><button ref={close} type="button" onClick={() => openCamera(null)}><Icon name="close" size={16} />{t.common.close}</button><div><h2>{name}</h2><small>{!pic.ok ? w.dataOnly : all ? w.all : w.front}</small></div></div>
      <section className={`card camera-data ${stale ? "stale" : ""}`} aria-label={w.data}>
        {stale && <p className="notice">{w.stopped}</p>}
        {d && <><p className="status"><ModePill d={d} /><Charge d={d} /></p><dl><Row label={w.altitude}>{metres(d.alt)}</Row><Row label={t.ops.speed}>{speed(d.speed)}</Row><Row label={t.ops.heading}>{degrees(d.heading)} {compass(d.heading)}</Row><Row label={t.ops.spare}>{duration(Math.floor(Math.max(0, d.spareMin)) * 60)}</Row><Row label={t.ops.heardBy}>{d.link.via ? nodeName(snap, d.link.via) : t.common.nobody}</Row></dl></>}
        {s && <dl><Row label={w.altitude}>{metres(s.heightM)}</Row><Row label={w.network}>{s.internet ? w.yes : w.no}</Row></dl>}
      </section>
    </div>
  );
}
function Strip({ heading, fov }: { heading: number; fov: number }) {
  const span = Math.max(60, fov * 1.6), marks: { d: number; x: number }[] = [];
  for (let d = 0; d < 360; d += 15) { const x = ((((d - heading) % 360) + 540) % 360) - 180; if (Math.abs(x) < span / 2) marks.push({ d, x: 50 + (x / span) * 100 }); }
  return <div className="strip" aria-hidden="true">{marks.map((m) => <span key={m.d} style={{ left: `${m.x}%` }} className={m.d % 45 ? "minor" : ""}>{m.d % 45 ? "" : compass(m.d)}</span>)}<b>{degrees(heading)}</b></div>;
}
