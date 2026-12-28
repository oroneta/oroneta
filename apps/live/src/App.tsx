import { Panel, Toasts, type PanelHost } from "@oroneta/ui";
import { lazy, Suspense } from "react";
import { Hello } from "./parts/Hello";
import { Links } from "./parts/Links";
import { Opening } from "./parts/Opening";
import { TryIt } from "./parts/TryIt";

const Discover = lazy(() => import("./sections/Discover").then((m) => ({ default: m.Discover })));
const OneOrder = lazy(() => import("./sections/OneOrder").then((m) => ({ default: m.OneOrder })));

/** Everything that the demo adds to the panel. The panel itself is the one of Mirador, in packages/ui. */
const HOST: PanelHost = {
  title: "Oroneta demo",
  mark: { text: "Demo, simulated port", hint: "The drones, the radio waves and the port are simulated. Everything runs in your browser" },
  links: <Links />,
  example: "This is an example. The demo has no accounts, so there is nothing to sign in to or to change here. In a real port, an administrator adds people, gives them a role and sets up a second factor on this page.",
  hello: <Hello />,
  foot: <TryIt />,
  opening: <Opening />,
  network: { id: "order", name: "One order, byte by byte", body: <Suspense><OneOrder /></Suspense> },
  discover: <Suspense><Discover /></Suspense>,
};
export const App = () => <><Panel host={HOST} /><Toasts alarm /></>;
