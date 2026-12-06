(function () {
  var $ = function (s, r) { return (r || document).querySelector(s); };
  var esc = function (s) { return String(s).replace(/[&<>"]/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]; }); };
  var ICONS = {
    chart: '<path d="M4 17l5-5 4 3 7-8" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>',
    calendar: '<rect x="4" y="5" width="16" height="15" rx="3" fill="none" stroke="currentColor" stroke-width="2"/><path d="M4 10h16M9 3v4M15 3v4" stroke="currentColor" stroke-width="2" stroke-linecap="round"/>',
    chat: '<path d="M5 6h14v9H10l-4 3v-3H5z" fill="none" stroke="currentColor" stroke-width="2" stroke-linejoin="round"/>',
    doc: '<path d="M7 3h7l4 4v14H7z" fill="none" stroke="currentColor" stroke-width="2" stroke-linejoin="round"/><path d="M10 12h5M10 16h5" stroke="currentColor" stroke-width="2" stroke-linecap="round"/>'
  };
  var icon = function (k) { return '<span class="ico"><svg width="20" height="20" viewBox="0 0 24 24">' + ICONS[k] + '</svg></span>'; };
  var tag = function (st) { return '<span class="tag ' + st + '">' + SP_STATUS[st] + '</span>'; };

  // Obszary: kafle z listą modułów
  var areas = $("#areas");
  if (areas) areas.innerHTML = SP_AREAS.map(function (a) {
    var items = SP_MODULES.filter(function (m) { return m.area === a.id; }).map(function (m) {
      return '<li><span>' + esc(m.name) + '</span>' + (m.status === "soon" ? "" : tag(m.status)) + '</li>';
    }).join("");
    return '<div class="area">' + icon(a.icon) + '<h3>' + esc(a.name) + '</h3><p class="sub">' + esc(a.sub) + '</p><ul>' + items + '</ul></div>';
  }).join("");

  // Narzędzia: siatka modułów z home: true
  var tools = $("#tools");
  if (tools) tools.innerHTML = SP_MODULES.filter(function (m) { return m.home; }).map(function (m) {
    var area = SP_AREAS.filter(function (a) { return a.id === m.area; })[0];
    return '<a class="tool' + (m.featured ? " featured" : "") + '" href="' + esc(m.href) + '">' +
      '<div class="top"><span class="cat">' + esc(area.name) + '</span>' + tag(m.status) + '</div>' +
      '<h3>' + esc(m.name) + '</h3><p>' + esc(m.desc) + '</p><span class="go">' + esc(m.cta) + ' →</span></a>';
  }).join("");

  // Kalendarz maja 2027 (dane przykładowe)
  var cal = $("#cal");
  if (cal) {
    var wd = ["pn", "wt", "śr", "czw", "pt", "sob", "nd"];
    var special = { 1: ["hi", 520], 2: ["hi", 500], 3: ["hi", 480], 12: ["lo gap", 330], 13: ["lo gap", 330],
                    18: ["lo", 340], 27: ["hi", 470], 28: ["hi", 500], 29: ["hi", 520], 30: ["hi", 480] };
    var html = wd.map(function (d) { return '<div class="wd">' + d + '</div>'; }).join("");
    for (var i = 0; i < 5; i++) html += '<div class="cell empty"></div>'; // 1.05.2027 to sobota
    for (var d = 1; d <= 31; d++) {
      var dow = (d + 4) % 7; // 0 = pn
      var base = (dow === 4 || dow === 5) ? 420 : 360;
      var s = special[d] || ["", base];
      html += '<div class="cell ' + s[0] + '"><span class="n">' + d + '</span><b>' + s[1] + '<span class="zl"> zł</span></b></div>';
    }
    cal.innerHTML = html;
  }

  // Profile siły: Łagodny / Zrównoważony / Agresywny
  var P = {
    lagodny:      { max: "± 10%", w: 33,  prog: "10% i 50 zł", lm: "7 dni",  zaok: "10 zł" },
    zrownowazony: { max: "± 20%", w: 66,  prog: "8% i 40 zł",  lm: "10 dni", zaok: "10 zł" },
    agresywny:    { max: "± 30%", w: 100, prog: "5% i 30 zł",  lm: "14 dni", zaok: "5 zł" }
  };
  var seg = $("#profile");
  function setProfile(k) {
    var p = P[k];
    Array.prototype.forEach.call(seg.querySelectorAll("button"), function (b) { b.setAttribute("aria-pressed", b.dataset.p === k ? "true" : "false"); });
    $("#p-max").textContent = p.max; $("#p-bar").style.width = p.w + "%";
    $("#p-prog").textContent = p.prog; $("#p-lm").textContent = p.lm; $("#p-zaok").textContent = p.zaok;
  }
  if (seg) {
    seg.addEventListener("click", function (e) { var b = e.target.closest("button"); if (b) setProfile(b.dataset.p); });
    setProfile("zrownowazony");
  }

  // Menu na telefonie
  var burger = $(".burger"), menu = $(".menu");
  if (burger) burger.addEventListener("click", function () {
    var open = menu.classList.toggle("open"); burger.setAttribute("aria-expanded", open ? "true" : "false");
  });
  if (menu) menu.addEventListener("click", function (e) { if (e.target.tagName === "A") menu.classList.remove("open"); });

  // Newsletter (prototyp: nic nie wysyła)
  var form = $("#news-form");
  if (form) form.addEventListener("submit", function (e) {
    e.preventDefault();
    $("#news-ok").style.display = "block";
  });
})();
