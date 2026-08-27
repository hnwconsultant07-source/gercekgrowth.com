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

  /* ---- Footer year ------------------------------------------------------ */
  var y = document.querySelector("[data-year]");
  if (y) y.textContent = String(new Date().getFullYear());
})();
