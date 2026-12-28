import "@oroneta/ui/styles.css";
import "./live.css";
import { setHome } from "@oroneta/ui";
import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import { App } from "./App";
import { start } from "./client";

setHome("dashboard");
start();
createRoot(document.getElementById("root")!).render(<StrictMode><App /></StrictMode>);
