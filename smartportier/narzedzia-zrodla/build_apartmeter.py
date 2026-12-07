"""
Buduje darmowe narzędzie „Analiza konkurencji” (Apartmeter) jako zwykłą stronę
z prototypu smartportier/prototyp/Narzedzie.dc.html (źródło prawdy).

Użycie (z katalogu smartportier/strona):
    python tools/build_apartmeter.py ../prototyp/Narzedzie.dc.html narzedzia/analiza-konkurencji/index.html

Co robi: wyciąga szablon, style i logikę z pliku .dc, podmienia paletę na kolory strony,
wstawia nagłówek i stopkę strony głównej i uruchamia całość przez assets/dc-shim.js.
"""
import re
import sys

PALETTE = {
    "#0B1B3A": "#0F1115", "#2450F0": "#0F1115", "#44506E": "#5E6470", "#DDE3F0": "#E4E2DC",
    "#E3E8F3": "#ECEAE4", "#9AA6C4": "#A6A39B", "#6B7794": "#7A7F89", "#C5CDE0": "#D3D0C8",
    "#2B3654": "#2A2E36", "#EEF1F8": "#F2F1ED", "#F4F6FC": "#F4F3EF", "#E8EEFF": "#FFF3E0",
    "#EAF1FF": "#FFF6E8", "#1B3FB8": "#2A2E36", "#1B2F66": "#2A2E36", "#F6F8FF": "#FAF9F6",
    "#D6E0FF": "#F7DFB8", "#C9D3EC": "#D8D5CD", "#6F7C9C": "#7A7F89", "#B8C8F5": "#E8CFA5",
    "#C9DAFF": "#F2D3A0", "#93B2FF": "#E9B872", "#5A82F5": "#D9861C", "#E6ECFF": "#FBEBD3",
    "#F1F4FB": "#F4F3EF", "#0E9F8E": "#D9861C", "#0B6B5F": "#8A4F06",
}

HEADER = """<header class="nav solid">
  <div class="wrap">
    <a class="logo" href="../../index.html" aria-label="SmartPortier, strona główna">
      <svg width="34" height="34" viewBox="0 0 48 48" aria-hidden="true"><rect width="48" height="48" rx="13" fill="#F2A33A"/><path d="M10 33a14 14 0 0 1 28 0z" fill="#0F1115"/><rect x="8" y="34.5" width="32" height="4" rx="2" fill="#0F1115"/><path d="M15 28l6-5 4 3 7-7" fill="none" stroke="#F2A33A" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"/><circle cx="24" cy="15" r="2.2" fill="#0F1115"/></svg>
      <span><span>Smart</span><b>Portier</b></span>
    </a>
    <nav class="menu" aria-label="Menu główne">
      <a href="../../index.html#narzedzia">Narzędzia</a>
      <a href="../../index.html#ceny-dynamiczne">Dynamiczne ceny</a>
      <a href="../../index.html#pytania">Pytania</a>
      <a class="btn btn-light" href="../../index.html">Strona główna</a>
    </nav>
    <button class="burger" aria-label="Otwórz menu" aria-expanded="false"><svg width="26" height="26" viewBox="0 0 24 24"><path d="M4 7h16M4 12h16M4 17h16" stroke="currentColor" stroke-width="2" stroke-linecap="round"/></svg></button>
  </div>
</header>"""

FOOTER = """<footer>
  <div class="wrap">
    <a class="logo" href="../../index.html"><span><span>Smart</span><b>Portier</b></span></a>
    <span>Technologia dla hotelarstwa wspierana przez AI · © 2026</span>
    <nav><a href="../../index.html">Polityka prywatności</a><a href="../../index.html">Regulamin</a><a href="../../index.html#newsletter">Kontakt</a></nav>
  </div>
</footer>"""


def recolor(s):
    for a, b in PALETTE.items():
        s = re.sub(re.escape(a), b, s, flags=re.I)
    return s


