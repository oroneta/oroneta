/** Where the panel remembers things in this browser: layers, sound, the session. A page with <html data-keep="nothing">, as the demo, forgets them when it closes. */
const memory = (): Storage => Object.create({
  getItem(this: Record<string, string>, k: string) { return Object.hasOwn(this, k) ? this[k]! : null; },
  setItem(this: Record<string, string>, k: string, v: string) { this[k] = String(v); },
  removeItem(this: Record<string, string>, k: string) { delete this[k]; },
}) as Storage;
const only = typeof document === "object" && document.documentElement?.dataset.keep === "nothing" ? memory() : null;
export const local = (): Storage => only ?? localStorage;
export const tabOnly = (): Storage => only ?? sessionStorage;
