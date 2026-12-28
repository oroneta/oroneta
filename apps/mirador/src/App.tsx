import { Panel, Toasts, useStore, type PanelHost } from "@oroneta/ui";
import wave from "./assets/wave.webp";
import { SignIn } from "./SignIn";

const HOST: PanelHost = { title: "Mirador", calm: wave };
/** The panel lives in packages/ui, because the demo shows the same one. Here it is behind the sign-in. */
export function App() {
  const inside = useStore((s) => !!s.user && !s.oneTime);
  return <>{inside ? <Panel host={HOST} /> : <SignIn />}<Toasts alarm={inside} /></>;
}
