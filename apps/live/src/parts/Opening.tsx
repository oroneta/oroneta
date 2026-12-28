import { Tile } from "@oroneta/ui";
import { useLive } from "../client";

/** The seconds before the port is there. The patrols are flown for real, only quicker, so that part can be counted. */
export function Opening() {
  const { radioUp, opening: done, failed } = useLive(), at = !radioUp ? 0 : !done ? 1 : 2;
  if (failed) return <div className="loading"><Tile size={44} /><p role="alert">The simulation could not go on in this browser: {failed}</p><button type="button" onClick={() => location.reload()}>Start again</button></div>;
  return (
    <div className="loading opening"><Tile size={44} />
      <p className="pitch"><strong>Drones and towers that watch a port together.</strong></p>
      <ol>{["Loading the radio, the real ARIS code", "Starting the port, its towers and its drones", "Flying the first patrols"].map((x, i) => <li key={x} className={i < at ? "done" : i === at ? "now" : ""} aria-current={i === at ? "step" : undefined}>{x}{i === 2 && at === 2 ? `, ${done} %` : ""}</li>)}</ol>
      <progress max={100} value={at === 2 ? done : 0} aria-label="First patrols" />
    </div>
  );
}
