const YES: [string, string][] = [
  ["The radio code", "The C of ARIS and of our simulator of the air, compiled to WebAssembly. For the same input it gives the same output, to the byte, as the program that our server uses."],
  ["The brain", "The engine of the server: who flies, where, how far apart, what happens when something breaks. It is not a copy for the web."],
  ["The panel", "The map, the orders and the cameras are those of Mirador, our control panel."],
  ["The messages", "Encrypted, signed and numbered as they would be between two real radios."],
];
const NO: [string, string][] = [
  ["Nothing has flown", "No Oroneta drone has been built. How they move, the battery, the wind and what the cameras notice are models."],
  ["The radio waves are a model", "Distance, noise and two radios talking at once. Nobody has measured the range at a port."],
  ["The port does not exist", "Port de Llevant, its ships and its intruders are invented."],
  ["The pictures are drawn", "The camera shows a 3D scene. There is no AI looking at it here: the simulator decides what is noticed, and how surely."],
  ["Nothing is certified", "Neither the aircraft, nor the radio, nor the company. The ARIS Alliance has not verified any of our boards."],
  ["Figures are not measurements", "“Calculated” comes from the design files. “Target” is what we aim for."],
];
export function Real() {
  return (
    <>
      <h2>What is real and what is not</h2>
      <p className="lead">Everything on this page runs in your browser. It has no server, no accounts and no cookies, and it sends nothing anywhere. If you close it, all of it is gone.</p>
      <div className="split halves">
        <section className="card"><h2>Real</h2><dl className="truth">{YES.map(([a, b]) => <div key={a}><dt>{a}</dt><dd>{b}</dd></div>)}</dl></section>
        <section className="card not"><h2>Not real, or not yet</h2><dl className="truth">{NO.map(([a, b]) => <div key={a}><dt>{a}</dt><dd>{b}</dd></div>)}</dl></section>
      </div>
      <footer className="colophon">
        <p><strong>Radio licence.</strong> <a href="./aris-air.wasm" download>aris-air.wasm</a> is free software under the <a href="./aris-air.LICENSE.txt">GPL, version 2 or later</a>, and runs apart from the rest in a worker of its own. Its sources: ours are <a href="./aris-air-source/main.c">main.c</a>, <a href="./aris-air-source/air.c">air.c</a>, <a href="./aris-air-source/air.h">air.h</a>, <a href="./aris-air-source/line.c">line.c</a>, <a href="./aris-air-source/chunks.c">chunks.c</a> and <a href="./aris-air-source/build.sh">build.sh</a>. The rest is <a href="https://github.com/aris-radio/lib-protoarisr-c">lib-protoarisr-c 2.4.0</a>.</p>
        <p>ARIS is a project of its own, and is not responsible for Oroneta.</p>
      </footer>
    </>
  );
}
