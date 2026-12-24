import { useState, type FormEvent } from "react";
import { signIn, Swallow, SWALLOW, t, Wordmark } from "@oroneta/ui";

const w = t.signin;
export function SignIn() {
  const [email, setEmail] = useState(""), [password, setPassword] = useState(""), [keep, setKeep] = useState(false);
  const [error, setError] = useState(""), [busy, setBusy] = useState(false);
  const submit = async (e: FormEvent) => {
    e.preventDefault();
    if (!email.trim() || !password) return setError(w.missing);
    setBusy(true); setError("");
    try { await signIn(email.trim(), password, keep); } catch (x) { setError((x as Error).message); setBusy(false); }
  };
  return (
    <main className="signin">
      <Dusk />
      <div className="signin-bar"><Swallow size={26} /><Wordmark /><span>Mirador</span></div>
      <p className="tagline"><span>{w.line1}</span><strong>{w.line2}</strong></p>
      <form onSubmit={submit} noValidate>
        <h1>{w.title}</h1>
        <p>{w.lead}</p>
        <label>{w.email}<input type="email" autoComplete="username" autoFocus value={email} onChange={(e) => setEmail(e.target.value)} aria-invalid={!!error} /></label>
        <label>{w.password}<input type="password" autoComplete="current-password" value={password} onChange={(e) => setPassword(e.target.value)} aria-invalid={!!error} /></label>
        <label className="switch"><input type="checkbox" checked={keep} onChange={(e) => setKeep(e.target.checked)} /><i aria-hidden="true" />{w.keep}</label>
        <p className="form-error" role="alert">{error}</p>
        <button type="submit" className="primary" disabled={busy}>{busy ? w.busy : w.go}</button>
      </form>
    </main>
  );
}

const INK = "#0b0a0f";
const BIRDS: [number, number, number, number][] = [[430, 270, 84, -14], [340, 330, 50, -10], [522, 352, 44, -20], [276, 388, 32, -8], [596, 416, 28, -22], [222, 434, 22, -6]];
/** The original looked up at a lilac sky through black trees. This is the same sky from a quay: cranes, a Centinela and the flock coming home. */
const Dusk = () => (
  <svg className="dusk" viewBox="0 0 900 1000" preserveAspectRatio="xMinYMax slice" aria-hidden="true">
    <defs>
      <linearGradient id="d-sky" x1="0" x2="1" y1=".35" y2="0"><stop offset="0" stopColor="#c9b3ec" /><stop offset=".22" stopColor="#8f80b4" /><stop offset=".48" stopColor="#474158" /><stop offset=".78" stopColor="#17151d" /><stop offset="1" stopColor="#0c0b10" /></linearGradient>
      <linearGradient id="d-low" x1="0" x2="0" y1="0" y2="1"><stop offset="0" stopColor="#0c0b10" stopOpacity="0" /><stop offset="1" stopColor="#0c0b10" stopOpacity=".85" /></linearGradient>
      <linearGradient id="d-edge" x1="0" x2="1"><stop offset=".5" stopColor="#0c0b10" stopOpacity="0" /><stop offset="1" stopColor="#0c0b10" /></linearGradient>
      <g id="d-crane" fill="none" stroke={INK} strokeWidth="9"><path d="M0 0V-190M86 0V-190M-8 -190H94M0 -96H86M0 -190L86 -96M86 -190L0 -96" /><path d="M20 -190V-330M66 -190V-330M-110 -232H300M43 -330L280 -232M43 -330L-100 -232M20 -330H66" strokeWidth="7" /><path d="M210 -232V-150" strokeWidth="3" /><path d="M188 -150H232V-134H188Z" fill={INK} /></g>
    </defs>
    <rect width="900" height="1000" fill="url(#d-sky)" />
    <rect y="560" width="900" height="440" fill="url(#d-low)" />
    <use href="#d-crane" transform="translate(40 880) scale(1.02)" /><use href="#d-crane" transform="translate(430 880) scale(.82)" /><use href="#d-crane" transform="translate(690 880) scale(.56)" />
    <path fill={INK} d="M0 872H900V1000H0ZM0 800H28V872H0ZM210 836H330V872H210ZM222 806H322V838H222ZM540 846H648V872H540ZM361 872V650H366V872ZM363 652A12 12 0 1 0 363 628A12 12 0 0 0 363 652Z" />
    <circle cx="363" cy="640" r="4.5" fill="#fff" /><circle cx="363" cy="640" r="19" fill="none" stroke="#fff" strokeOpacity=".5" /><circle cx="363" cy="640" r="32" fill="none" stroke="#fff" strokeOpacity=".22" />
    {BIRDS.map(([x, y, s, r]) => <path key={x} d={SWALLOW} fill={INK} transform={`translate(${x} ${y}) rotate(${r}) scale(${s})`} />)}
    <rect width="900" height="1000" fill="url(#d-edge)" />
  </svg>
);
