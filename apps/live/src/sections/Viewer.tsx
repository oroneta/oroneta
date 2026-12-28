import { Icon } from "@oroneta/ui";
import { useEffect, useRef, useState } from "react";
import hardware from "../generated/hardware.json";
import type { Label, Stage } from "../three/stage";

export const files = hardware.files as Record<string, number>;
export const mb = (ids: string[]) => `${(ids.reduce((s, i) => s + (files[i] ?? 0), 0) / 1e6).toFixed(1)} MB`;

/** Loads nothing until it is about to be seen: the 3D code first, then each model once. */
export function Viewer({ ids, cell, label, names = {} }: { ids: string[]; cell: number; label: string; names?: Record<string, string> }) {
  const host = useRef<HTMLDivElement>(null), stage = useRef<Stage | null>(null);
  const [near, setNear] = useState(false), [state, setState] = useState<"loading" | "ok" | "failed" | "lost">("loading"), [labels, setLabels] = useState<Label[]>([]), [again, setAgain] = useState(0);
  const key = ids.join();
  // The page scrolls inside <main>: without it as root, the margin does nothing.
  useEffect(() => { const o = new IntersectionObserver(([e]) => { if (e?.isIntersecting) { setNear(true); o.disconnect(); } }, { root: host.current!.closest("main"), rootMargin: "200px" }); o.observe(host.current!); return () => o.disconnect(); }, []);
  useEffect(() => {
    if (!near) return;
    let dead = false, later = 0;
    const lost = () => { if (dead) return; stage.current?.destroy(); stage.current = null; setState("lost"); later = window.setTimeout(() => setAgain((n) => n + 1), 3000); };
    setState("loading");
    (async () => {
      const { Stage } = await import("../three/stage");
      if (dead) return;
      stage.current ??= new Stage(host.current!);
      stage.current.onLabels = setLabels; stage.current.onLost = lost;
      await stage.current.show(key.split(",").map((id) => ({ id, url: `./models/${id}.glb` })), cell);
      if (!dead) setState("ok");
    })().catch((e) => { console.error(e); if (!dead) setState("failed"); });
    return () => { dead = true; clearTimeout(later); };
  }, [near, key, cell, again]);
  useEffect(() => () => { stage.current?.destroy(); stage.current = null; }, []);
  const s = () => stage.current;
  return (
    <div className="viewer" ref={host} tabIndex={0} role="application" aria-label={`${label}. Arrows turn it, plus and minus change the distance.`}
      onKeyDown={(e) => { const k: Record<string, () => void> = { ArrowLeft: () => s()?.rotate(-12), ArrowRight: () => s()?.rotate(12), ArrowUp: () => s()?.rotate(0, 8), ArrowDown: () => s()?.rotate(0, -8), "+": () => s()?.zoom(0.85), "-": () => s()?.zoom(1.18) }, f = k[e.key]; if (f) { e.preventDefault(); e.stopPropagation(); f(); } }}>
      {state === "loading" && <p className="picture-note" role="status">Loading {mb(ids)}…</p>}
      {state === "lost" && <p className="picture-note" role="status">The picture stopped. Opening it again…</p>}
      {state === "failed" && <div className="picture-note"><p role="alert">The 3D view could not be shown here.</p><button type="button" onClick={() => setAgain(again + 1)}>Try again</button></div>}
      {state === "ok" && labels.map((l) => <span key={l.id} className="tag3d" style={{ transform: `translate(${l.x}px,${l.y}px)` }}>{names[l.id] ?? l.id}</span>)}
      {state === "ok" && <div className="zoom viewer-zoom"><button type="button" aria-label="Closer" onClick={() => s()?.zoom(0.8)}><Icon name="plus" /></button><button type="button" aria-label="Further" onClick={() => s()?.zoom(1.25)}><Icon name="minus" /></button></div>}
      <span className="sim-label">{cell >= 1 ? `Squares of ${cell} m` : `Squares of ${Math.round(cell * 100)} cm`} · drag to turn</span>
    </div>
  );
}