def main(src, dst):
    t = open(src, encoding="utf-8").read()
    helmet = re.search(r"<helmet>(.*?)</helmet>", t, re.S).group(1)
    style = re.search(r"<style>(.*?)</style>", helmet, re.S).group(1)
    body = re.search(r"</helmet>(.*?)</x-dc>", t, re.S).group(1)
    script = re.search(r'<script type="text/x-dc"[^>]*>(.*?)</script>', t, re.S).group(1)

    body = re.sub(r"<header\b.*?</header>", "", body, count=1, flags=re.S)  # własny nagłówek strony
    body = body.replace('href="Main.dc.html#zapisz"', 'href="../../index.html#newsletter"')
    body = body.replace('href="Main.dc.html"', 'href="../../index.html"')
    body = re.sub(r"<select\b", "<sc-select", body).replace("</select>", "</sc-select>")
    body = recolor(body)
    style = recolor(style).replace("a{color:#0F1115;text-decoration:none}", "a{color:#0F1115;text-decoration:underline;text-underline-offset:3px}")
    script = recolor(script).replace("Main.dc.html", "../../index.html")
    script = script.replace("</script", "<\\/script")

    page = f"""<!doctype html>
<html lang="pl">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Bezpłatna analiza konkurencji · SmartPortier</title>
<meta name="description" content="Porównaj ceny swojego obiektu z konkurentem dzień po dniu. Bezpłatne narzędzie SmartPortier.">
<link rel="icon" href="data:image/svg+xml,%3Csvg%20xmlns%3D%22http%3A//www.w3.org/2000/svg%22%20viewBox%3D%220%200%2048%2048%22%3E%3Crect%20width%3D%2248%22%20height%3D%2248%22%20rx%3D%2213%22%20fill%3D%22%23F2A33A%22/%3E%3Cpath%20d%3D%22M10%2033a14%2014%200%200%201%2028%200z%22%20fill%3D%22%230F1115%22/%3E%3Crect%20x%3D%228%22%20y%3D%2234.5%22%20width%3D%2232%22%20height%3D%224%22%20rx%3D%222%22%20fill%3D%22%230F1115%22/%3E%3Cpath%20d%3D%22M15%2028l6-5%204%203%207-7%22%20fill%3D%22none%22%20stroke%3D%22%23F2A33A%22%20stroke-width%3D%222.6%22%20stroke-linecap%3D%22round%22%20stroke-linejoin%3D%22round%22/%3E%3Ccircle%20cx%3D%2224%22%20cy%3D%2215%22%20r%3D%222.2%22%20fill%3D%22%230F1115%22/%3E%3C/svg%3E">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700;800&display=swap" rel="stylesheet">
<link rel="stylesheet" href="../../assets/style.css">
<style>
{style}
.nav.solid{{position:relative;background:var(--ink)}}
.tool-hero{{background:var(--ink);color:#fff;padding:36px 0 64px}}
.tool-hero .lead{{color:var(--muted-dark)}}
#dc-root h1,#dc-root h2,#dc-root h3{{letter-spacing:-.02em}}
#dc-root button{{font-family:inherit}}
</style>
</head>
<body>
{HEADER}
<section class="tool-hero">
  <div class="wrap">
    <span class="eyebrow"><span class="dot"></span>&nbsp; Bezpłatne narzędzie · wersja demonstracyjna</span>
    <h1 class="h2">Twoje ceny na tle konkurencji.<span class="lt">Dzień po dniu.</span></h1>
    <p class="lead">Porównaj swoje ceny z wybranym konkurentem na cały sezon. Wersja demonstracyjna obejmuje 11 obiektów z Jastarni (Booking.com, sezon 2027).</p>
  </div>
</section>
<div id="dc-root"></div>
<template id="dc-tpl">{body}</template>
{FOOTER}
<script src="../../assets/dc-shim.js"></script>
<script>
{script}
</script>
<script>
DCRun(Component, document.getElementById("dc-root"), document.getElementById("dc-tpl"));
(function () {{
  var b = document.querySelector(".burger"), m = document.querySelector(".menu");
  if (b) b.addEventListener("click", function () {{ m.classList.toggle("open"); }});
}})();
</script>
</body>
</html>
"""
    open(dst, "w", encoding="utf-8").write(page)
    print("zapisano", dst, len(page), "znaków")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
