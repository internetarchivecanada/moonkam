// MoonKAM Photo Explorer: filterable photo grid. Data: data/photos.json (built by tools/build.py).
(function () {
  "use strict";
  var PAGE = 120;
  var form = document.getElementById("filters");
  var grid = document.getElementById("grid");
  var count = document.getElementById("count");
  var more = document.getElementById("more");
  var all = [], shown = 0, list = [];

  function months(day) {
    var d = new Date(day + "T00:00:00Z");
    return d.toLocaleDateString("en-GB", { day: "numeric", month: "short", timeZone: "UTC" });
  }

  function readState() {
    var p = new URLSearchParams(location.search);
    ["day", "craft", "cam", "view", "feat", "group", "sort"].forEach(function (k) {
      if (p.has(k) && form.elements[k]) form.elements[k].value = p.get(k);
    });
  }

  function writeState() {
    var p = new URLSearchParams();
    ["day", "craft", "cam", "view", "feat", "group", "sort"].forEach(function (k) {
      var v = form.elements[k].value;
      if (v && !(k === "sort" && v === "asc")) p.set(k, v);
    });
    var q = p.toString();
    history.replaceState(null, "", q ? "?" + q : location.pathname);
  }

  function apply() {
    var f = form.elements;
    var day = f.day.value, craft = f.craft.value, cam = f.cam.value, view = f.view.value,
        feat = f.feat.value.trim().toLowerCase(), group = f.group.value, sort = f.sort.value;
    list = all.filter(function (r) {
      if (day && r[2] !== day) return false;
      if (craft && r[3] !== craft) return false;
      if (cam && r[4] !== cam) return false;
      if (view === "surface" && r[5] !== 1) return false;
      if (view === "horizon" && r[5] !== 0) return false;
      if (feat && r[6].toLowerCase().indexOf(feat) === -1) return false;
      if (group === "1" && r[7] !== 1) return false;
      if (group === "12" && r[7] > 2) return false;
      return true;
    });
    if (sort === "desc") list = list.slice().reverse();
    grid.innerHTML = "";
    shown = 0;
    count.textContent = list.length.toLocaleString("en-US") + (list.length === 1 ? " photo" : " photos");
    render();
    writeState();
    remember();
  }

  // Let photo pages step through these results with Earlier/Later and the arrow keys.
  function remember() {
    try {
      sessionStorage.setItem("mkList", JSON.stringify({ q: location.search, ids: list.map(function (r) { return r[0]; }) }));
    } catch (e) { /* storage unavailable: photo pages fall back to time order */ }
  }

  function render() {
    var frag = document.createDocumentFragment();
    var end = Math.min(shown + PAGE, list.length);
    for (var i = shown; i < end; i++) {
      var r = list[i];
      var li = document.createElement("li");
      li.id = "p-" + r[0];
      var a = document.createElement("a");
      a.href = "p/" + r[0] + ".html";
      var img = document.createElement("img");
      img.src = "th/" + r[0] + ".jpg";
      img.width = 360; img.height = 243;
      img.loading = "lazy"; img.decoding = "async";
      img.alt = r[8];
      var cap = document.createElement("span");
      cap.className = "cap";
      cap.textContent = months(r[2]) + " " + r[1].slice(0, 5) + " · " + (r[3] === "A" ? "Ebb" : "Flow") +
        (r[4] ? " " + r[4] : "") + (r[6] ? " · " + r[6] : "");
      a.appendChild(img); a.appendChild(cap); li.appendChild(a); frag.appendChild(li);
    }
    grid.appendChild(frag);
    shown = end;
    more.hidden = shown >= list.length;
    more.textContent = "Show more (" + (list.length - shown).toLocaleString("en-US") + " left)";
  }

  function jumpToHash() {
    var id = location.hash.slice(1);
    if (!id) return;
    var idx = list.findIndex(function (r) { return "p-" + r[0] === id; });
    while (idx >= shown && shown < list.length) render();
    var el = document.getElementById(id);
    if (el) { el.scrollIntoView({ block: "center" }); el.querySelector("a").focus({ preventScroll: true }); }
  }

  fetch("data/photos.json").then(function (r) { return r.json(); }).then(function (d) {
    all = d.rows;
    var names = {};
    all.forEach(function (r) { if (r[6]) names[r[6]] = (names[r[6]] || 0) + 1; });
    var dl = document.getElementById("feats");
    Object.keys(names).sort().forEach(function (n) {
      var o = document.createElement("option"); o.value = n; dl.appendChild(o);
    });
    readState();
    apply();
    jumpToHash();
  }).catch(function () {
    count.textContent = "Could not load the photo list. Try reloading the page.";
  });

  // Filters start folded on narrow screens.
  var box = document.getElementById("filterbox");
  if (box && window.matchMedia && window.matchMedia("(max-width: 700px)").matches && !location.search) box.open = false;

  var t;
  form.addEventListener("input", function () { clearTimeout(t); t = setTimeout(apply, 150); });
  form.addEventListener("submit", function (e) { e.preventDefault(); apply(); });
  form.addEventListener("reset", function () { setTimeout(apply, 0); });
  more.addEventListener("click", function () {
    var first = shown;
    render();
    var a = grid.children[first] && grid.children[first].querySelector("a");
    if (a) a.focus();
  });
})();
