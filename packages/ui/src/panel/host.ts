import { createContext, useContext, type ReactNode } from "react";

/** What the page around the panel puts in its own places. Mirador has a server and accounts, and gives almost nothing. The demo fills the rest.
    A screen never asks which page it is in: it shows what is in its place, or nothing. */
export interface PanelHost {
  /** In the title of the tab. */
  title: string;
  /** Behind "All calm" in the Dashboard. */
  calm?: string;
  /** Instead of "Simulated", always in the header. */
  mark?: { text: string; hint: string };
  /** At the end of the header, instead of the account and the way out. */
  links?: ReactNode;
  /** There are no accounts behind it: what People shows is an example, only to look at, and this says so. */
  example?: string;
  /** Above the Dashboard. */
  hello?: ReactNode;
  /** Below every screen, in its own row, so that it covers nothing. */
  foot?: ReactNode;
  /** While the port opens. */
  opening?: ReactNode;
  /** A second page in Network. */
  network?: { id: string; name: string; body: ReactNode };
  /** A screen of its own. */
  discover?: ReactNode;
}
const Context = createContext<PanelHost>({ title: "Mirador" });
export const PanelHostProvider = Context.Provider;
export const useHost = () => useContext(Context);
