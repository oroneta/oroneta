/* The tone is open on purpose: it must stay true as the project moves, without dates or states to update.
   What works here is a fact. What comes is written as a goal. "Simulated" stays in the header. */
const HERE: [string, string][] = [
  ["The radio code", "The C of ARIS and of our simulator of the air, compiled to WebAssembly. For the same input it gives the same output, to the byte, as the program that our server uses."],
  ["The brain", "The engine of the server: who flies, where, how far apart, what happens when something breaks. The same one, not a copy for the web."],
  ["The panel", "The map, the orders and the cameras are those of Mirador, our control panel."],
  ["The messages", "Encrypted, signed and numbered, as between two radios."],
];
const NEXT: [string, string][] = [
  ["From the screen to the sky", "Five drones designed as one family, from the palm of a hand to 21-inch propellers. Each flight in the simulator prepares the ones outside."],
  ["A radio of our own", "Pluma puts ARIS in 30 by 30 mm, so that even the smallest drone is part of the flock."],
  ["Eyes that understand", "Our detection learns to tell a person, a vehicle, a boat, fire and smoke. It proposes, and a person always decides."],
  ["Safe by design", "Remote identification, a way to end a flight that does not depend on the autopilot, and a way home that needs no radio. We design for the European rules from the first drawing."],
  ["Ports first, then further", "Ports, solar plants, industry and large sites: places that are too big to watch on foot and too important to leave alone."],
  ["Open where it matters", "The radio is open, so nobody is tied to one maker. We want a network that others can join."],
];
export function Real() {
  return (
    <>
      <h2>A flock that sees first and always returns</h2>
      <p className="lead">We want large places to be safer without filling them with people or fences: drones and towers that work together, understand each other by radio and keep going when the internet does not. This page is where you can already try it.</p>
      <div className="split halves">
        <section className="card"><h2>What you can try here</h2><dl className="truth">{HERE.map(([a, b]) => <div key={a}><dt>{a}</dt><dd>{b}</dd></div>)}</dl></section>
        <section className="card"><h2>Where we are going</h2><dl className="truth">{NEXT.map(([a, b]) => <div key={a}><dt>{a}</dt><dd>{b}</dd></div>)}</dl></section>
      </div>
      <p className="lead">Do you look after a port or another large site, build hardware or work with radio? <a href="https://github.com/oroneta">Come and build it with us</a>.</p>
      <footer className="colophon">
        <p><strong>About this page.</strong> A simulation: Port de Llevant, the flights, the camera pictures and the radio waves are models, and the software is ours. It runs in your browser, with no accounts and no cookies, and it sends nothing anywhere.</p>
        <p><strong>Radio licence.</strong> <a href="./aris-air.wasm" download>aris-air.wasm</a> is free software under the <a href="./aris-air.LICENSE.txt">GPL, version 2 or later</a>, and runs apart from the rest in a worker of its own. Its sources: ours are <a href="./aris-air-source/main.c">main.c</a>, <a href="./aris-air-source/air.c">air.c</a>, <a href="./aris-air-source/air.h">air.h</a>, <a href="./aris-air-source/line.c">line.c</a>, <a href="./aris-air-source/chunks.c">chunks.c</a> and <a href="./aris-air-source/build.sh">build.sh</a>. The rest is <a href="https://github.com/aris-radio/lib-protoarisr-c">lib-protoarisr-c 2.4.0</a>.</p>
        <p>ARIS is a project of its own, and is not responsible for Oroneta.</p>
      </footer>
    </>
  );
}
