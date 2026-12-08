/* GercekGrowth — progressive enhancement only.
   Every page works with JavaScript disabled; this only adds the mobile menu. */
(function () {
  "use strict";

  /* ---- Mobile navigation ----------------------------------------------- */
  var toggle = document.querySelector(".nav-toggle");
  var nav = document.getElementById("primary-nav");

  function setNav(open) {
    if (!nav || !toggle) return;
    nav.hidden = !open;
    toggle.setAttribute("aria-expanded", open ? "true" : "false");
  }

  function isMobile() { return window.matchMedia("(max-width: 860px)").matches; }

  if (toggle && nav) {
    if (isMobile()) setNav(false);
    toggle.addEventListener("click", function () {
      setNav(nav.hidden);
    });
    document.addEventListener("keydown", function (e) {
      if (e.key === "Escape" && isMobile() && !nav.hidden) { setNav(false); toggle.focus(); }
    });
    window.addEventListener("resize", function () {
      if (!isMobile()) nav.hidden = false; else if (toggle.getAttribute("aria-expanded") !== "true") nav.hidden = true;
    });
  }

  /* ---- Hero video player -------------------------------------------------
     Links to watch pages by default. Here a thumbnail swaps the large cover
     and the cover loads the YouTube player only when it is clicked. */
  var hv = document.querySelector("[data-hero-video]");
  if (hv) {
    var main = hv.querySelector(".hv-main");
    var cover = main.querySelector("img");
    cover.addEventListener("error", function () {
      if (cover.src.indexOf("mqdefault") < 0) cover.src = cover.src.replace(/[a-z0-9]+\.jpg$/, "mqdefault.jpg");
    });
    var stop = function () {
      var f = main.querySelector("iframe");
      if (f) f.remove();
      main.classList.remove("is-playing");
    };
    main.addEventListener("click", function (e) {
      e.preventDefault();
      if (main.classList.contains("is-playing")) return;
      var f = document.createElement("iframe");
      f.src = "https://www.youtube.com/embed/" + main.getAttribute("data-yt") + "?autoplay=1";
      f.title = main.getAttribute("data-title");
      f.allow = "autoplay; encrypted-media; picture-in-picture; web-share";
      f.allowFullscreen = true;
      f.referrerPolicy = "strict-origin-when-cross-origin";
      main.appendChild(f);
      main.classList.add("is-playing");
    });
    Array.prototype.forEach.call(hv.querySelectorAll(".hv-thumb"), function (t) {
      t.addEventListener("click", function (e) {
        e.preventDefault();
        stop();
        ["data-yt", "data-title", "data-tag"].forEach(function (a) { main.setAttribute(a, t.getAttribute(a)); });
        main.href = t.href;
        cover.src = "https://i.ytimg.com/vi/" + t.getAttribute("data-yt") + "/hqdefault.jpg";
        hv.querySelector("[data-hv-title]").textContent = t.getAttribute("data-title");
        hv.querySelector("[data-hv-tag]").textContent = t.getAttribute("data-tag");
        Array.prototype.forEach.call(hv.querySelectorAll(".hv-thumb"), function (x) { x.removeAttribute("aria-current"); });
        t.setAttribute("aria-current", "true");
      });
    });
  }

  /* ---- Footer year ------------------------------------------------------ */
  var y = document.querySelector("[data-year]");
  if (y) y.textContent = String(new Date().getFullYear());
})();
