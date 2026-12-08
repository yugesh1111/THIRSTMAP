// ThirstMap site chrome, shared by every page: header with a way back from anywhere,
// the film in a pop-up YouTube player, the home walkthrough stepper, sections that rise in.
(() => {
  const ROOT = document.currentScript.src.replace(/_site\/site\.js.*$/, "");
  const YT = "2kxL3UleHCs";
  const here = location.href.split("#")[0].split("?")[0];
  const EMBED = new URLSearchParams(location.search).has("embed") && window.parent !== window;

  // ---- inside the home page: no header of its own, report height, film opens in the parent ----
  if (EMBED) {
    document.documentElement.classList.add("tm-embed");
    // the body's own height (the document's would never let the frame shrink); checked on every
    // resize and twice a second as a backstop, posting only when it changes
    let last = 0;
    const send = () => { const h = Math.ceil(document.body.scrollHeight); if (h && h !== last) { last = h; parent.postMessage({ tmHeight: h }, location.origin); } };
    new ResizeObserver(send).observe(document.body); addEventListener("load", send); send(); setInterval(send, 500);
    document.addEventListener("click", (e) => {
      const a = e.target.closest("[data-film], a[href*='film.html'], a[href*='youtu.be/']");
      if (a) { e.preventDefault(); parent.postMessage({ tmFilm: 1 }, location.origin); return; }
      const nav = e.target.closest("a[href]");
      if (nav && !nav.target && !nav.hasAttribute("download") && !nav.getAttribute("href").startsWith("#")) { e.preventDefault(); parent.location.href = nav.href; }
    });
    return;
  }

  // ---- header ----
  const links = [
    ["Home", "", "home"],
    ["Build a task", "#build", "build"],
    ["How it works", "#walkthrough", "walk"],
    ["Results", "#results", "results"],
    ["Explore data", "explore/", "explore"],
    ["Beyond answers", "beyond.html", "beyond"],
    ["Leaderboard", "leaderboard/", "leaderboard"],
    ["Human test", "human/", "human"],
  ];
  const isHome = here === ROOT || here === ROOT + "index.html";
  const hdr = document.createElement("header");
  hdr.className = "tm-header";
  hdr.innerHTML = `<div class="in">
    <a class="tm-brand" href="${ROOT}"><svg viewBox="0 0 32 32" aria-hidden="true"><path d="M16 3C11 11 7 15.5 7 20a9 9 0 0 0 18 0c0-4.5-4-9-9-17z" fill="#9FC2D4"/><path d="M11 21c2-1.5 4 1.5 6 0s3-1 4-.5" stroke="#CDB48A" stroke-width="2" fill="none" stroke-linecap="round"/></svg>ThirstMap</a>
    <nav class="tm-nav" id="tm-nav" aria-label="ThirstMap">
      ${links.map(([label, href, key]) => {
        const url = href.startsWith("#") ? (isHome ? href : ROOT + href) : ROOT + href;
        const cur = (key === "home" && isHome) || (href && !href.startsWith("#") && here.startsWith(ROOT + href.replace(/index\.html$/, "")));
        return `<a href="${url}"${cur ? ' aria-current="page"' : ""}>${label}</a>`;
      }).join("")}
      <a class="gh" href="https://github.com/yugesh1111/THIRSTMAP" aria-label="Code and dataset on GitHub" title="Code and dataset on GitHub"><svg width="20" height="20" viewBox="0 0 16 16" fill="currentColor" aria-hidden="true"><path d="M8 0C3.58 0 0 3.58 0 8c0 3.54 2.29 6.53 5.47 7.59.4.07.55-.17.55-.38 0-.19-.01-.82-.01-1.49-2.01.37-2.53-.49-2.69-.94-.09-.23-.48-.94-.82-1.13-.28-.15-.68-.52-.01-.53.63-.01 1.08.58 1.23.82.72 1.21 1.87.87 2.33.66.07-.52.28-.87.51-1.07-1.78-.2-3.64-.89-3.64-3.95 0-.87.31-1.59.82-2.15-.08-.2-.36-1.02.08-2.12 0 0 .67-.21 2.2.82.64-.18 1.32-.27 2-.27.68 0 1.36.09 2 .27 1.53-1.04 2.2-.82 2.2-.82.44 1.1.16 1.92.08 2.12.51.56.82 1.27.82 2.15 0 3.07-1.87 3.75-3.65 3.95.29.25.54.73.54 1.48 0 1.07-.01 1.93-.01 2.2 0 .21.15.46.55.38A8.013 8.013 0 0016 8c0-4.42-3.58-8-8-8z"/></svg></a>
      <button class="film" type="button" data-film>▶ Watch the film</button>
    </nav></div>`;
  document.body.prepend(hdr);
  // every page but home: a clear button back to the home page, and where you are
  if (!isHome) {
    const page = links.find(([, href]) => href && !href.startsWith("#") && here.startsWith(ROOT + href));
    const name = page ? (page[0] === "Explore data" ? "Explore the dataset" : page[0]) : document.title.replace(/\s*[·:|-]\s*ThirstMap.*$|^ThirstMap[:\s]*/g, "") || "This page";
    const crumb = document.createElement("nav");
    crumb.className = "tm-crumb"; crumb.setAttribute("aria-label", "Breadcrumb");
    crumb.innerHTML = `<a class="home" href="${ROOT}"><svg viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M10 3 5 8l5 5"/></svg>Back to home</a><span aria-hidden="true">/</span><span class="here">${name}</span>`;
    hdr.after(crumb);
  }
  // on a narrow screen the bar scrolls sideways: bring the current page into view without moving the page
  const navEl = hdr.querySelector(".tm-nav"), curA = hdr.querySelector('.tm-nav [aria-current="page"]');
  if (curA && navEl.scrollWidth > navEl.clientWidth + 4) navEl.scrollLeft = Math.max(0, curA.offsetLeft - navEl.clientWidth / 2 + curA.offsetWidth / 2);
  { const seg = location.pathname.split("/").filter(Boolean); const last = seg.pop() || ""; document.documentElement.dataset.page = last.endsWith(".html") ? (last === "index.html" ? seg.pop() || "home" : last.slice(0, -5)) : last || "home"; }

  // ---- film pop-up ----
  const modal = document.createElement("div");
  modal.className = "tm-modal"; modal.setAttribute("role", "dialog"); modal.setAttribute("aria-modal", "true"); modal.setAttribute("aria-label", "ThirstMap film");
  modal.innerHTML = `<div class="tm-box"><div class="tm-player"></div><div class="tm-mbar"><span><b>ThirstMap: can AI trace water through the landscape?</b> 4 min 36 s, narrated and subtitled</span><span class="tm-acts"><a href="https://youtu.be/${YT}" target="_blank" rel="noopener">Open on YouTube</a><button type="button" data-close>Close</button></span></div></div>`;
  document.body.append(modal);
  let lastFocus = null;
  const open = () => {
    lastFocus = document.activeElement;
    modal.querySelector(".tm-player").innerHTML = `<iframe src="https://www.youtube-nocookie.com/embed/${YT}?autoplay=1&rel=0&modestbranding=1&cc_load_policy=0&iv_load_policy=3" title="ThirstMap film" allow="autoplay; encrypted-media; picture-in-picture; fullscreen" allowfullscreen></iframe>`;
    modal.classList.add("open"); document.documentElement.style.overflow = "hidden";
    modal.querySelector("[data-close]").focus();
  };
  const close = () => {
    modal.classList.remove("open"); document.documentElement.style.overflow = "";
    setTimeout(() => { modal.querySelector(".tm-player").innerHTML = ""; }, 250);
    lastFocus?.focus?.();
  };
  modal.addEventListener("click", (e) => { if (e.target === modal || e.target.closest("[data-close]")) close(); });
  addEventListener("keydown", (e) => { if (e.key === "Escape" && modal.classList.contains("open")) close(); });
  // every film link on every page opens the pop-up
  document.addEventListener("click", (e) => {
    const a = e.target.closest("[data-film], a[href*='film.html'], a[href*='youtu.be/'], a[href*='youtube.com/watch']");
    if (!a || a.closest(".tm-modal") || e.metaKey || e.ctrlKey) return;
    e.preventDefault(); open();
  });
  if (location.hash === "#film") open();
  // the task builder embedded in the home page: size it to its content, open the film here
  addEventListener("message", (e) => {
    if (e.origin !== location.origin) return;
    const f = document.querySelector(".tm-frame");
    if (e.data?.tmHeight && f) f.style.height = e.data.tmHeight + "px";
    if (e.data?.tmFilm) open();
  });

  // ---- home walkthrough stepper ----
  const walk = document.getElementById("walkthrough");
  if (walk) {
    const steps = [...walk.querySelectorAll(".tm-steps button")], img = walk.querySelector(".tm-gif img");
    const cap = walk.querySelector(".tm-cap"), prev = walk.querySelector("[data-prev]"), next = walk.querySelector("[data-next]");
    let cur = 0;
    const show = (i) => {
      cur = i; const b = steps[i];
      steps.forEach((s, k) => { s.setAttribute("aria-selected", k === i); s.tabIndex = k === i ? 0 : -1; });
      img.classList.add("loading"); const src = ROOT + "gifs/" + b.dataset.gif;
      const pre = new Image(); pre.onload = () => { img.src = src; img.alt = b.dataset.alt; img.classList.remove("loading"); }; pre.src = src;
      cap.innerHTML = `<h3>${b.querySelector(".t").textContent}</h3><p>${b.dataset.text}</p>${b.dataset.link ? `<div class="go"><a class="tm-btn" href="${b.dataset.link.startsWith("http") ? b.dataset.link : ROOT + b.dataset.link}">${b.dataset.linktext}</a></div>` : ""}`;
      cap.classList.remove("tm-fade"); void cap.offsetWidth; cap.classList.add("tm-fade");
      prev.disabled = i === 0; next.disabled = i === steps.length - 1;
      if (steps[i + 1]) { const n = new Image(); n.src = ROOT + "gifs/" + steps[i + 1].dataset.gif; }
    };
    steps.forEach((b, i) => {
      b.onclick = () => show(i);
      b.onkeydown = (e) => { if (e.key === "ArrowDown" || e.key === "ArrowRight") { e.preventDefault(); steps[Math.min(i + 1, steps.length - 1)].focus(); show(Math.min(i + 1, steps.length - 1)); } if (e.key === "ArrowUp" || e.key === "ArrowLeft") { e.preventDefault(); steps[Math.max(i - 1, 0)].focus(); show(Math.max(i - 1, 0)); } };
    });
    prev.onclick = () => cur > 0 && show(cur - 1);
    next.onclick = () => cur < steps.length - 1 && show(cur + 1);
    show(0);
  }

  // ---- sections rise in as you reach them (home and long pages) ----
  if (!matchMedia("(prefers-reduced-motion: reduce)").matches && "IntersectionObserver" in window) {
    const io = new IntersectionObserver((es) => es.forEach((e) => { if (e.isIntersecting) { e.target.classList.add("seen"); io.unobserve(e.target); } }), { threshold: 0.06 });
    document.querySelectorAll("body > section, main > section, body > main > h2, .tm-walk").forEach((s, i) => {
      if (s.getBoundingClientRect().top > innerHeight * 0.9) { s.classList.add("tm-rise"); io.observe(s); }
    });
  }
})();
