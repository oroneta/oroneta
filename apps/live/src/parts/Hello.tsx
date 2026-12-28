import { go, Icon } from "@oroneta/ui";
import { create } from "zustand";
import wide from "../assets/port-1600.avif";
import small from "../assets/port-800.avif";
import { scene } from "./scenes";

/** Until the page is opened again. */
const useClosed = create(() => ({ closed: false }));
/** What this is and why it matters, for somebody who has just arrived. It covers nothing, and the way to see it is one button. */
export function Hello() {
  if (useClosed((s) => s.closed)) return null;
  // There the words are enough, and the first load is lighter.
  const phone = matchMedia("(max-width:759px)").matches;
  const close = () => useClosed.setState({ closed: true });
  return (
    <section className="card hello" aria-label="Welcome">
      {!phone && <img src={wide} srcSet={`${small} 800w, ${wide} 1600w`} sizes="50vw" width={1600} height={1067} alt="A Plus over a port in the evening" />}
      <div>
        <h2>One person can watch a whole port.</h2>
        <p>Cameras on towers see it, a drone goes to check, and a person decides. Here that person is you.</p>
        <p className="quiet">The port is simulated. The panel, the engine and the radio code are the ones of Oroneta, running in your browser.</p>
        <div className="actions left"><button type="button" className="primary" onClick={() => { close(); void scene("intruder"); }}>Send an intruder</button><button type="button" className="link" onClick={() => go("discover", "how")}>How it works</button></div>
      </div>
      {!phone && <small className="render">Picture: a render of the design</small>}
      <button type="button" className="icon-btn" aria-label="Close the welcome" onClick={close}><Icon name="close" /></button>
    </section>
  );
}
