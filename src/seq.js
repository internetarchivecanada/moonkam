// MoonKAM sequence flipbook. Starts paused; Play steps through the frames at the chosen speed.
(function () {
  "use strict";
  var data = document.getElementById("frames");
  if (!data) return;
  var frames = JSON.parse(data.textContent);
  var img = document.getElementById("frame"), info = document.getElementById("frameinfo"),
      link = document.getElementById("framelink"), scrub = document.getElementById("scrub"),
      play = document.getElementById("play"), speed = document.getElementById("speed");
  var i = 0, timer = null, cache = {};

  function preload(k) {
    if (k < 0 || k >= frames.length || cache[k]) return;
    var im = new Image(); im.src = "../img/" + frames[k][0] + ".jpg"; cache[k] = im;
  }
  function show(k) {
    i = (k + frames.length) % frames.length;
    var f = frames[i];
    img.src = "../img/" + f[0] + ".jpg";
    img.alt = "Frame " + (i + 1) + " of " + frames.length + ", " + f[1] + " UTC" + (f[2] ? ", " + (f[2] === "horizon or space" ? f[2] : "near " + f[2]) : "");
    info.textContent = "Frame " + (i + 1) + " of " + frames.length + " · " + f[1] + " UTC" + (f[2] ? " · " + (f[2] === "horizon or space" ? f[2] : "near " + f[2]) : "");
    link.href = "../p/" + f[0] + ".html";
    scrub.value = i + 1;
    for (var j = 1; j <= 4; j++) preload(i + j);
  }
  function stop() {
    clearInterval(timer); timer = null;
    play.textContent = "Play"; info.setAttribute("aria-live", "polite");
  }
  function start() {
    info.setAttribute("aria-live", "off");
    play.textContent = "Pause";
    timer = setInterval(function () {
      if (i === frames.length - 1) { stop(); return; }
      show(i + 1);
    }, 1000 / Number(speed.value));
  }
  play.addEventListener("click", function () {
    if (timer) { stop(); return; }
    if (i === frames.length - 1) show(0);
    start();
  });
  speed.addEventListener("change", function () { if (timer) { stop(); start(); } });
  document.getElementById("back").addEventListener("click", function () { stop(); show(i - 1); });
  document.getElementById("fwd").addEventListener("click", function () { stop(); show(i + 1); });
  scrub.addEventListener("input", function () { stop(); show(Number(scrub.value) - 1); });
  document.addEventListener("keydown", function (e) {
    var t = e.target.tagName;
    if (t === "INPUT" || t === "SELECT" || e.altKey || e.ctrlKey || e.metaKey) return;
    if (e.key === "ArrowLeft") { stop(); show(i - 1); }
    if (e.key === "ArrowRight") { stop(); show(i + 1); }
  });
  for (var j = 0; j < 4; j++) preload(j);
})();
