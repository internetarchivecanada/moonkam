// MoonKAM map: every photo centre as a dot on an equirectangular Moon map. Zoom, pan, select a spot.
(function () {
  "use strict";
  var canvas = document.getElementById("moonmap");
  if (!canvas) return;
  var ctx = canvas.getContext("2d");
  var form = document.getElementById("mapfilters");
  var picked = document.getElementById("picked");
  var countEl = document.getElementById("mapcount");
  var WW = 1440, WH = 720;               // world units: 4 per degree
  var moon = new Image();
  var all = [], pts = [];
  var s = 1, ox = 0, oy = 0, dpr = 1, cw = 0, ch = 0;
  var sel = null, focused = false;
  var COLORS = { A: "#f2b84b", B: "#6fd3ff" };

  function worldX(lon) { return (lon + 180) / 360 * WW; }
  function worldY(lat) { return (90 - lat) / 180 * WH; }
  function toLonLat(x, y) { return [x / WW * 360 - 180, 90 - y / WH * 180]; }
  function fmt(lon, lat) {
    return Math.abs(lat).toFixed(2) + "° " + (lat >= 0 ? "N" : "S") + ", " + Math.abs(lon).toFixed(2) + "° " + (lon >= 0 ? "E" : "W");
  }

  function size() {
    dpr = window.devicePixelRatio || 1;
    cw = canvas.clientWidth; ch = Math.round(cw / 2);
    canvas.style.height = ch + "px";
    canvas.width = Math.round(cw * dpr); canvas.height = Math.round(ch * dpr);
    if (s < cw / WW) s = cw / WW;
    clamp(); draw();
  }
  function reset() { s = cw / WW; ox = 0; oy = 0; draw(); }
  function clamp() {
    var minS = cw / WW;
    if (s < minS) s = minS;
    if (s > minS * 24) s = minS * 24;
    ox = Math.min(0, Math.max(cw - WW * s, ox));
    oy = Math.min(0, Math.max(ch - WH * s, oy));
  }
  function zoomAt(f, sx, sy) {
    var wx = (sx - ox) / s, wy = (sy - oy) / s;
    s *= f; clamp();
    ox = sx - wx * s; oy = sy - wy * s; clamp(); draw();
  }

  function filtered() {
    var f = form.elements, craft = f.craft.value, day = f.day.value, view = f.view.value;
    return all.filter(function (r) {
      if (r[9] === null) return false;
      if (craft && r[3] !== craft) return false;
      if (day && r[2] !== day) return false;
      if (view === "surface" && r[5] !== 1) return false;
      if (view === "horizon" && r[5] !== 0) return false;
      return true;
    });
  }

  function draw() {
    if (!cw) return;
    ctx.setTransform(1, 0, 0, 1, 0, 0);
    ctx.fillStyle = "#000"; ctx.fillRect(0, 0, canvas.width, canvas.height);
    ctx.setTransform(dpr * s, 0, 0, dpr * s, dpr * ox, dpr * oy);
    if (moon.complete && moon.naturalWidth) ctx.drawImage(moon, 0, 0, WW, WH);
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    var r = Math.max(1.6, Math.min(4, 1.6 + Math.log2(s / (cw / WW)) * 0.6));
    for (var i = 0; i < pts.length; i++) {
      var p = pts[i], x = worldX(p[9]) * s + ox, y = worldY(p[10]) * s + oy;
      if (x < -5 || y < -5 || x > cw + 5 || y > ch + 5) continue;
      ctx.fillStyle = COLORS[p[3]];
      ctx.beginPath(); ctx.arc(x, y, r, 0, 6.2832); ctx.fill();
    }
    if (sel) {
      ctx.strokeStyle = "#fff"; ctx.lineWidth = 2;
      ctx.beginPath(); ctx.arc(worldX(sel[0]) * s + ox, worldY(sel[1]) * s + oy, 14, 0, 6.2832); ctx.stroke();
    }
    if (focused) {
      ctx.strokeStyle = "#fff"; ctx.lineWidth = 1.5;
      ctx.beginPath(); ctx.moveTo(cw / 2 - 10, ch / 2); ctx.lineTo(cw / 2 + 10, ch / 2);
      ctx.moveTo(cw / 2, ch / 2 - 10); ctx.lineTo(cw / 2, ch / 2 + 10); ctx.stroke();
    }
  }

  function pick(sx, sy) {
    var hits = [];
    for (var i = 0; i < pts.length; i++) {
      var p = pts[i], dx = worldX(p[9]) * s + ox - sx, dy = worldY(p[10]) * s + oy - sy;
      if (dx * dx + dy * dy <= 14 * 14) hits.push(p);
    }
    var ll = toLonLat((sx - ox) / s, (sy - oy) / s);
    sel = ll; draw();
    picked.hidden = false;
    picked.innerHTML = "";
    var h = document.createElement("h2");
    var names = {};
    hits.forEach(function (p) { if (p[6]) names[p[6]] = (names[p[6]] || 0) + 1; });
    var top = Object.keys(names).sort(function (a, b) { return names[b] - names[a]; })[0];
    h.textContent = hits.length ? hits.length + (hits.length === 1 ? " photo" : " photos") + " near " + fmt(ll[0], ll[1]) + (top ? ", around " + top : "")
                                : "No photos at " + fmt(ll[0], ll[1]) + ". Try zooming out or picking a spot with dots.";
    picked.appendChild(h);
    if (!hits.length) return;
    hits.sort(function (a, b) { return (a[2] + a[1]) < (b[2] + b[1]) ? -1 : 1; });
    var ol = document.createElement("ol"); ol.className = "grid";
    hits.slice(0, 60).forEach(function (p) {
      var li = document.createElement("li"), a = document.createElement("a"), im = document.createElement("img"), cap = document.createElement("span");
      a.href = "p/" + p[0] + ".html";
      im.src = "th/" + p[0] + ".jpg"; im.width = 360; im.height = 243; im.loading = "lazy"; im.alt = p[8];
      cap.className = "cap";
      cap.textContent = new Date(p[2] + "T00:00:00Z").toLocaleDateString("en-GB", { day: "numeric", month: "short", timeZone: "UTC" }) +
        " " + p[1].slice(0, 5) + " · " + (p[3] === "A" ? "Ebb" : "Flow") + (p[4] ? " " + p[4] : "") + (p[6] ? " · " + p[6] : "");
      a.appendChild(im); a.appendChild(cap); li.appendChild(a); ol.appendChild(li);
    });
    picked.appendChild(ol);
    if (hits.length > 60 || top) {
      var more = document.createElement("p");
      if (hits.length > 60) more.appendChild(document.createTextNode("Showing 60 of " + hits.length + ". "));
      if (top) {
        var a2 = document.createElement("a");
        a2.href = "index.html?feat=" + encodeURIComponent(top);
        a2.textContent = "All photos near " + top + " in the grid";
        more.appendChild(a2);
      }
      picked.appendChild(more);
    }
  }

  function refresh() {
    pts = filtered();
    countEl.textContent = pts.length.toLocaleString("en-US") + " photos on the map";
    draw();
  }

  // pointer: drag to pan, click to pick
  var down = null, moved = false, pinch = null;
  canvas.addEventListener("pointerdown", function (e) {
    down = { x: e.clientX, y: e.clientY, ox: ox, oy: oy }; moved = false;
    canvas.setPointerCapture(e.pointerId);
  });
  canvas.addEventListener("pointermove", function (e) {
    if (!down) return;
    var dx = e.clientX - down.x, dy = e.clientY - down.y;
    if (Math.abs(dx) + Math.abs(dy) > 4) moved = true;
    if (moved) { ox = down.ox + dx; oy = down.oy + dy; clamp(); draw(); }
  });
  canvas.addEventListener("pointerup", function (e) {
    if (down && !moved) {
      var b = canvas.getBoundingClientRect();
      pick(e.clientX - b.left, e.clientY - b.top);
    }
    down = null;
  });
  canvas.addEventListener("wheel", function (e) {
    if (!e.ctrlKey && !e.metaKey) return;  // plain scrolling scrolls the page; Ctrl/⌘ + scroll or a trackpad pinch zooms
    e.preventDefault();
    var b = canvas.getBoundingClientRect();
    zoomAt(e.deltaY < 0 ? 1.25 : 0.8, e.clientX - b.left, e.clientY - b.top);
  }, { passive: false });
  canvas.addEventListener("touchmove", function (e) {
    if (e.touches.length !== 2) { pinch = null; return; }
    e.preventDefault();
    var t0 = e.touches[0], t1 = e.touches[1];
    var d = Math.hypot(t0.clientX - t1.clientX, t0.clientY - t1.clientY);
    var b = canvas.getBoundingClientRect();
    var cx = (t0.clientX + t1.clientX) / 2 - b.left, cy = (t0.clientY + t1.clientY) / 2 - b.top;
    if (pinch) zoomAt(d / pinch, cx, cy);
    pinch = d; down = null;
  }, { passive: false });
  canvas.addEventListener("touchend", function () { pinch = null; });

  // keyboard
  canvas.addEventListener("focus", function () { focused = true; draw(); });
  canvas.addEventListener("blur", function () { focused = false; draw(); });
  canvas.addEventListener("keydown", function (e) {
    var step = 60, used = true;
    if (e.key === "ArrowLeft") ox += step;
    else if (e.key === "ArrowRight") ox -= step;
    else if (e.key === "ArrowUp") oy += step;
    else if (e.key === "ArrowDown") oy -= step;
    else if (e.key === "+" || e.key === "=") { zoomAt(1.4, cw / 2, ch / 2); }
    else if (e.key === "-" || e.key === "_") { zoomAt(1 / 1.4, cw / 2, ch / 2); }
    else if (e.key === "Enter" || e.key === " ") { pick(cw / 2, ch / 2); }
    else used = false;
    if (used) { e.preventDefault(); clamp(); draw(); }
  });
  document.getElementById("zin").addEventListener("click", function () { zoomAt(1.5, cw / 2, ch / 2); });
  document.getElementById("zout").addEventListener("click", function () { zoomAt(1 / 1.5, cw / 2, ch / 2); });
  document.getElementById("zreset").addEventListener("click", reset);
  form.addEventListener("change", refresh);
  window.addEventListener("resize", size);

  moon.onload = draw;
  moon.src = "assets/moon.jpg";
  fetch("data/photos.json").then(function (r) { return r.json(); }).then(function (d) {
    all = d.rows; size(); reset(); refresh();
  }).catch(function () { countEl.textContent = "Could not load the photo list. Try reloading the page."; });
})();
