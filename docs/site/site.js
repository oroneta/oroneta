const $ = (s) => document.querySelector(s), menu = $("#menu"), open = $("#open"), q = $("#q"), hits = $("#hits");
const showMenu = (on) => { menu.classList.toggle("open", on); open.setAttribute("aria-expanded", on); open.textContent = on ? "Close" : "Menu"; document.body.style.overflow = on ? "hidden" : ""; };
open.addEventListener("click", () => showMenu(!menu.classList.contains("open")));
menu.addEventListener("click", (e) => { if (e.target.closest("a")) showMenu(false); });

for (const b of document.querySelectorAll(".code button")) b.addEventListener("click", async () => {
  try { await navigator.clipboard.writeText(b.parentElement.querySelector("code").textContent); b.textContent = "Copied"; } catch { b.textContent = "Select and copy"; }
  setTimeout(() => { b.textContent = "Copy"; }, 1600);
});

let index, at = 0;
const load = () => index ??= fetch("search.json").then((r) => r.json()).catch(() => { index = undefined; return []; });
const el = (tag, text, cls) => { const e = document.createElement(tag); if (text) e.textContent = text; if (cls) e.className = cls; return e; };
/** The words around the first match, with the matches marked. Built with nodes: nothing typed becomes HTML. */
function around(text, words) {
  const low = text.toLowerCase(), first = Math.min(...words.map((w) => low.indexOf(w)).filter((i) => i >= 0), text.length);
  const from = first === text.length ? 0 : Math.max(0, first - 50), cut = text.slice(from, from + 150), out = el("span", from ? "…" : "");
  const re = new RegExp(`(${words.map((w) => w.replace(/[.*+?^${}()|[\]\\]/g, "\\$&")).join("|")})`, "gi");
  for (const [i, part] of cut.split(re).entries()) out.append(i % 2 ? el("mark", part) : part);
  if (from + 150 < text.length) out.append("…");
  return out;
}
const mark = (i) => { const all = [...hits.querySelectorAll("a")]; at = all.length ? (i + all.length) % all.length : 0; all.forEach((a, j) => a.setAttribute("aria-selected", j === at)); all[at]?.scrollIntoView({ block: "nearest" }); q.setAttribute("aria-activedescendant", all[at]?.id ?? ""); };
const close = () => { hits.hidden = true; q.setAttribute("aria-expanded", "false"); };
async function search() {
  const words = q.value.toLowerCase().split(/\s+/).filter(Boolean);
  if (!words.length) return close();
  const all = await load();
  const found = all.map((s) => { const h = s.h.toLowerCase(), t = s.t.toLowerCase(); return { s, n: words.every((w) => h.includes(w) || t.includes(w)) ? words.reduce((n, w) => n + (h.includes(w) ? 10 : 0) + Math.min(5, t.split(w).length - 1), 1) : 0 }; })
    .filter((x) => x.n).sort((a, b) => b.n - a.n).slice(0, 8);
  hits.replaceChildren(...found.map(({ s }, i) => { const a = el("a"); a.href = s.u; a.id = `hit${i}`; a.setAttribute("role", "option"); a.append(el("small", s.p), el("b", s.h), around(s.t, words)); return a; }));
  if (!found.length) hits.append(el("p", `Nothing found for “${q.value.trim()}”`));
  hits.hidden = false; q.setAttribute("aria-expanded", "true"); mark(0);
}
q.addEventListener("focus", load); q.addEventListener("input", search);
hits.addEventListener("click", (e) => { if (e.target.closest("a")) { q.value = ""; close(); } });
q.addEventListener("keydown", (e) => {
  if (e.key === "ArrowDown" || e.key === "ArrowUp") { e.preventDefault(); mark(at + (e.key === "ArrowDown" ? 1 : -1)); }
  if (e.key === "Enter") hits.querySelectorAll("a")[at]?.click();
  if (e.key === "Escape") { q.value = ""; close(); q.blur(); }
});
document.addEventListener("click", (e) => { if (!e.target.closest(".find")) close(); });
document.addEventListener("keydown", (e) => {
  if (e.key === "/" && !/INPUT|TEXTAREA/.test(document.activeElement.tagName)) { e.preventDefault(); q.focus(); }
  if (e.key === "Escape" && menu.classList.contains("open")) { showMenu(false); open.focus(); }
});

const links = [...document.querySelectorAll("#toc a")], parts = links.map((a) => document.getElementById(decodeURIComponent(a.hash.slice(1))));
const follow = () => { let i = parts.findLastIndex((p) => p.getBoundingClientRect().top < 140); if (innerHeight + scrollY > document.body.scrollHeight - 4) i = parts.length - 1; links.forEach((a, j) => a.classList.toggle("here", j === Math.max(0, i))); };
if (links.length) { addEventListener("scroll", follow, { passive: true }); follow(); }

/** A picture opens large in the same page. Without this script, its link opens the file. */
const shots = [...document.querySelectorAll(".picture")];
if (shots.length && window.HTMLDialogElement) {
  const box = el("dialog", "", "viewer"), img = el("img"), says = el("p"), bar = el("div"); let n = 0;
  const show = (i) => { n = (i + shots.length) % shots.length; img.src = shots[n].href; img.alt = shots[n].querySelector("img").alt; says.textContent = img.alt; };
  const button = (text, label, act) => { const b = el("button", text); b.type = "button"; b.setAttribute("aria-label", label); b.addEventListener("click", act); return b; };
  bar.append(says, ...(shots.length > 1 ? [button("←", "Picture before", () => show(n - 1)), button("→", "Next picture", () => show(n + 1))] : []), button("Close", "Close the picture", () => box.close()));
  box.append(img, bar); box.setAttribute("aria-label", "Picture"); document.body.append(box);
  box.addEventListener("keydown", (e) => { if (e.key === "ArrowLeft") show(n - 1); if (e.key === "ArrowRight") show(n + 1); });
  img.addEventListener("click", () => box.close());
  box.addEventListener("close", () => { document.body.style.overflow = ""; img.removeAttribute("src"); shots[n].focus({ preventScroll: true }); shots[n].scrollIntoView({ block: "nearest" }); });
  shots.forEach((a, i) => a.addEventListener("click", (e) => { if (e.metaKey || e.ctrlKey || e.shiftKey) return; e.preventDefault(); show(i); box.showModal(); document.body.style.overflow = "hidden"; }));
}
