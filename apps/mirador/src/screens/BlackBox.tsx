import type { LogEntry } from "@oroneta/contract";
import { useEffect, useMemo, useState } from "react";
import { actionText, api, brokenLink, dateTime, detailText, Empty, Icon, insideText, nodeName, t, useStore, whole } from "@oroneta/ui";

/** A search goes back this far by itself, and further when it is asked. */
const PAGE = 200, CHUNK = 1000, FAR = 10_000, ROWS = 600, w = t.log, ABOUT = /^(incident|alert|second look)/i;
export function BlackBox() {
  const live = useStore((s) => s.log), snap = useStore((s) => s.snap!), conn = useStore((s) => s.conn);
  const [past, setPast] = useState<LogEntry[]>([]), [error, setError] = useState<string | null>(null), [loading, setLoading] = useState(true), [first, setFirst] = useState(0), [text, setText] = useState(""), [only, setOnly] = useState(false), [total, setTotal] = useState(0), [reach, setReach] = useState(FAR), [failed, setFailed] = useState(false);
  const [check, setCheck] = useState<{ busy?: boolean; ok?: boolean; text?: string }>({});
  // Entries are asked for after a number, so the newest page is found from the total.
  const load = async () => {
    setLoading(true); setError(null);
    try {
      const { entries } = await api.verifyLog(), after = Math.max(0, entries - PAGE);
      setPast(await api.log(after, PAGE + 50)); setFirst(after); setTotal(entries);
    } catch (e) { setError((e as Error).message); }
    setLoading(false);
  };
  useEffect(() => { void load(); }, []);
  const older = async (many = PAGE) => {
    const after = Math.max(0, first - many);
    try { const more = await api.log(after, first - after); setPast((p) => [...more, ...p]); setFirst(after); } catch (e) { setFailed(true); setCheck({ ok: false, text: (e as Error).message }); }
  };
  const all = useMemo(() => [...new Map([...past, ...live].map((e) => [e.seq, e])).values()].sort((a, b) => b.seq - a.seq), [past, live]);
  const name = (id: string) => nodeName(snap, id), q = text.trim().toLowerCase();
  const kept = only ? all.filter((e) => ABOUT.test(e.action)) : all, looking = !!(q || only) && !failed && first > Math.max(0, total - reach);
  const shown = q ? kept.filter((e) => `${dateTime(e.at)} ${name(e.actor)} ${actionText(e.action)} ${detailText(e.detail, name)} ${insideText(e.detail)}`.toLowerCase().includes(q)) : kept;
  // A search that only looks at the entries on screen says "nothing" of what did happen.
  useEffect(() => { if ((q || only) && !loading && first > Math.max(0, total - reach) && !failed) void older(CHUNK); }, [q, only, loading, first, reach, total, failed]);
  const verify = async () => {
    setCheck({ busy: true });
    try {
      const r = await api.verifyLog(), gap = brokenLink([...all].reverse());
      setCheck(!r.ok ? { ok: false, text: w.broken(r.brokenAt) } : gap ? { ok: false, text: w.gap(gap) } : { ok: true, text: w.fine(r.entries) });
    } catch (e) { setCheck({ ok: false, text: (e as Error).message }); }
  };
  return (
    <div className="page">
      <section className="card">
        <header className="wrap"><div className="grow"><h2>{w.title}</h2><p className="quiet">{w.text}</p></div>
          <input type="search" placeholder={w.search} aria-label={w.searchLabel} value={text} onChange={(e) => setText(e.target.value)} />
          <label className="switch"><input type="checkbox" checked={only} onChange={(e) => setOnly(e.target.checked)} /><i aria-hidden="true" />{w.incidents}</label>
          <button type="button" className="primary" disabled={check.busy || conn !== "live"} onClick={verify}>{check.busy ? w.verifying : w.verify}</button></header>
        <p className={`verdict ${check.text ? (check.ok ? "ok" : "bad") : ""}`} role="status">{check.text && <><Icon name={check.ok ? "check" : "alert"} size={16} />{check.text}</>}</p>
        {(q || only) && (looking || first > 0 || shown.length > ROWS) && <p className="quiet looked" role="status">{looking ? w.looking(whole(total - first), whole(total)) : `${shown.length > ROWS ? w.shown(whole(ROWS), whole(shown.length)) : ""} ${first > 0 && all.length ? w.looked(whole(total - first), dateTime(all.at(-1)!.at)) : ""}`}</p>}
        {loading && !all.length ? <p className="quiet">{w.loading}</p> : error && !all.length ? <Empty title={w.failed}><p>{error}</p><button type="button" onClick={load}>{t.common.retry}</button></Empty>
          : shown.length ? (
            <table className="table log"><thead><tr><th>{w.cols.seq}</th><th>{w.cols.time}</th><th>{w.cols.who}</th><th>{w.cols.what}</th><th>{w.cols.hash}</th></tr></thead>
              <tbody>{shown.slice(0, ROWS).map((e) => <tr key={e.seq}><td>{e.seq}</td><td data-l={w.cols.time}><time>{dateTime(e.at)}</time></td><td data-l={w.cols.who}>{name(e.actor)}</td><td data-l={w.cols.what}><span title={insideText(e.detail) || undefined}>{actionText(e.action)}<small>{detailText(e.detail, name)}</small></span></td><td data-l={w.cols.hash}><code title={e.hash}>{e.hash.slice(0, 10)}</code></td></tr>)}</tbody></table>
          ) : !looking && <Empty title={q || only ? w.none : w.empty} />}
        {first > 0 && !loading && !looking && <footer className="actions"><button type="button" onClick={() => { setFailed(false); if (q || only) setReach(total - first + FAR); else void older(); }}>{q || only ? w.further : w.older}</button></footer>}
      </section>
    </div>
  );
}
