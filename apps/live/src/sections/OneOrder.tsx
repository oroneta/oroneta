import { go, latency, nodeName, useStore } from "@oroneta/ui";
import { useMemo, useState, useSyncExternalStore } from "react";
import { useLive } from "../client";
import { dissect, orderFields, type Field } from "../radio/dissect";

const h2 = (v: number) => v.toString(16).padStart(2, "0");
/** The bytes, each in the colour of its field. Pointing at one points at its row, and the other way round. */
function Bytes({ bytes, fields, on, pick, label }: { bytes: Uint8Array; fields: Field[]; on: number | null; pick(i: number | null): void; label: string }) {
  return (
    <div className="bytes" role="img" aria-label={label} onPointerLeave={() => pick(null)}>
      {fields.map((f, i) => <span key={i} className={`${f.kind} ${on === i ? "on" : ""}`} onPointerEnter={() => pick(i)}>{Array.from(bytes.subarray(f.start, f.end), h2).map((b, n) => <b key={n}>{b}</b>)}</span>)}
    </div>
  );
}
function Fields({ fields, on, pick, caption }: { fields: Field[]; on: number | null; pick(i: number | null): void; caption: string }) {
  return (
    <table className="table fields"><caption className="sr">{caption}</caption><thead><tr><th>Field</th><th>Bytes</th><th>Says</th><th>What it is for</th></tr></thead>
      <tbody>{fields.map((f, i) => <tr key={i} className={on === i ? "on" : ""} onPointerEnter={() => pick(i)} onPointerLeave={() => pick(null)}><td><i className={`swatch ${f.kind}`} />{f.name}</td><td data-l="Bytes">{f.end - f.start}</td><td data-l="Says">{f.value}</td><td>{f.what}</td></tr>)}</tbody></table>
  );
}

const WIDE = "(min-width:760px)";
const useWide = () => useSyncExternalStore((f) => { const m = matchMedia(WIDE); m.addEventListener("change", f); return () => m.removeEventListener("change", f); }, () => matchMedia(WIDE).matches);
export function OneOrder() {
  const wide = useWide();
  const { letters, replies, kept } = useLive(), snap = useStore((s) => s.snap);
  const l = letters.find((x) => x.orderId === kept) ?? letters.find((x) => x.mine) ?? letters[0];
  const [a, setA] = useState<number | null>(null), [b, setB] = useState<number | null>(null);
  const chunk = useMemo(() => (l ? dissect(l.raw) : null), [l]), inside = useMemo(() => (l?.plain ? orderFields(l.plain) : null), [l]);
  const reply = l && replies[l.orderId];
  // In the radio a drone is called D and its short number.
  const name = (id: string | null) => (id === null ? "everyone" : !snap ? id : id.startsWith("D") ? (snap.drones.find((d) => `D${d.shortId}` === id)?.name ?? id) : nodeName(snap, id));
  return (
    <section id="order" className="chapter" aria-label="One order">
      <h2>One order, byte by byte</h2>
      <p className="lead">This went through the simulated air a moment ago. The C code of ARIS made it, locked it and opened it: the same code that runs in the radio module. Only the waves are a model.</p>
      {!l || !chunk || !inside ? <div className="card empty"><strong>No order has gone out yet.</strong><div>The first one appears here by itself in a moment.</div></div> : (
        <>
          <div className="card letter">
            <header className="wrap"><div><h2>{inside[2]!.value.split(", ")[1]} for {name(l.to)}</h2><small>From {name(l.from)} · {l.raw.length} bytes · {l.end - l.start} ms on the air, on the {l.layer === "bandada" ? "868.3 MHz" : "869.5 MHz"} radio{l.mine ? " · yours" : " · given by Oroneta itself"}</small></div>
              <label className="which">Order<select value={l.orderId} onChange={(e) => useLive.setState({ kept: Number(e.target.value) })}>{letters.map((x) => <option key={x.orderId} value={x.orderId}>{x.mine ? "Yours" : "Oroneta’s"} · {orderFields(x.plain!)?.[2]?.value.split(", ")[1]} · {name(x.to)}</option>)}</select></label></header>
            <details open={wide}><summary>See the bytes</summary>
            <h3>What flies: an ARIS chunk</h3>
            <Bytes bytes={l.raw} fields={chunk.fields} on={a} pick={setA} label={`The ${l.raw.length} bytes of the chunk. The table below explains each field.`} />
            <Fields fields={chunk.fields} on={a} pick={setA} caption="Fields of the ARIS chunk" />
            </details>
          </div>
          <div className="card letter">
            <details open={wide}><summary>See what is inside, once opened</summary>
            <h3>What is inside, once opened with the key of the network: a Trino order</h3>
            <Bytes bytes={l.plain!} fields={inside} on={b} pick={setB} label={`The ${l.plain!.length} bytes of the message, opened. The table below explains each field.`} />
            <Fields fields={inside} on={b} pick={setB} caption="Fields of the Trino order" />
            </details>
            <p className="quiet">{reply ? `The answer came back ${latency(Math.max(0, reply.end - l.start))} after the order went out: ${["accepted", "finished", "expired", "repeated", "outside limits", "not enough battery", "not supported", "no clock", "malformed", "route missing"][reply.plain![9]!] ?? "?"}.` : "The answer has not come back yet."} The type is in the range that ARIS keeps for experiments. A product on sale needs its own.</p>
          </div>
          <p className="actions left"><button type="button" className="primary" onClick={() => go("operations")}>Give an order of your own</button></p>
        </>
      )}
    </section>
  );
}
