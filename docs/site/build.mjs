// Builds the documentation site from the Markdown of docs/. No dependencies.
// Usage: node docs/site/build.mjs [output folder]      (docs/site/dist by default)
import { cpSync, existsSync, mkdirSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { basename, dirname, join, relative, resolve } from "node:path";
import { fileURLToPath } from "node:url";

const HERE = dirname(fileURLToPath(import.meta.url)), DOCS = resolve(HERE, ".."), ROOT = resolve(DOCS, "..");
const OUT = resolve(process.argv[2] ?? join(HERE, "dist"));
const SOURCE = "https://github.com/oroneta/oroneta/blob/main/";
/** Every page, in reading order: [group, file, address, name in the menu]. */
const PAGES = [
  ["Start", "guide/README.md", "index", "Welcome"],
  ["Start", "guide/how-it-works.md", "how-it-works", "How it works"],
  ["Start", "guide/gallery.md", "gallery", "Gallery"],
  ["Start", "guide/glossary.md", "glossary", "Glossary"],
  ["The system", "guide/drones.md", "drones", "Drones"],
  ["The system", "guide/centinela-and-nest.md", "centinela-and-nest", "Centinela and Nest"],
  ["The system", "guide/radio.md", "radio", "The radio"],
  ["Use it", "guide/guard-guide.md", "guard-guide", "The panel, for guards"],
  ["Use it", "guide/plan-a-site.md", "plan-a-site", "Plan a site"],
  ["Reference", "MANUAL.md", "manual", "Product manual"],
  ["Reference", "REMOTE-ACCESS.md", "remote-access", "Remote access"],
  ["Reference", "regulation/README.md", "regulation", "Regulation"],
].filter(([, file]) => existsSync(join(DOCS, file)));
const addressOf = new Map(PAGES.map(([, file, slug]) => [join(DOCS, file), slug]));
const images = new Map(), broken = [];

const esc = (s) => s.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");
/** The same anchors as GitHub, so that a link works in both places. */
const slugger = () => { const seen = new Map(); return (t) => { const s = t.toLowerCase().replace(/<[^>]+>|[`*]/g, "").replace(/[^\p{L}\p{N}\s_-]/gu, "").trim().replace(/\s/g, "-"), n = seen.get(s) ?? 0; seen.set(s, n + 1); return n ? `${s}-${n}` : s; }; };

function address(href, file) {
  if (/^(https?:|mailto:)/.test(href)) return href;
  const [path, hash = ""] = href.split("#"), tail = hash ? `#${hash}` : "";
  if (!path) return tail;
  let to = resolve(dirname(file), path);
  if (!existsSync(to)) broken.push(`${relative(ROOT, file)} -> ${href}`);
  if (existsSync(join(to, "README.md")) && addressOf.has(join(to, "README.md"))) to = join(to, "README.md");
  return addressOf.has(to) ? `${addressOf.get(to)}.html${tail}` : SOURCE + relative(ROOT, to) + tail;
}
function picture(src, alt, file) {
  const from = resolve(dirname(file), src);
  if (!existsSync(from)) { broken.push(`${relative(ROOT, file)} -> ${src}`); return ""; }
  images.set(from, basename(from));
  return `<a class="picture" href="images/${esc(basename(from))}"><img src="images/${esc(basename(from))}" alt="${esc(alt)}" loading="lazy"></a>`;
}
/** A picture that links to a film, alone in its line, is a player. In GitHub the same line is a picture that opens the film. */
const FILM = /^\[!\[([^\]]*)\]\(([^)\s]+)\)\]\(([^)\s]+\.mp4)\)$/;
function film(line, file) {
  const [, alt, ...parts] = FILM.exec(line.trim()), [poster, src] = parts.map((p) => resolve(dirname(file), p));
  for (const [i, f] of [poster, src].entries()) if (existsSync(f)) images.set(f, basename(f)); else broken.push(`${relative(ROOT, file)} -> ${parts[i]}`);
  return `<video class="film" controls playsinline preload="none" width="1920" height="1080" poster="images/${esc(basename(poster))}" src="images/${esc(basename(src))}" aria-label="${esc(alt)}"></video>`;
}
/** Pictures alone, one per line: a grid of small copies. Each one opens the large picture. */
const ALONE = /^!\[([^\]]*)\]\(([^)\s]+)\)$/;
function gallery(lines, file) {
  return `<div class="gallery">${lines.map((l) => {
    const [, alt, src] = ALONE.exec(l.trim()), from = resolve(dirname(file), src), little = join(dirname(from), "small", basename(from));
    const html = picture(src, alt, file);
    if (!html || !existsSync(little)) return html;
    images.set(little, `small/${basename(from)}`);
    return `<figure>${html.replace('<img src="images/', '<img src="images/small/')}<figcaption>${esc(alt)}</figcaption></figure>`;
  }).join("")}</div>`;
}
function inline(text, file) {
  const kept = [], keep = (html) => `\u0000${kept.push(html) - 1}\u0000`;
  let s = text.replace(/(`+)(.+?)\1/g, (_, __, code) => keep(`<code>${esc(code.trim())}</code>`));
  s = s.replace(/!\[([^\]]*)\]\(([^)\s]+)\)/g, (_, alt, src) => keep(picture(src, alt, file)));
  s = s.replace(/<(https?:\/\/[^>\s]+)>/g, (_, url) => keep(`<a href="${esc(url)}">${esc(url.replace(/^https?:\/\//, "").replace(/\/$/, ""))}</a>`));
  s = s.replace(/\[([^\]]+)\]\(((?:[^()\s]|\([^()]*\))+)\)/g, (_, label, href) => `${keep(`<a href="${esc(address(href, file))}">`)}${label}${keep("</a>")}`);
  s = esc(s).replace(/\*\*(.+?)\*\*/g, "<strong>$1</strong>").replace(/(^|[^\w*])\*([^*\s][^*]*?)\*(?!\w)/g, "$1<em>$2</em>");
  while (/\u0000\d+\u0000/.test(s)) s = s.replace(/\u0000(\d+)\u0000/g, (_, i) => kept[i]);
  return s;
}
const cells = (row) => row.trim().replace(/^\||\|$/g, "").split(/(?<!\\)\|/).map((c) => c.trim().replace(/\\\|/g, "|"));
const NOTE = /^\[!(NOTE|TIP|IMPORTANT|WARNING|CAUTION)\]\s*/;

function markdown(source, file, headings = [], anchor = slugger()) {
  const lines = source.replace(/\r/g, "").split("\n"), out = [];
  const starts = (l) => /^(#{1,6} |```|>|\s*([-*]|\d+\.) |\||---+\s*$)/.test(l);
  for (let i = 0; i < lines.length;) {
    const l = lines[i];
    if (!l.trim()) { i++; continue; }
    let m;
    if ((m = /^```(\w*)/.exec(l))) {
      const code = []; for (i++; i < lines.length && !lines[i].startsWith("```"); i++) code.push(lines[i]);
      i++; out.push(`<div class="code"><button type="button">Copy</button><pre tabindex="0"><code>${esc(code.join("\n"))}</code></pre></div>`);
    } else if ((m = /^(#{1,6}) (.+)/.exec(l))) {
      const depth = m[1].length, id = anchor(m[2].replace(/\[([^\]]+)\]\([^)]*\)/g, "$1")), html = inline(m[2], file);
      headings.push({ depth, id, html: html.replace(/<\/?a[^>]*>/g, "") });
      out.push(depth === 1 ? `<h1 id="${id}">${html}</h1>` : `<h${depth} id="${id}">${html}<a class="anchor" href="#${id}" aria-label="Link to this section">#</a></h${depth}>`); i++;
    } else if (/^---+\s*$/.test(l)) { out.push("<hr>"); i++; }
    else if (l.startsWith(">")) {
      const inside = []; for (; i < lines.length && lines[i].startsWith(">"); i++) inside.push(lines[i].replace(/^> ?/, ""));
      const kind = NOTE.exec(inside[0])?.[1]; if (kind) inside[0] = inside[0].replace(NOTE, "");
      out.push(`<aside class="note ${(kind ?? "note").toLowerCase()}">${markdown(inside.join("\n"), file, [], anchor)}</aside>`);
    } else if (l.startsWith("|") && /^\|[\s:|-]+\|?\s*$/.test(lines[i + 1] ?? "")) {
      const head = cells(l), rows = []; for (i += 2; i < lines.length && lines[i].startsWith("|"); i++) rows.push(cells(lines[i]));
      const titled = head.some(Boolean);
      out.push(`<div class="table" tabindex="0"><table>${titled ? `<thead><tr>${head.map((c) => `<th scope="col">${inline(c, file)}</th>`).join("")}</tr></thead>` : ""}<tbody>${rows.map((r) => `<tr>${r.map((c) => `<td>${inline(c, file)}</td>`).join("")}</tr>`).join("")}</tbody></table></div>`);
    } else if ((m = /^(\s*)([-*]|\d+\.) /.exec(l))) {
      const pad = m[1].length, ordered = /\d/.test(m[2]), items = [];
      for (; i < lines.length; i++) {
        const li = /^(\s*)([-*]|\d+\.) (.*)/.exec(lines[i]);
        if (li && li[1].length === pad) { if (/\d/.test(li[2]) !== ordered) break; items.push([li[3]]); }
        else if (lines[i].trim() && /^\s/.test(lines[i]) && items.length) items.at(-1).push(lines[i].slice(Math.min(pad + 2, lines[i].search(/\S/))));
        else if (!lines[i].trim() && /^\s+\S/.test(lines[i + 1] ?? "")) items.at(-1).push("");
        else break;
      }
      const start = ordered ? Number(/\d+/.exec(m[2])[0]) : 1, tag = ordered ? "ol" : "ul";
      out.push(`<${tag}${start > 1 ? ` start="${start}"` : ""}>${items.map(([first, ...rest]) => {
        const box = /^\[([ x])\] /.exec(first), text = box ? first.slice(4) : first;
        return `<li>${box ? (box[1] === "x" ? "☑ " : "☐ ") : ""}${inline(text, file)}${rest.length ? markdown(rest.join("\n"), file, [], anchor) : ""}</li>`; }).join("")}</${tag}>`);
    } else {
      const text = [l]; for (i++; i < lines.length && lines[i].trim() && !starts(lines[i]); i++) text.push(lines[i]);
      out.push(text.length === 1 && FILM.test(l.trim()) ? film(l, file) : text.length > 1 && text.every((t) => ALONE.test(t.trim())) ? gallery(text, file) : `<p>${text.map((t) => inline(t, file)).join("\n")}</p>`);
    }
  }
  return out.join("\n");
}

const plain = (html) => html.replace(/<a class="anchor".*?<\/a>|<button.*?<\/button>/g, "").replace(/<[^>]+>/g, " ").replace(/&lt;/g, "<").replace(/&gt;/g, ">").replace(/&quot;/g, '"').replace(/&amp;/g, "&").replace(/\s+/g, " ").trim();
const built = PAGES.map(([group, file, slug, name]) => {
  const headings = [], path = join(DOCS, file), html = markdown(readFileSync(path, "utf8"), path, headings);
  return { group, file, slug, name, html, headings, title: plain(headings.find((h) => h.depth === 1)?.html ?? name) };
});
// Links to a section of another page must find it
for (const p of built) for (const [, slug, id] of p.html.matchAll(/href="(?:([\w-]+)\.html)?#([^"]+)"/g))
  if (!built.find((q) => q.slug === (slug ?? p.slug))?.html.includes(`id="${id}"`)) broken.push(`docs/${p.file} -> ${slug ?? ""}#${id}`);
if (broken.length) { console.error(`Broken links:\n${[...new Set(broken)].join("\n")}`); process.exit(1); }

const index = built.flatMap((p) => p.html.split(/(?=<h[1-6] id=)/).filter((s) => s.trim()).map((part) => {
  const h = /^<h\d id="([^"]+)">(.*?)<\/h\d>/s.exec(part);
  return { p: p.name, u: `${p.slug}.html${h ? `#${h[1]}` : ""}`, h: h ? plain(h[2]) : p.title, t: plain(h ? part.slice(h[0].length) : part) };
}));
const template = readFileSync(join(HERE, "page.html"), "utf8");
const groups = [...new Set(PAGES.map(([g]) => g))];
rmSync(OUT, { recursive: true, force: true }); mkdirSync(join(OUT, "images/small"), { recursive: true }); mkdirSync(join(OUT, "fonts"));
built.forEach((p, i) => {
  const menu = groups.map((g) => `<p>${g}</p><ul>${built.filter((q) => q.group === g).map((q) => `<li><a href="${q.slug}.html"${q === p ? ' aria-current="page"' : ""}>${q.name}</a></li>`).join("")}</ul>`).join("");
  const toc = p.headings.filter((h) => h.depth === 2), before = built[i - 1], after = built[i + 1];
  const fill = {
    title: p.slug === "index" ? "Oroneta documentation" : `${esc(p.title)} · Oroneta`, menu, content: p.html, group: p.group,
    about: esc(plain(/<p>.*?<\/p>/s.exec(p.html)?.[0] ?? "").slice(0, 155)),
    toc: toc.length > 1 ? `<p>On this page</p><ul>${toc.map((h) => `<li><a href="#${h.id}">${h.html}</a></li>`).join("")}</ul>` : "",
    turn: `${before ? `<a rel="prev" href="${before.slug}.html"><small>Before</small>${before.name}</a>` : "<span></span>"}${after ? `<a rel="next" href="${after.slug}.html"><small>Next</small>${after.name}</a>` : ""}`,
    source: `${SOURCE}docs/${p.file}`,
  };
  writeFileSync(join(OUT, `${p.slug}.html`), template.replace(/\{\{(\w+)\}\}/g, (_, k) => fill[k]));
});
writeFileSync(join(OUT, "search.json"), JSON.stringify(index));
for (const f of ["site.css", "site.js"]) cpSync(join(HERE, f), join(OUT, f));
cpSync(join(ROOT, "brand/icon.png"), join(OUT, "icon.png"));
const FONTS = join(ROOT, "packages/ui/src/fonts");
for (const f of ["PlusJakartaDisplay-Regular.woff2", "PlusJakartaDisplay-Medium.woff2", "PlusJakartaDisplay-Bold.woff2", "OFL.txt"]) cpSync(join(FONTS, f), join(OUT, "fonts", f));
for (const [from, name] of images) cpSync(from, join(OUT, "images", name));
console.log(`${built.length} pages, ${index.length} sections to search, ${images.size} pictures -> ${relative(process.cwd(), OUT) || "."}`);
