import type { OneTime, Person, Role, SessionInfo } from "@oroneta/contract";
import { useCallback, useEffect, useMemo, useState, type FormEvent, type ReactNode } from "react";
import { api, dateTime, Dialog, Empty, Fig, Icon, Password, Pill, t, toast, useStore } from "../kit";
import { useHost } from "./host";
import { qr } from "./qr";

const w = t.people, ROLES: Role[] = ["viewer", "operator", "admin"];
type Ask = { title: string; text?: string; password?: boolean; danger?: boolean; role?: Role; fresh?: boolean; run(a: { password: string; role: Role; email: string; name: string }): Promise<OneTime | void | unknown> };

/** One's own account, and for an administrator everybody who may sign in. */
export function People() {
  const user = useStore((s) => s.user)!, admin = user.role === "admin", example = useHost().example, [me, setMe] = useState<SessionInfo | null>(null), [people, setPeople] = useState<Person[] | null>(null), [error, setError] = useState("");
  const [ask, setAsk] = useState<Ask | null>(null), [given, setGiven] = useState<OneTime | null>(null), [open, setOpen] = useState<"factor" | "password" | null>(null);
  const load = useCallback(() => { setError(""); api.session().then(setMe, (e: Error) => setError(e.message)); if (admin) api.people().then(setPeople, (e: Error) => setError(e.message)); }, [admin]);
  useEffect(load, [load]);
  const away = !!me?.remote, done = (r: unknown) => { setAsk(null); if (r && typeof r === "object" && "oneTimePassword" in r) setGiven(r as OneTime); else toast(w.done, "ok"); load(); };
  return (
    <div className="page">
      {example && <p className="notice example" role="note">{example}</p>}
      {error && !me && <Empty title={t.errors.failed}><p>{error}</p><button type="button" onClick={load}>{t.common.retry}</button></Empty>}
      {me && <section className="card you" aria-label={w.you}>
        <header><div><h2>{me.user.name}</h2><small>{me.user.email}</small></div></header>
        <div className="figs"><Fig label={w.cols.role}>{w.role[me.user.role]}</Fig><Fig label={w.cols.state}>{away ? w.outside : w.site}</Fig><Fig label={w.ends}>{dateTime(me.expires).split(", ").pop()}</Fig><Fig label={w.factor} tone={me.secondFactor ? "" : "warn"}>{me.secondFactor ? w.on : w.off}</Fig></div>
        {!example && <footer className="actions left">
          {!me.secondFactor && <button type="button" className="primary" disabled={away} title={away ? w.onlySite : undefined} onClick={() => setOpen("factor")}>{w.setUp}</button>}
          <button type="button" onClick={() => setOpen("password")}><Icon name="key" size={16} />{w.password}</button>
          <p className="quiet">{me.secondFactor ? w.left(me.recoveryLeft) : w.offText}</p>
        </footer>}
      </section>}
      {admin && people && <section className="card">
        <header className="wrap"><h2>{w.list} <small className="n">{people.length}</small></h2>{!example && <button type="button" className="primary" disabled={away} title={away ? w.onlySite : undefined} onClick={() => setAsk({ title: w.add, password: true, fresh: true, role: "operator", run: (a) => api.addPerson(a) })}><Icon name="plus" size={16} />{w.add}</button>}</header>
        <table className="table people"><thead><tr><th>{w.cols.person}</th><th>{w.cols.role}</th><th>{w.cols.state}</th><th>{w.cols.factor}</th><th>{w.cols.sessions}</th>{!example && <th><span className="sr">{w.cols.actions}</span></th>}</tr></thead>
          <tbody>{people.map((p) => <tr key={p.email} className={p.active ? "" : "off"}>
            <td><span><strong>{p.name}</strong><small>{p.email}{p.email === me?.user.email ? ` · ${w.me}` : ""}</small></span></td>
            <td data-l={w.cols.role}>{example ? w.role[p.role] : <select value={p.role} aria-label={`${w.cols.role}, ${p.name}`} disabled={away || !p.active} onChange={(e) => { const role = e.target.value as Role; setAsk({ title: w.ask.role(p.name), text: `${w.role[p.role]} → ${w.role[role]}. ${w.ask.roleText}`, password: true, run: ({ password }) => api.setRole(p.email, role, password) }); }}>{ROLES.map((r) => <option key={r} value={r}>{w.role[r]}</option>)}</select>}</td>
            <td data-l={w.cols.state}><Pill tone={!p.active ? "bad" : p.changePassword ? "warn" : "ok"}>{!p.active ? w.disabled : p.changePassword ? w.waiting : w.active}</Pill></td>
            <td data-l={w.cols.factor}>{p.secondFactor ? <span>{w.on}<small>{w.left(p.recoveryLeft)}</small></span> : w.off}</td>
            <td data-l={w.cols.sessions}>{p.sessions ? w.open(p.sessions) : w.none}</td>
            {!example && <td className="cell-actions"><Actions p={p} me={p.email === me?.user.email} away={away} ask={setAsk} /></td>}
          </tr>)}</tbody></table>
      </section>}
      {ask && <AskDialog a={ask} onClose={() => { setAsk(null); load(); }} onDone={done} />}
      {given && <Dialog keep title={w.oneTime} onClose={() => setGiven(null)}><p>{w.oneTimeText(given.person.name, given.hours)}</p><Secret text={given.oneTimePassword} /><p className="quiet">{w.keep}</p><footer className="actions"><button type="button" className="primary" onClick={() => setGiven(null)}>{w.handed}</button></footer></Dialog>}
      {open === "factor" && <Factor onClose={() => { setOpen(null); load(); }} />}
      {open === "password" && <Dialog title={w.password} onClose={() => setOpen(null)}><OwnPassword onDone={() => { setOpen(null); toast(w.changed, "ok"); }} go={w.go} /></Dialog>}
    </div>
  );
}
function Actions({ p, me, away, ask }: { p: Person; me: boolean; away: boolean; ask(a: Ask): void }) {
  const list: { label: string; off?: boolean; a: Ask }[] = [
    ...(me ? [] : [{ label: w.resetPassword, off: away, a: { title: w.ask.password(p.name), text: w.ask.passwordText, password: true, run: ({ password }: { password: string }) => api.resetPassword(p.email, password) } }]),
    ...(p.secondFactor ? [{ label: w.resetFactor, off: away, a: { title: w.ask.factor(p.name), text: w.ask.factorText, password: true, danger: true, run: ({ password }: { password: string }) => api.resetCode(p.email, password) } }] : []),
    ...(p.sessions ? [{ label: w.end, a: { title: w.ask.end(p.name), text: w.ask.endText, danger: true, run: () => api.endSessions(p.email) } }] : []),
    p.active ? { label: w.disable, a: { title: w.ask.disable(p.name), text: w.ask.disableText, danger: true, run: () => api.disable(p.email) } }
      : { label: w.enable, off: away, a: { title: w.ask.enable(p.name), text: w.ask.enableText, password: true, run: ({ password }) => api.enable(p.email, password) } },
  ];
  return <select className="more" aria-label={w.more(p.name)} value="" onChange={(e) => { const x = list[Number(e.target.value)]; if (x) ask(x.a); }}><option value="" disabled hidden>{w.cols.actions}</option>{list.map((x, i) => <option key={x.label} value={i} disabled={x.off}>{x.label}{x.off ? ` (${w.onlySite.toLowerCase()})` : ""}</option>)}</select>;
}
function AskDialog({ a, onClose, onDone }: { a: Ask; onClose(): void; onDone(r: unknown): void }) {
  const [v, setV] = useState({ password: "", role: a.role ?? ("viewer" as Role), email: "", name: "" }), [error, setError] = useState(""), [busy, setBusy] = useState(false);
  const field = (k: "email" | "name", label: string, type: string, auto: string) => <label>{label}<input type={type} autoComplete={auto} required value={v[k]} onChange={(e) => setV({ ...v, [k]: e.target.value })} /></label>;
  const send = async (e: FormEvent) => { e.preventDefault(); setBusy(true); setError(""); try { onDone(await a.run({ ...v, email: v.email.trim(), name: v.name.trim() })); } catch (x) { setError((x as Error).message); setBusy(false); } };
  return (
    <Dialog title={a.title} onClose={onClose}><form className="ask" onSubmit={send}>
      {a.text && <p>{a.text}</p>}
      {a.fresh && <>{field("name", w.name, "text", "off")}{field("email", w.email, "email", "off")}<label>{w.cols.role}<select value={v.role} onChange={(e) => setV({ ...v, role: e.target.value as Role })}>{ROLES.map((r) => <option key={r} value={r}>{w.role[r]}</option>)}</select></label></>}
      {a.password && <label>{w.yours}<Password autoComplete="current-password" required value={v.password} onChange={(password) => setV({ ...v, password })} /></label>}
      <p className="form-error" role="alert">{error}</p>
      <footer className="actions"><button type="button" onClick={onClose}>{t.common.cancel}</button><button type="submit" className={a.danger ? "danger" : "primary"} disabled={busy}>{busy ? w.working : w.go}</button></footer>
    </form></Dialog>
  );
}
const Secret = ({ text, label }: { text: string; label?: string }) => {
  const [copied, setCopied] = useState(false);
  return <p className="secret"><code aria-label={label}>{text}</code><button type="button" onClick={() => navigator.clipboard?.writeText(text).then(() => setCopied(true), () => {})}>{copied ? w.copied : w.copy}</button></p>;
};
/** The second factor in three steps: who you are, the phone, the codes for the day the phone is lost. */
function Factor({ onClose }: { onClose(): void }) {
  const [password, setPassword] = useState(""), [code, setCode] = useState(""), [key, setKey] = useState<{ secret: string; uri: string } | null>(null), [codes, setCodes] = useState<string[] | null>(null), [error, setError] = useState(""), [busy, setBusy] = useState(false);
  const step = (f: () => Promise<void>) => async (e: FormEvent) => { e.preventDefault(); setBusy(true); setError(""); try { await f(); } catch (x) { setError((x as Error).message); } setBusy(false); };
  const picture = useMemo(() => { if (!key) return null; const m = qr(key.uri); return { n: m.length, d: m.flatMap((r, y) => r.map((on, x) => (on ? `M${x} ${y}h1v1h-1z` : ""))).join("") }; }, [key]);
  let inside: ReactNode;
  if (codes) inside = <div className="ask"><p>{w.recoveryText}</p><ul className="codes">{codes.map((c) => <li key={c}><code>{c}</code></li>)}</ul><Copy text={codes.join("\n")} /><footer className="actions"><button type="button" className="primary" onClick={() => { toast(w.ready, "ok"); onClose(); }}>{w.kept}</button></footer></div>;
  else if (key && picture) inside = <form className="ask" onSubmit={step(async () => setCodes((await api.confirmCode(code.replace(/\s/g, ""))).recovery))}>
    <p>{w.scan}</p><svg className="qr" viewBox={`-3 -3 ${picture.n + 6} ${picture.n + 6}`} shapeRendering="crispEdges" role="img" aria-label={w.scan}><path fill="#fff" d={`M-3-3h${picture.n + 6}v${picture.n + 6}h-${picture.n + 6}z`} /><path d={picture.d} /></svg>
    <p className="quiet">{w.byHand}</p><Secret text={key.secret.replace(/(.{4})(?=.)/g, "$1 ")} />
    <label>{w.code}<input inputMode="numeric" autoComplete="one-time-code" maxLength={7} autoFocus value={code} onChange={(e) => setCode(e.target.value)} /></label><p className="form-error" role="alert">{error}</p>
    <footer className="actions"><button type="submit" className="primary" disabled={busy || code.replace(/\s/g, "").length < 6}>{busy ? w.working : w.confirm}</button></footer></form>;
  else inside = <form className="ask" onSubmit={step(async () => setKey(await api.enrol(password)))}><p>{w.offText}</p><label>{w.current}<Password autoComplete="current-password" required value={password} onChange={setPassword} /></label><p className="form-error" role="alert">{error}</p><footer className="actions"><button type="button" onClick={onClose}>{t.common.cancel}</button><button type="submit" className="primary" disabled={busy || !password}>{busy ? w.working : w.next}</button></footer></form>;
  return <Dialog keep={!!codes} title={codes ? w.recovery : w.factor} onClose={onClose}>{inside}</Dialog>;
}
const Copy = ({ text }: { text: string }) => { const [done, setDone] = useState(false); return <button type="button" onClick={() => navigator.clipboard?.writeText(text).then(() => setDone(true), () => {})}>{done ? w.copied : w.copy}</button>; };

/** Used here, and in the sign-in when the password was for one time. */
export function OwnPassword({ old: known, onDone, go }: { old?: string; onDone(): void; go: string }) {
  const s = t.signin, [old, setOld] = useState(known ?? ""), [fresh, setFresh] = useState(""), [again, setAgain] = useState(""), [error, setError] = useState(""), [busy, setBusy] = useState(false);
  const save = async (e: FormEvent) => { e.preventDefault(); if (fresh !== again) return setError(s.differ); setBusy(true); setError(""); try { await api.password(old, fresh); onDone(); } catch (x) { setError((x as Error).message); setBusy(false); } };
  return (
    <form className="ask" onSubmit={save}>
      {known === undefined && <label>{w.current}<Password autoComplete="current-password" required value={old} onChange={setOld} /></label>}
      <label>{s.fresh}<Password autoComplete="new-password" autoFocus={known !== undefined} required minLength={12} value={fresh} onChange={setFresh} /></label>
      <label>{s.again}<Password autoComplete="new-password" required value={again} onChange={setAgain} /></label>
      <p className="form-error" role="alert">{error}</p>
      <footer className="actions"><button type="submit" className="primary" disabled={busy}>{busy ? s.saving : go}</button></footer>
    </form>
  );
}
