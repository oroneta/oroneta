import { useEffect, useState, type FormEvent } from "react";
import { api, ApiError, chosePassword, signIn, Password, signOut, Swallow, t, useStore, Wordmark } from "@oroneta/ui";
import dusk from "../assets/dusk.avif";
import { OwnPassword } from "./People";

const w = t.signin;
export function SignIn() {
  const [email, setEmail] = useState(""), [password, setPassword] = useState(""), [keep, setKeep] = useState(false);
  const [error, setError] = useState(""), [busy, setBusy] = useState(false);
  // From outside the site the server also wants the code of the phone.
  const [outside, setOutside] = useState(false), [code, setCode] = useState(""), oneTime = useStore((s) => s.oneTime), ended = useStore((s) => s.ended);
  // The count of incidents belongs to a panel that is watching. This screen is not.
  useEffect(() => { document.title = `${ended ? t.session.signedOut : w.go} · Mirador`; }, [ended]);
  useEffect(() => { api.health().then((h) => setOutside(h.remote), () => {}); }, []);
  const submit = async (e: FormEvent) => {
    e.preventDefault();
    if (!email.trim() || !password) return setError(w.missing);
    if (outside && !code.trim()) return setError(w.missingCode);
    setBusy(true); setError("");
    try { await signIn(email.trim(), password, keep, outside ? code.trim() : undefined); setBusy(false); } catch (x) { if (x instanceof ApiError && x.code) setOutside(true); setError((x as Error).message); setBusy(false); }
  };
  return (
    <main className="signin">
      <img className="dusk" src={dusk} alt="" />
      <div className="signin-bar"><Swallow size={26} /><Wordmark /><span>Mirador</span></div>
      <p className="tagline"><span>{w.line1}</span><strong>{w.line2}</strong></p>
      {oneTime ? <div className="form"><h1>{w.first}</h1><p>{w.firstLead}</p><OwnPassword old={oneTime.old} onDone={chosePassword} go={w.save} /><button type="button" className="link" onClick={() => signOut()}>{t.common.cancel}</button></div> : <form onSubmit={submit} noValidate>
        <h1>{w.title}</h1>
        {ended && <p className="notice bad ended" role="alert">{ended}</p>}
        <p>{w.lead}</p>
        <label>{w.email}<input type="email" autoComplete="username" autoFocus value={email} onChange={(e) => setEmail(e.target.value)} aria-invalid={!!error} /></label>
        <label>{w.password}<Password autoComplete="current-password" value={password} onChange={setPassword} aria-invalid={!!error} /></label>
        {outside && <label>{w.code}<input inputMode="text" autoComplete="one-time-code" maxLength={40} value={code} onChange={(e) => setCode(e.target.value)} aria-invalid={!!error} /><small>{w.outside} {w.codeHint}</small></label>}
        {!outside && <label className="switch"><input type="checkbox" checked={keep} onChange={(e) => setKeep(e.target.checked)} /><i aria-hidden="true" />{w.keep}</label>}
        <p className="form-error" role="alert">{error}</p>
        <button type="submit" className="primary" disabled={busy}>{busy ? w.busy : w.go}</button>
        <p className="quiet copyright">© {new Date().getFullYear()} Oroneta</p>
      </form>}
    </main>
  );
}

