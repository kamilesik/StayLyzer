/*
  Rejestr modułów SmartPortier.
  Nowe narzędzie = nowy wpis w MODULES. Strona główna sama dopisze je
  do kafla obszaru i (gdy home: true) do siatki "Narzędzia".
  status: "live" (dostępne), "build" (w testach), "soon" (wkrótce)
*/
window.SP_AREAS = [
  { id: "ceny",       name: "Ceny",       sub: "Więcej przychodu z każdej nocy.",     icon: "chart" },
  { id: "rezerwacje", name: "Rezerwacje", sub: "Wszystkie kanały w jednym kalendarzu.", icon: "calendar" },
  { id: "goscie",     name: "Goście",     sub: "Odpowiedzi i wiadomości bez pisania.",  icon: "chat" },
  { id: "biuro",      name: "Biuro",      sub: "Faktury i raporty same się robią.",    icon: "doc" }
];

window.SP_MODULES = [
  { id: "analiza-konkurencji", area: "ceny", name: "Analiza konkurencji", status: "live", home: true, featured: true,
    desc: "Ceny Twojego obiektu dzień po dniu, wolne apartamenty i minimalny pobyt. Na życzenie porównanie z okolicą i propozycja ceny.",
    href: "analiza/", cta: "Bezpłatna analiza obiektu" },
  { id: "dynamiczne-ceny", area: "ceny", name: "Dynamiczne ceny", status: "build", home: true,
    desc: "Propozycja ceny na każdą noc z uzasadnieniem. Ty zatwierdzasz jednym kliknięciem.",
    href: "narzedzia/dynamiczne-ceny/", cta: "Wypróbuj wersję testową" },
  { id: "monitoring", area: "ceny", name: "Monitoring rynku", status: "build", home: true,
    desc: "Zmiany cen konkurencji i tempo, w jakim znikają wolne terminy w okolicy. Codzienny pomiar wybranych obiektów.",
    href: "monitoring/", cta: "Otwórz monitoring" },
  { id: "kalendarz", area: "rezerwacje", name: "Kalendarz na Twoją stronę", status: "soon", home: true,
    desc: "Rezerwacje bezpośrednie bez prowizji, zsynchronizowane z Booking.com i Airbnb.",
    href: "#newsletter", cta: "Powiadom mnie" },
  { id: "kanaly", area: "rezerwacje", name: "Synchronizacja portali", status: "soon",
    desc: "Booking.com, Airbnb i strona widzą te same wolne terminy i ceny.", href: "#newsletter", cta: "Powiadom mnie" },
  { id: "wiadomosci", area: "goscie", name: "Wiadomości do gości (AI)", status: "soon", home: true,
    desc: "Dojazd, zameldowanie, prośba o opinię. Wysyłane same, we właściwym momencie.",
    href: "#newsletter", cta: "Powiadom mnie" },
  { id: "odpowiedzi", area: "goscie", name: "Odpowiedzi na e-maile (AI)", status: "soon",
    desc: "AI przygotowuje odpowiedź na pytanie o dostępność i cenę. Ty tylko klikasz „wyślij”.", href: "#newsletter", cta: "Powiadom mnie" },
  { id: "opinie", area: "goscie", name: "Opinie gości", status: "soon",
    desc: "Prośby o opinie i gotowe odpowiedzi na recenzje.", href: "#newsletter", cta: "Powiadom mnie" },
  { id: "faktury", area: "biuro", name: "Faktury i KSeF", status: "soon", home: true,
    desc: "Faktura po pobycie jednym kliknięciem, wysyłana do KSeF.",
    href: "#newsletter", cta: "Powiadom mnie" },
  { id: "oplata", area: "biuro", name: "Opłata miejscowa", status: "soon",
    desc: "Zestawienie opłaty miejscowej z kalendarza, bez ręcznego liczenia.", href: "#newsletter", cta: "Powiadom mnie" },
  { id: "raporty", area: "biuro", name: "Raport miesięczny", status: "soon",
    desc: "Obłożenie, średnia cena i przychód na dostępną noc w porównaniu z zeszłym rokiem.", href: "#newsletter", cta: "Powiadom mnie" }
];

window.SP_STATUS = { live: "Dostępne bezpłatnie", build: "W testach", soon: "Wkrótce" };
