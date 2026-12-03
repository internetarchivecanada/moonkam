// MoonKAM photo page: step through the visitor's filtered results, arrow keys, swipe, full screen.
(function () {
  "use strict";
  var main = document.querySelector("main[data-id]");
  if (!main) return;
  var id = main.getAttribute("data-id");
  var prev = document.getElementById("prev"), next = document.getElementById("next"), ctx = document.getElementById("ctx");

  var saved = null;
  try { saved = JSON.parse(sessionStorage.getItem("mkList") || "null"); } catch (e) { saved = null; }
  if (saved && saved.ids && saved.ids.length) {
    var k = saved.ids.indexOf(id);
    if (k !== -1) {
      var setLink = function (el, target, text, rel) {
        var a = document.createElement("a");
        a.id = el.id; a.rel = rel; a.textContent = text;
        a.href = target + ".html";
        el.replaceWith(a);
        return a;
      };
      var p = k > 0 ? saved.ids[k - 1] : null, n = k < saved.ids.length - 1 ? saved.ids[k + 1] : null;
      if (p) prev = setLink(prev, p, "← Previous", "prev");
      else { var s1 = document.createElement("span"); s1.id = "prev"; prev.replaceWith(s1); prev = s1; }
      if (n) next = setLink(next, n, "Next →", "next");
      else { var s2 = document.createElement("span"); s2.id = "next"; next.replaceWith(s2); next = s2; }
      ctx.textContent = "Photo " + (k + 1).toLocaleString("en-US") + " of " + saved.ids.length.toLocaleString("en-US") + " in your results";
      ctx.href = "../index.html" + (saved.q || "") + "#p-" + id;
    }
  }

  function go(el) { if (el && el.tagName === "A") location.href = el.href; }
  document.addEventListener("keydown", function (e) {
    if (e.altKey || e.ctrlKey || e.metaKey || e.shiftKey) return;
    var t = e.target.tagName;
    if (t === "INPUT" || t === "SELECT" || t === "TEXTAREA") return;
    if (e.key === "ArrowLeft") go(document.getElementById("prev"));
    if (e.key === "ArrowRight") go(document.getElementById("next"));
  });

  var fig = document.getElementById("figure"), x0 = null;
  fig.addEventListener("touchstart", function (e) { x0 = e.touches[0].clientX; }, { passive: true });
  fig.addEventListener("touchend", function (e) {
    if (x0 === null) return;
    var dx = e.changedTouches[0].clientX - x0; x0 = null;
    if (Math.abs(dx) > 60) go(document.getElementById(dx > 0 ? "prev" : "next"));
  });

  var fs = document.getElementById("fs");
  if (fig.requestFullscreen) {
    fs.hidden = false;
    fs.addEventListener("click", function () { fig.requestFullscreen().catch(function () {}); });
  }
  if (window.matchMedia && window.matchMedia("(hover: none)").matches) {
    document.getElementById("hint").textContent = "Swipe the photo to step through photos.";
  }
})();
