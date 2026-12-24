import "@oroneta/ui/styles.css";
import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import { App } from "./App";
import { resume } from "@oroneta/ui";

resume();
createRoot(document.getElementById("root")!).render(<StrictMode><App /></StrictMode>);
