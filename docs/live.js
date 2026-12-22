/* YT Grab on its own page: every picture, file and section can be grabbed. The files are real and made from this very page. */
(() => {
  const en = document.documentElement.lang === "en";
  const T = en
    ? { tab: "Queue", get: "Grab", sec: s => `Grab the section “${s}”`, none: "Nothing yet. Press an orange arrow by any heading or picture: it comes down here as a real file.", wait: "in the queue", of: "of", done: "done", save: "Save", all: n => `Done: ${n}`, now: (a, b) => `Grabbing ${a} of ${b}`, kb: "KB", mb: "MB", fail: "could not grab it" }
    : { tab: "Черга", get: "Скачати", sec: s => `Скачати розділ «${s}»`, none: "Поки порожньо. Тисни помаранчеву стрілку біля заголовка чи картинки: сюди прийде справжній файл.", wait: "у черзі", of: "з", done: "готово", save: "Зберегти", all: n => `Готово: ${n}`, now: (a, b) => `Качаю ${a} з ${b}`, kb: "КБ", mb: "МБ", fail: "не вдалося скачати" };
  const arrow = '<svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 4v11M7 11l5 5 5-5M5 20h14"/></svg>';
  const calm = matchMedia("(prefers-reduced-motion: reduce)"), jobs = [];
  const box = document.createElement("div"); box.className = "gl";
  box.innerHTML = `<div class="gl-box" id="gl-box" hidden><ul></ul><p class="gl-none">${T.none}</p></div><button type="button" class="gl-tab" aria-expanded="false" aria-controls="gl-box"><svg viewBox="0 0 40 40" aria-hidden="true"><circle class="tr" cx="20" cy="20" r="17"/><circle class="pr" cx="20" cy="20" r="17" pathLength="100" stroke-dasharray="0 100" transform="rotate(-90 20 20)"/><path d="M20 12v12M15 20l5 5 5-5" fill="none" stroke="#ff6b4a" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"/></svg><span aria-live="polite">${T.tab}</span></button>`;
  document.body.append(box);
  const panel = box.firstChild, list = box.querySelector("ul"), none = box.querySelector(".gl-none"), tab = box.lastChild, ring = box.querySelector(".pr"), word = tab.querySelector("span");
  const toggle = on => { panel.hidden = !on; tab.setAttribute("aria-expanded", String(on)); };
  tab.addEventListener("click", () => toggle(panel.hidden));
  addEventListener("keydown", e => { if (e.key === "Escape" && !panel.hidden) { toggle(false); tab.focus({ preventScroll: true }); } });
  const size = n => n > 1e6 ? `${(n / 1048576).toFixed(1).replace(".", en ? "." : ",")} ${T.mb}` : `${Math.max(1, Math.round(n / 1024))} ${T.kb}`;

  // ---- what can be grabbed ----
  const slug = s => s.trim().replace(/[\\/:*?"<>|]+/g, "").replace(/\s+/g, " ").slice(0, 60);
  const md = sec => {
    const out = []; const skip = ".gl-get, script, style, svg, .win, .tabs, .btn, .emoji";
    const walk = n => { for (const c of n.children) { if (c.matches(skip) || c.hidden) continue; const t = clean(c); if (c.matches("h2")) out.push("# " + t); else if (c.matches("h3, summary")) out.push("## " + t); else if (c.matches("pre")) out.push("```\n" + c.textContent + "\n```"); else if (c.matches("li")) out.push("- " + t); else if (c.matches("p, .fh")) out.push(t); else walk(c); } };
    walk(sec); return out.filter(Boolean).join("\n\n") + "\n";
  };
  const clean = e => { const c = e.cloneNode(true); c.querySelectorAll(".gl-get").forEach(x => x.remove()); return c.textContent.replace(/\s+/g, " ").trim(); };
  const button = (host, cls, label, make, text) => { const b = document.createElement("button"); b.type = "button"; b.className = "gl-get " + cls; b.innerHTML = arrow + (text ? `<span>${T.get}</span>` : ""); b.setAttribute("aria-label", label); b.addEventListener("click", e => { e.stopPropagation(); grab(make(), b); }); host.append(b); };
  document.querySelectorAll("main section").forEach(sec => { const h = sec.querySelector("h2"); if (!h) return; const name = clean(h); button(h, "gl-h", T.sec(name), () => ({ name: slug(name) + ".md", tag: "MD", blob: new Blob([md(sec)], { type: "text/markdown" }) })); });
  const frame = document.querySelector(".frame"), shot = document.getElementById("shot");
  if (frame && shot) { frame.classList.add("gl-host"); button(frame, "", `${T.get}: ${shot.alt}`, () => ({ name: shot.src.split("/").pop(), url: shot.src, img: shot.src }), true); }
  document.querySelectorAll(".file").forEach(f => { const n = f.querySelector(".fh b")?.textContent.trim() || "file.txt", p = f.querySelector("pre"); f.classList.add("gl-host"); button(f, "small", `${T.get}: ${n}`, () => ({ name: n, tag: n.split(".").pop().toUpperCase(), blob: new Blob([p.textContent + "\n"], { type: "text/plain" }) }), true); });

  // ---- the queue: one at a time, with honest sizes ----
  function grab(j, from) {
    const li = document.createElement("li"); li.innerHTML = `<span class="gl-th"></span><b></b><small>${T.wait}</small><span class="gl-line"><i></i></span>`;
    li.querySelector("b").textContent = j.name; const th = li.firstChild; if (j.img) th.style.backgroundImage = `url("${j.img}")`; else th.textContent = j.tag;
    Object.assign(j, { li, note: li.querySelector("small"), bar: li.querySelector("i"), p: 0, state: "wait" }); jobs.push(j); list.prepend(li); none.hidden = true;
    fly(j, from); if (innerWidth > 640) toggle(true); state(); next();
  }
  function fly(j, from) {
    if (calm.matches) return; const src = j.img ? shot : from, a = src.getBoundingClientRect(), b = tab.getBoundingClientRect(), f = document.createElement("div");
    f.className = "gl-fly"; f.style.width = a.width + "px"; f.style.height = a.height + "px"; if (j.img) f.style.backgroundImage = `url("${j.img}")`; document.body.append(f);
    const x = b.left + 28 - a.width / 2, y = b.top + 27 - a.height / 2, k = 30 / a.width;
    f.animate([{ transform: `translate(${a.left}px, ${a.top}px)`, opacity: .95 }, { transform: `translate(${(a.left + x) / 2}px, ${Math.min(a.top, y) - 40}px) scale(${(1 + k) / 2.4})`, opacity: .95, offset: .55 }, { transform: `translate(${x}px, ${y}px) scale(${k})`, opacity: .3 }], { duration: 620, easing: "cubic-bezier(.4,0,.25,1)" }).onfinish = () => { f.remove(); tab.classList.remove("hit"); void tab.offsetWidth; tab.classList.add("hit"); };
  }
  function state() {
    const n = jobs.length, ok = jobs.filter(j => j.state === "ok" || j.state === "bad").length, cur = jobs.find(j => j.state === "run"), sum = jobs.reduce((s, j) => s + j.p, 0) / Math.max(1, n);
    ring.setAttribute("stroke-dasharray", `${(sum * 100).toFixed(1)} 100`); box.classList.toggle("done", n > 0 && ok === n);
    const t = !n ? T.tab : ok === n ? T.all(ok) : T.now(Math.min(n, ok + 1), n); if (word.textContent !== t) word.textContent = t; return cur;
  }
  async function next() {
    if (jobs.some(j => j.state === "run")) return; const j = jobs.find(x => x.state === "wait"); if (!j) return state(); j.state = "run"; state();
    try {
      if (!j.blob) j.blob = await fetch(j.url).then(r => r.ok ? r.blob() : Promise.reject(new Error(r.status)));
      const total = j.blob.size, ms = calm.matches ? 0 : 700 + Math.min(1300, total / 700), t0 = performance.now();
      await new Promise(ok => { const id = setInterval(() => { j.p = ms ? Math.min(1, (performance.now() - t0) / ms) : 1; j.bar.style.transform = `scaleX(${j.p})`; j.note.textContent = `${size(total * j.p)} ${T.of} ${size(total)}`; state(); if (j.p >= 1) { clearInterval(id); ok(); } }, 50); });
      j.state = "ok"; j.li.classList.add("ok"); j.note.textContent = `${size(total)}, ${T.done}`;
      const a = document.createElement("a"); a.href = URL.createObjectURL(j.blob); a.download = j.name; a.textContent = T.save; a.setAttribute("aria-label", `${T.save}: ${j.name}`); j.li.append(a);
    } catch { j.state = "bad"; j.p = 1; j.li.classList.add("ok"); j.note.textContent = T.fail; }
    state(); next();
  }
  // A link pasted anywhere goes straight into the app window, like the real clipboard watcher does.
  addEventListener("paste", e => { if (/^(INPUT|TEXTAREA)$/.test(e.target.tagName)) return; const s = e.clipboardData?.getData("text")?.trim(), f = document.getElementById("url"); if (!f || !/^https?:\/\/\S+$/.test(s || "")) return; f.value = s; f.dispatchEvent(new Event("input", { bubbles: true })); f.closest(".win").scrollIntoView({ block: "center" }); f.focus({ preventScroll: true }); });
})();
