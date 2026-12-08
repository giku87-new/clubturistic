/**
 * ClubTuristic.md — SSR & SEO Hub Module
 * - Server-Side Rendering pentru / (carduri + ItemList JSON-LD)
 * - Server-Side Rendering pentru /eveniment/:slug și /locatie/:slug
 * - 6 pagini Hub SEO dedicate (/evenimente-weekend-moldova, etc.)
 * - Schema.org îmbunătățit (Event cu offers, fără date inventate, BreadcrumbList, ItemList)
 */

function esc(val) {
  return String(val ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#39;");
}

function safeHref(url) {
  if (!url) return "#";
  const u = String(url).trim();
  if (u.startsWith("http://") || u.startsWith("https://") || u.startsWith("/")) {
    return u;
  }
  return "#";
}

function safeJsonLd(obj) {
  return JSON.stringify(obj).replace(/<\//g, "<\\/").replace(/<!--/g, "<\\!--");
}

function parseSurseMedia(row) {
  if (Array.isArray(row?.surse_media)) return row.surse_media;
  try {
    return JSON.parse(row?.surse_media_json || "[]");
  } catch {
    return [];
  }
}

function extractOfferPrice(pretText) {
  const txt = String(pretText || "").toLowerCase();
  if (txt.includes("gratuit") || txt.includes("liber")) return "0";
  const m = txt.match(/(\d+(?:[.,]\d+)?)/);
  return m ? m[1].replace(",", ".") : null;
}

export const SEO_HUBS = {
  "/evenimente-weekend-moldova": {
    title: "Evenimente în Weekend în Moldova — Planificator 7 Zile | ClubTuristic.md",
    h1: "Evenimente în Weekend și Săptămâna Aceasta în Moldova",
    description:
      "Descoperă ce poți face în acest weekend în Republica Moldova: festivaluri, târguri locale de producători, degustări la crame și evenimente cu surse verificate.",
    intro:
      "Selecție verificată de festivaluri, târguri de producători, concerte și zile ale ușilor deschise din Republica Moldova. Fiecare eveniment are surse media oficiale și poate fi salvat direct în calendar.",
    kind: "events_all",
    filterValue: "",
    faqs: [
      {
        q: "Cum găsesc evenimentele care au loc în acest weekend în Moldova?",
        a: "Pe ClubTuristic.md poți folosi planificatorul pe următoarele 7 zile de pe pagina principală sau lista verificată de pe această pagină, unde fiecare eveniment include data confirmată, localitatea și sursa oficială.",
      },
      {
        q: "Pot salva un eveniment direct în Google Calendar sau Apple Calendar?",
        a: "Da. Fiecare eveniment are buton de salvare în Google Calendar și fișier .ics compatibil cu Apple Calendar și Outlook.",
      },
      {
        q: "Sunt evenimentele de pe ClubTuristic.md verificate?",
        a: "Da, includem exclusiv evenimente, târguri și festivaluri documentate prin surse media sau pagini oficiale ale organizatorilor.",
      },
    ],
  },
  "/evenimente-chisinau": {
    title: "Evenimente în Chișinău — Festivaluri, Târguri & Concerte | ClubTuristic.md",
    h1: "Evenimente și Târguri Verificate în Chișinău",
    description:
      "Ghidul complet al evenimentelor din Chișinău: târguri de producători locali, festivaluri gastronomice, expoziții și concerte cu informații verificate.",
    intro:
      "Calendarul evenimentelor verificate din municipiul Chișinău — de la târgurile săptămânale EcoLocal și festivalurile din parcuri până la seri culturale și degustări.",
    kind: "events_region",
    filterValue: "Chișinău",
    faqs: [
      {
        q: "Ce târguri și festivaluri au loc regulat în Chișinău?",
        a: "Printre evenimentele recurente din Chișinău se numără târgurile de producători locali (precum EcoLocal), festivalurile gastronomice și concertele culturale din parcurile orașului.",
      },
      {
        q: "Există evenimente cu intrare gratuită în Chișinău?",
        a: "Da, multe târguri în aer liber, expoziții și sărbători urbane din Chișinău au acces gratuit; prețul de intrare este indicat pe fiecare card și în fișa evenimentului.",
      },
    ],
  },
  "/evenimente-orhei": {
    title: "Evenimente în Orhei & Orheiul Vechi — Festivaluri & Tradiții | ClubTuristic.md",
    h1: "Evenimente în Orhei, Butuceni și Orheiul Vechi",
    description:
      "Festivaluri autentice, tradiții populare și experiențe gastronomice în raionul Orhei și rezervația Orheiul Vechi — date și surse oficiale verificate.",
    intro:
      "Orheiul Vechi, Butuceni și Trebujeni găzduiesc unele dintre cele mai iubite festivaluri în aer liber din Moldova. Vezi calendarul verificat al edițiilor și evenimentelor din zonă.",
    kind: "events_raion",
    filterValue: "Orhei",
    faqs: [
      {
        q: "Cât de departe este Orheiul Vechi de Chișinău?",
        a: "Rezervația Orheiul Vechi și satul Butuceni se află la aproximativ 55–60 km nord-est de Chișinău, la circa o oră de mers cu mașina.",
      },
      {
        q: "Ce tipuri de evenimente se organizează la Butuceni și Orheiul Vechi?",
        a: "În zonă au loc festivaluri de muzică în aer liber, evenimente gastronomice tradiționale, ateliere meșteșugărești și zile dedicate turismului rural.",
      },
    ],
  },
  "/crame-moldova": {
    title: "Crame din Moldova de Vizitat — Degustări & Zilele Ușilor Deschise | ClubTuristic.md",
    h1: "Crame și Vinării Autentice din Republica Moldova",
    description:
      "Cele mai frumoase crame din Moldova pentru degustări de vin, tururi subterane și escapade de weekend — program de vizită, prețuri și coordonate GPS.",
    intro:
      "De la orașele subterane Cricova și Mileștii Mici până la castele și crame boutique din Codri și sudul Moldovei — descoperă locurile verificate pentru turism vitivinicol.",
    kind: "locatii_cat",
    filterValue: "Cramă & Resort Turistic",
    faqs: [
      {
        q: "Este necesară rezervare pentru a vizita cramele din Moldova?",
        a: "Pentru majoritatea tururilor ghidate și degustărilor (Cricova, Mileștii Mici, Castel Mimi, Purcari, Asconi etc.) este recomandată rezervarea prealabilă; detaliile exacte sunt afișate pe pagina fiecărei crame.",
      },
      {
        q: "Care sunt cele mai apropiate crame de Chișinău?",
        a: "Cricova și Mileștii Mici sunt la aproximativ 15–20 km de Chișinău, iar în raza de 40–60 km se află crame precum Castel Mimi, Asconi sau Château Vartely.",
      },
    ],
  },
  "/pensiuni-moldova": {
    title: "Pensiuni Autentice & Gastronomie Tradițională din Moldova | ClubTuristic.md",
    h1: "Pensiuni Turistice și Gastronomie Locală din Moldova",
    description:
      "Pensiuni rurale autentice, gospodării tradiționale și locuri cu bucătărie moldovenească verificate în Butuceni, Palanca, Gagauzia și nordul țării.",
    intro:
      "Pensiuni verificate unde poți gusta plăcinte la cuptor, zeamă de casă, mămăligă și vin local, cu detalii reale despre program, rezervare și distanța din Chișinău.",
    kind: "locatii_cat",
    filterValue: "Pensiune & Gastronomie",
    faqs: [
      {
        q: "Unde găsesc pensiuni tradiționale autentice în Moldova?",
        a: "Zonele cele mai populare pentru pensiuni rurale cu gastronomie locală sunt Butuceni și Trebujeni (Orheiul Vechi), sud-estul (Palanca, Purcari), UTA Găgăuzia și nordul Moldovei.",
      },
      {
        q: "Pot merge la masă la pensiuni fără cazare?",
        a: "Multe pensiuni primesc vizitatori și doar pentru prânz sau cină tradițională, de regulă cu programare telefonică prealabilă.",
      },
    ],
  },
  "/hramuri-moldova": {
    title: "Hramuri Urbane Verificate din Republica Moldova | ClubTuristic.md",
    h1: "Hramuri Urbane și Sărbători Oficiale din Moldova",
    description:
      "Calendarul marilor hramuri urbane din Republica Moldova documentate în presă și pe paginile primăriilor — Chișinău, Bălți, Orhei, Cahul, Comrat, Soroca.",
    intro:
      "Lista exclusivă a marilor hramuri urbane din Republica Moldova documentate în surse oficiale și presă, cu program confirmat și tradiții locale autentice.",
    kind: "hramuri",
    filterValue: "",
    faqs: [
      {
        q: "Când este Hramul orașului Chișinău?",
        a: "Hramul orașului Chișinău este sărbătorit anual pe 14 octombrie (Acoperământul Maicii Domnului), cu concerte, târguri de meșteșugari și activități în centrul capitalei.",
      },
      {
        q: "De ce sunt listate doar hramurile urbane pe ClubTuristic.md?",
        a: "Includem exclusiv hramurile majore documentate oficial în presă și pe paginile primăriilor, cu program verificabil pentru vizitatori.",
      },
    ],
  },
};

export function buildSeoJsonLd(itemType, item, desc, absImg, canonical, origin) {
  const breadcrumb = {
    "@type": "BreadcrumbList",
    itemListElement: [
      { "@type": "ListItem", position: 1, name: "Acasă", item: `${origin}/` },
      {
        "@type": "ListItem",
        position: 2,
        name: itemType === "eveniment" ? "Evenimente" : "Crame & Locuri",
        item: itemType === "eveniment" ? `${origin}/evenimente-weekend-moldova` : `${origin}/crame-moldova`,
      },
      { "@type": "ListItem", position: 3, name: item.titlu || "Detaliu", item: canonical },
    ],
  };

  if (itemType === "eveniment") {
    const startDate = String(item.data_start || item.urmatoarea_data_estimata || "").slice(0, 10);
    const hasValidDate = /^\d{4}-\d{2}-\d{2}$/.test(startDate);
    if (!hasValidDate) {
      return safeJsonLd({
        "@context": "https://schema.org",
        "@graph": [
          {
            "@type": "WebPage",
            name: item.titlu,
            description: desc.slice(0, 300),
            url: canonical,
            primaryImageOfPage: absImg,
          },
          breadcrumb,
        ],
      });
    }

    const endRaw = String(item.data_end || "").slice(0, 10);
    const endDate = /^\d{4}-\d{2}-\d{2}$/.test(endRaw) ? endRaw : startDate;
    const isFree = String(item.pret_intrare || "").toLowerCase().includes("gratuit");
    const priceVal = extractOfferPrice(item.pret_intrare);
    const offerObj = {
      "@type": "Offer",
      priceCurrency: "MDL",
      availability: "https://schema.org/InStock",
      url: item.bilete_url || item.link_oficial || canonical,
    };
    if (priceVal !== null) {
      offerObj.price = priceVal;
    }

    return safeJsonLd({
      "@context": "https://schema.org",
      "@graph": [
        {
          "@type": "Event",
          name: item.titlu,
          description: desc.slice(0, 300),
          startDate,
          endDate,
          eventAttendanceMode: "https://schema.org/OfflineEventAttendanceMode",
          eventStatus: "https://schema.org/EventScheduled",
          isAccessibleForFree: isFree,
          image: [absImg],
          url: canonical,
          offers: offerObj,
          location: {
            "@type": "Place",
            name: item.locatie_exacta || item.localitate || "Republica Moldova",
            address: {
              "@type": "PostalAddress",
              addressLocality: item.localitate || "",
              addressRegion: item.raion || item.regiune || "",
              addressCountry: "MD",
            },
            geo: {
              "@type": "GeoCoordinates",
              latitude: item.lat ?? 47.0105,
              longitude: item.lng ?? 28.8638,
            },
          },
          organizer: {
            "@type": "Organization",
            name: item.organizator || "ClubTuristic.md",
            url: item.link_oficial || origin,
          },
        },
        breadcrumb,
      ],
    });
  }

  return safeJsonLd({
    "@context": "https://schema.org",
    "@graph": [
      {
        "@type": "TouristAttraction",
        name: item.titlu,
        description: desc.slice(0, 300),
        image: [absImg],
        url: canonical,
        address: {
          "@type": "PostalAddress",
          streetAddress: item.adresa || "",
          addressLocality: item.localitate || "",
          addressRegion: item.raion || item.regiune || "",
          addressCountry: "MD",
        },
        geo: {
          "@type": "GeoCoordinates",
          latitude: item.lat ?? 47.0105,
          longitude: item.lng ?? 28.8638,
        },
      },
      breadcrumb,
    ],
  });
}

function renderSsrCard(item, kind) {
  const isEvent = kind === "eveniment";
  const href = isEvent ? `/eveniment/${encodeURIComponent(item.slug)}` : `/locatie/${encodeURIComponent(item.slug)}`;
  const img = safeHref(item.imagine_url || "/static/images/chisinau.jpg");
  const badge = isEvent ? item.tip : item.categorie;
  const whenTxt = isEvent ? item.data_text : item.program_vizita;
  const priceTxt = isEvent ? item.pret_intrare : item.buget_orientativ;

  return `
    <article class="group flex flex-col">
      <a href="${esc(href)}" class="block relative aspect-[4/5] rounded-2xl overflow-hidden bg-stone-200 mb-3">
        <img src="${esc(img)}" alt="${esc(item.titlu)}" loading="lazy"
             class="w-full h-full object-cover group-hover:scale-105 transition duration-500">
        <div class="absolute inset-0 bg-gradient-to-t from-black/45 via-transparent to-black/15"></div>
        <span class="absolute top-3 left-3 bg-[#B91C3C] text-white px-2.5 py-1 rounded-full text-[11px] font-bold shadow-sm">
          ${esc(badge)}
        </span>
      </a>
      <div class="flex items-center justify-between text-xs text-stone-500 mb-1 gap-2">
        <span class="truncate font-semibold text-stone-800">${esc(item.localitate || "")}${item.raion ? `, ${esc(item.raion)}` : ""}</span>
        <span class="shrink-0 text-[#B91C3C] font-bold">${esc(whenTxt || "")}</span>
      </div>
      <h4 class="font-editorial text-lg text-[#141414] leading-snug line-clamp-2 mb-1">
        <a href="${esc(href)}" class="hover:text-[#B91C3C] transition">${esc(item.titlu)}</a>
      </h4>
      <p class="text-xs text-stone-600 line-clamp-2 mb-2">${esc(item.descriere_scurta || "")}</p>
      <div class="flex items-center justify-between text-xs pt-1 mt-auto">
        <span class="font-semibold text-stone-800 truncate">${esc(priceTxt || "")}</span>
        ${isEvent ? `<a href="/api/evenimente/${encodeURIComponent(item.slug)}/ics" class="font-bold text-[#B91C3C] hover:underline shrink-0">+ Calendar</a>` : `<a href="${esc(href)}" class="font-bold text-[#B91C3C] hover:underline shrink-0">Detalii →</a>`}
      </div>
    </article>
  `;
}

export function renderSsrHomeCards(events, locatii, origin) {
  const evHtml = (events || []).map((e) => renderSsrCard(e, "eveniment")).join("");
  const locHtml = (locatii || []).map((l) => renderSsrCard(l, "locatie")).join("");

  const html = `
    <section>
      <div class="flex items-center justify-between mb-5">
        <h3 class="text-sm font-bold uppercase tracking-wider text-[#B91C3C] flex items-center gap-2">
          <span class="w-2 h-2 rounded-full bg-[#B91C3C]"></span>
          Evenimente &amp; Târguri Verificate (${events.length})
        </h3>
        <a href="/evenimente-weekend-moldova" class="text-xs font-bold text-[#B91C3C] hover:underline">Vezi toate →</a>
      </div>
      <div class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-x-6 gap-y-9">${evHtml}</div>
    </section>
    <section>
      <div class="flex items-center justify-between mb-5 pt-4 border-t border-stone-200">
        <h3 class="text-sm font-bold uppercase tracking-wider text-emerald-700 flex items-center gap-2">
          <span class="w-2 h-2 rounded-full bg-emerald-600"></span>
          Crame, Pensiuni &amp; Obiective Deschise (${locatii.length})
        </h3>
        <a href="/crame-moldova" class="text-xs font-bold text-emerald-700 hover:underline">Crame &amp; Pensiuni →</a>
      </div>
      <div class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-x-6 gap-y-9">${locHtml}</div>
    </section>
  `;

  const listItems = [
    ...(events || []).slice(0, 12).map((e, i) => ({
      "@type": "ListItem",
      position: i + 1,
      name: e.titlu,
      url: `${origin}/eveniment/${e.slug}`,
    })),
    ...(locatii || []).slice(0, 8).map((l, i) => ({
      "@type": "ListItem",
      position: Math.min((events || []).length, 12) + i + 1,
      name: l.titlu,
      url: `${origin}/locatie/${l.slug}`,
    })),
  ];

  const itemListLd = `<script type="application/ld+json">${safeJsonLd({
    "@context": "https://schema.org",
    "@type": "ItemList",
    name: "Evenimente și Destinații Verificate în Republica Moldova",
    itemListElement: listItems,
  })}</script>`;

  return { html, itemListLd };
}

export function renderSsrDetailHtml(itemType, item) {
  const isEvent = itemType === "eveniment";
  const surseMedia = parseSurseMedia(item);
  const imgUrl = safeHref(item.imagine_url || "/static/images/chisinau.jpg");

  const surseCards = surseMedia
    .map(
      (s) => `
      <a href="${esc(safeHref(s.url))}" target="_blank" rel="noopener noreferrer"
         class="flex items-center justify-between p-4 rounded-2xl border border-stone-200 bg-white hover:border-[#B91C3C]/40 hover:bg-[#FAF8F5] transition">
        <div>
          <div class="text-xs font-bold text-[#141414]">${esc(s.titlu)}</div>
          <div class="text-[11px] text-stone-500 mt-0.5">Publicație / Sursă: <strong>${esc(s.publicatie)}</strong></div>
        </div>
        <span class="text-[#B91C3C] text-xs font-bold ml-3 whitespace-nowrap">Deschide ↗</span>
      </a>`
    )
    .join("");

  const statusBadge = item.status_data
    ? `<span class="px-3 py-1 rounded-full text-[11px] font-bold bg-emerald-100 text-emerald-900">${esc(item.status_data)}</span>`
    : `<span class="px-3 py-1 rounded-full text-[11px] font-bold bg-emerald-100 text-emerald-900">✓ Locație activă verificată</span>`;

  return `
    <nav aria-label="Breadcrumb" class="text-xs text-stone-500 mb-4 flex items-center gap-2 flex-wrap">
      <a href="/" class="hover:text-[#B91C3C] font-semibold">Acasă</a>
      <span>/</span>
      <a href="${isEvent ? "/evenimente-weekend-moldova" : "/crame-moldova"}" class="hover:text-[#B91C3C] font-semibold">
        ${isEvent ? "Evenimente" : "Crame &amp; Locuri"}
      </a>
      <span>/</span>
      <span class="text-stone-800 font-semibold">${esc(item.titlu)}</span>
    </nav>
    <div class="bg-white rounded-3xl border border-stone-200 overflow-hidden shadow-xs mb-8">
      <div class="relative aspect-[16/8] sm:aspect-[16/7] bg-stone-200">
        <img src="${esc(imgUrl)}" alt="${esc(item.titlu)}" fetchpriority="high" class="w-full h-full object-cover">
        <div class="absolute inset-0 bg-gradient-to-t from-black/80 via-black/25 to-black/15"></div>
        <div class="absolute top-4 left-5 flex flex-wrap gap-2">
          <span class="bg-[#B91C3C] text-white px-3.5 py-1 rounded-full text-xs font-bold shadow">
            ${esc(isEvent ? item.tip : item.categorie)}
          </span>
          <span class="bg-white/95 text-[#141414] px-3.5 py-1 rounded-full text-xs font-bold shadow">
            ✓ Verificat Media
          </span>
        </div>
        <div class="absolute bottom-5 left-5 right-5 text-white">
          <h1 class="font-editorial text-3xl sm:text-5xl tracking-tight leading-tight">${esc(item.titlu)}</h1>
          <div class="text-xs sm:text-sm text-stone-200 mt-2 flex flex-wrap items-center gap-3">
            <span>${esc(item.localitate)}, ${esc(item.raion)} (${esc(item.regiune)})</span>
            <span>•</span>
            <span>Foto: ${esc(item.imagine_credit)}</span>
          </div>
        </div>
      </div>

      <div class="p-6 sm:p-8 grid grid-cols-1 lg:grid-cols-3 gap-8">
        <div class="lg:col-span-2 space-y-6">
          <p class="text-base text-stone-700 leading-relaxed font-medium">${esc(item.descriere_scurta)}</p>

          <section class="bg-[#FAF8F5] border border-stone-200 rounded-2xl p-6 space-y-2.5">
            <h2 class="font-editorial text-2xl text-[#141414]">
              ${isEvent ? "Cum a fost în realitate (Ediții reale &amp; Atmosferă)" : "Ce merită văzut și făcut aici"}
            </h2>
            <p class="text-sm text-stone-700 leading-relaxed">${esc(isEvent ? item.cum_a_fost_real : item.ce_merita_vazut)}</p>
          </section>

          ${item.ce_gusti ? `
          <section class="bg-white border border-stone-200 rounded-2xl p-6">
            <h2 class="font-editorial text-2xl text-[#141414] mb-2">Ce guști &amp; Specialități locale</h2>
            <p class="text-sm text-stone-700 leading-relaxed">${esc(item.ce_gusti)}</p>
          </section>` : ""}

          <section>
            <h2 class="font-editorial text-2xl text-[#141414] mb-3.5">Surse Media, Anunțuri &amp; Linkuri Oficiale</h2>
            <div class="space-y-2.5">
              ${item.link_oficial ? `
              <a href="${esc(safeHref(item.link_oficial))}" target="_blank" rel="noopener noreferrer"
                 class="flex items-center justify-between p-4 rounded-2xl border border-[#B91C3C]/30 bg-[#FFF1F3]/50 hover:bg-[#FFF1F3] transition">
                <div>
                  <div class="text-xs font-extrabold text-[#B91C3C]">Website Oficial / Pagină de Referință</div>
                  <div class="text-xs text-stone-600 break-all mt-0.5">${esc(item.link_oficial)}</div>
                </div>
                <span class="px-4 py-2 rounded-full bg-[#B91C3C] text-white text-xs font-bold ml-3 whitespace-nowrap">Vizitează ↗</span>
              </a>` : `
              <a href="https://www.google.com/search?q=${encodeURIComponent(`${item.titlu} ${item.localitate || ""} Moldova`)}" target="_blank" rel="noopener noreferrer"
                 class="flex items-center justify-between p-4 rounded-2xl border border-[#B91C3C]/30 bg-[#FFF1F3]/50 hover:bg-[#FFF1F3] transition">
                <div>
                  <div class="text-xs font-extrabold text-[#B91C3C]">Caută pagina oficială &amp; bilete pe Google</div>
                  <div class="text-xs text-stone-600 break-all mt-0.5">${esc(item.titlu)} — ${esc(item.localitate || "Moldova")}</div>
                </div>
                <span class="px-4 py-2 rounded-full bg-[#B91C3C] text-white text-xs font-bold ml-3 whitespace-nowrap">Caută ↗</span>
              </a>`}
              ${surseCards}
            </div>
          </section>
        </div>

        <aside class="space-y-5">
          <div class="bg-[#FAF8F5] border border-stone-200 rounded-2xl p-5 space-y-3.5 text-xs">
            <div class="flex items-center justify-between">
              <span class="font-bold uppercase tracking-wider text-stone-500 text-[11px]">Fișă Practică</span>
              ${statusBadge}
            </div>
            <div class="border-t border-stone-200 pt-3.5 space-y-3">
              <div>
                <div class="text-stone-500 font-medium">${isEvent ? "Când se petrece" : "Program de vizită"}</div>
                <div class="font-bold text-sm text-[#141414] mt-0.5">${esc(isEvent ? item.data_text : item.program_vizita)}</div>
                ${isEvent ? (item.data_start
                  ? `<div class="text-[11px] font-semibold text-emerald-700 mt-0.5">✓ Dată exactă confirmată: ${esc(item.data_start)}${item.data_end && item.data_end !== item.data_start ? ` → ${esc(item.data_end)}` : ""}</div>`
                  : `<div class="text-[11px] text-amber-700 mt-0.5">Dată exactă neanunțată încă — monitorizăm sursele oficiale.</div>`) : ""}
              </div>
              ${isEvent ? `
              <div>
                <div class="text-stone-500 font-medium">Regulă recurență</div>
                <div class="font-semibold text-stone-800">${esc(item.regula_recurenta)}</div>
              </div>` : `
              <div>
                <div class="text-stone-500 font-medium">Rezervare necesară</div>
                <div class="font-semibold text-stone-800">${esc(item.rezervare_necesara)}</div>
              </div>`}
              <div>
                <div class="text-stone-500 font-medium">${isEvent ? "Preț intrare" : "Buget orientativ"}</div>
                <div class="font-bold text-[#141414]">${esc(isEvent ? item.pret_intrare : item.buget_orientativ)}</div>
              </div>
              <div>
                <div class="text-stone-500 font-medium">Locație exactă</div>
                <div class="font-semibold text-stone-800">${esc(isEvent ? item.locatie_exacta : item.adresa)}</div>
                <div class="text-[11px] text-stone-500 mt-0.5">${item.distanta_chisinau_km === 0 ? "În Chișinău" : `~${esc(item.distanta_chisinau_km)} km de Chișinău`}</div>
              </div>
              ${isEvent ? `
              <div>
                <div class="text-stone-500 font-medium">Organizator</div>
                <div class="font-semibold text-stone-800">${esc(item.organizator)}</div>
              </div>` : ""}
            </div>

            <div class="pt-3.5 border-t border-stone-200 flex flex-col gap-2">
              ${item.facebook_url ? `<a href="${esc(safeHref(item.facebook_url))}" target="_blank" rel="noopener noreferrer" class="w-full text-center bg-sky-700 hover:bg-sky-600 text-white font-bold py-2.5 rounded-full transition">Facebook Oficial ↗</a>` : ""}
              ${item.instagram_url ? `<a href="${esc(safeHref(item.instagram_url))}" target="_blank" rel="noopener noreferrer" class="w-full text-center bg-fuchsia-700 hover:bg-fuchsia-600 text-white font-bold py-2.5 rounded-full transition">Instagram Oficial ↗</a>` : ""}
              ${item.bilete_url ? `<a href="${esc(safeHref(item.bilete_url))}" target="_blank" rel="noopener noreferrer" class="w-full text-center bg-[#B91C3C] hover:bg-[#9F1239] text-white font-bold py-2.5 rounded-full transition">Bilete / Înregistrare ↗</a>` : ""}
              ${isEvent ? `<a href="/api/evenimente/${encodeURIComponent(item.slug)}/ics" class="w-full text-center bg-white border border-stone-300 hover:bg-stone-100 text-[#141414] font-bold py-2.5 rounded-full transition">+ Adaugă în Calendar (.ics)</a>` : ""}
              <a href="https://www.google.com/maps/search/?api=1&query=${encodeURIComponent(`${item.lat},${item.lng}`)}" target="_blank" rel="noopener noreferrer" class="w-full text-center bg-[#141414] hover:bg-stone-800 text-white font-bold py-2.5 rounded-full transition">Navighează pe Google Maps ↗</a>
            </div>
          </div>

          <div class="bg-white border border-stone-200 rounded-2xl p-2.5 shadow-xs">
            <div id="detailMap"></div>
            <div class="text-[11px] text-stone-500 text-center mt-2">
              Coordonate GPS verificate: ${Number(item.lat).toFixed(4)}, ${Number(item.lng).toFixed(4)}
            </div>
          </div>
        </aside>
      </div>
    </div>
  `;
}

export async function renderHubPage(hubPath, env, origin, securityHeaders = {}) {
  const hub = SEO_HUBS[hubPath];
  if (!hub) return new Response("Not Found", { status: 404 });

  let rows = [];
  let itemKind = "eveniment";
  if (hub.kind === "events_all") {
    const res = await env.DB.prepare("SELECT * FROM evenimente ORDER BY este_recomandat DESC, data_start ASC LIMIT 48").all();
    rows = res.results || [];
  } else if (hub.kind === "events_region") {
    const res = await env.DB.prepare("SELECT * FROM evenimente WHERE regiune = ? ORDER BY este_recomandat DESC, data_start ASC").bind(hub.filterValue).all();
    rows = res.results || [];
  } else if (hub.kind === "events_raion") {
    const res = await env.DB.prepare("SELECT * FROM evenimente WHERE raion LIKE ? OR localitate LIKE ? ORDER BY este_recomandat DESC").bind(`%${hub.filterValue}%`, `%${hub.filterValue}%`).all();
    rows = res.results || [];
  } else if (hub.kind === "locatii_cat") {
    itemKind = "locatie";
    const res = await env.DB.prepare("SELECT * FROM locatii WHERE categorie = ? ORDER BY este_recomandat DESC").bind(hub.filterValue).all();
    rows = res.results || [];
  } else if (hub.kind === "hramuri") {
    itemKind = "hram";
    const res = await env.DB.prepare("SELECT * FROM hramuri_notabile ORDER BY id ASC").all();
    rows = res.results || [];
  }

  const canonical = `${origin}${hubPath}`;
  const cardsHtml =
    itemKind === "hram"
      ? rows
          .map(
            (h) => `
          <article class="bg-white rounded-3xl border border-stone-200 overflow-hidden shadow-xs flex flex-col justify-between">
            <div>
              <div class="relative aspect-video bg-stone-100 overflow-hidden">
                <img src="${esc(safeHref(h.imagine_url || "/static/images/chisinau.jpg"))}" alt="${esc(h.titlu)}" loading="lazy" class="w-full h-full object-cover">
                <span class="absolute top-3 left-3 bg-[#141414]/85 text-[#FDE68A] px-3 py-1 rounded-full text-[10px] font-bold">Hram Urban Verificat</span>
              </div>
              <div class="p-5">
                <div class="text-xs font-bold text-[#B91C3C] mb-1">${esc(h.data_text)}</div>
                <h2 class="font-editorial text-xl text-[#141414] mb-2">${esc(h.titlu)}</h2>
                <p class="text-xs text-stone-600 mb-3 leading-relaxed">${esc(h.descriere)}</p>
                <div class="text-[11px] bg-[#FAF8F5] rounded-xl p-3 text-stone-700 border border-stone-200/70">
                  <strong>Ce se întâmplă:</strong> ${esc(h.ce_se_intampla)}
                </div>
              </div>
            </div>
            <div class="px-5 py-3.5 bg-[#FAF8F5] border-t border-stone-200/70 flex items-center justify-between text-[11px]">
              <span class="text-stone-500">${esc(h.regiune)}</span>
              <a href="${esc(safeHref(h.link_oficial))}" target="_blank" rel="noopener noreferrer" class="font-bold text-[#B91C3C] hover:underline">Site oficial ↗</a>
            </div>
          </article>`
          )
          .join("")
      : rows.map((r) => renderSsrCard(r, itemKind)).join("");

  const hubLinksHtml = Object.entries(SEO_HUBS)
    .map(
      ([p, info]) =>
        `<a href="${esc(p)}" class="${p === hubPath ? "text-white font-bold underline" : "text-stone-400 hover:text-white"} transition">${esc(info.h1.split(" — ")[0])}</a>`
    )
    .join(" • ");

  const faqs = hub.faqs || [];
  const faqLd = faqs.length
    ? [
        {
          "@type": "FAQPage",
          mainEntity: faqs.map((f) => ({
            "@type": "Question",
            name: f.q,
            acceptedAnswer: {
              "@type": "Answer",
              text: f.a,
            },
          })),
        },
      ]
    : [];

  const jsonLd = safeJsonLd({
    "@context": "https://schema.org",
    "@graph": [
      {
        "@type": "BreadcrumbList",
        itemListElement: [
          { "@type": "ListItem", position: 1, name: "Acasă", item: `${origin}/` },
          { "@type": "ListItem", position: 2, name: hub.h1, item: canonical },
        ],
      },
      {
        "@type": "ItemList",
        name: hub.h1,
        itemListElement: rows.slice(0, 20).map((r, idx) => ({
          "@type": "ListItem",
          position: idx + 1,
          name: r.titlu,
          url: itemKind === "hram" ? safeHref(r.link_oficial) : `${origin}/${itemKind}/${r.slug}`,
        })),
      },
      ...faqLd,
    ],
  });

  const faqHtml = faqs.length
    ? `<section class="mt-12 bg-[#FAF8F5] border border-stone-200 rounded-3xl p-6 sm:p-8">
        <h2 class="font-editorial text-2xl text-[#141414] mb-4">Întrebări frecvente</h2>
        <div class="space-y-3">
          ${faqs
            .map(
              (f) => `<details class="bg-white border border-stone-200 rounded-2xl p-4">
              <summary class="font-bold text-sm text-[#141414] cursor-pointer">${esc(f.q)}</summary>
              <p class="text-xs sm:text-sm text-stone-600 mt-2 leading-relaxed">${esc(f.a)}</p>
            </details>`
            )
            .join("")}
        </div>
      </section>`
    : "";

  const html = `<!DOCTYPE html>
<html lang="ro">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>${esc(hub.title)}</title>
  <meta name="description" content="${esc(hub.description)}">
  <meta name="robots" content="index, follow">
  <link rel="canonical" href="${esc(canonical)}">
  <link rel="icon" type="image/png" href="/static/images/logo.png">
  <meta property="og:type" content="website">
  <meta property="og:site_name" content="ClubTuristic.md">
  <meta property="og:locale" content="ro_MD">
  <meta property="og:title" content="${esc(hub.title)}">
  <meta property="og:description" content="${esc(hub.description)}">
  <meta property="og:url" content="${esc(canonical)}">
  <meta property="og:image" content="${esc(origin)}/static/images/butuceni.jpg">
  <script type="application/ld+json">${jsonLd}</script>
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link href="https://fonts.googleapis.com/css2?family=DM+Serif+Display:ital@0;1&family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap" rel="stylesheet">
  <link rel="stylesheet" href="/static/css/app.css?v=20261207d">
</head>
<body class="bg-white text-[#141414] min-h-screen flex flex-col antialiased">
  <header class="bg-white/95 backdrop-blur-md border-b border-stone-200 sticky top-0 z-40">
    <div class="max-w-[1320px] mx-auto px-4 sm:px-8 py-3.5 flex items-center justify-between gap-3">
      <a href="/" class="inline-flex items-center gap-2.5 text-xs sm:text-sm font-bold text-[#141414] hover:text-[#B91C3C] transition">
        <img src="/static/images/logo.png" alt="ClubTuristic Moldova" width="34" height="34" class="w-8 h-8 rounded-full object-contain border border-stone-200 p-0.5">
        <span>← Planificator 7 Zile • ClubTuristic.md</span>
      </a>
      <a href="/evenimente-weekend-moldova" class="px-4 py-2 rounded-full bg-[#B91C3C] text-white text-xs font-bold hover:bg-[#9F1239] transition">
        Toate Evenimentele
      </a>
    </div>
  </header>

  <main class="max-w-[1320px] w-full mx-auto px-4 sm:px-8 py-10 flex-1">
    <nav aria-label="Breadcrumb" class="text-xs text-stone-500 mb-4 flex items-center gap-2">
      <a href="/" class="hover:text-[#B91C3C] font-semibold">Acasă</a>
      <span>/</span>
      <span class="text-stone-800 font-semibold">${esc(hub.h1)}</span>
    </nav>
    <h1 class="font-editorial text-3xl sm:text-5xl text-[#141414] tracking-tight mb-3">${esc(hub.h1)}</h1>
    <p class="text-sm sm:text-base text-stone-600 max-w-3xl leading-relaxed mb-8">${esc(hub.intro)}</p>

    <div class="grid grid-cols-1 ${itemKind === "hram" ? "md:grid-cols-2 lg:grid-cols-3" : "sm:grid-cols-2 lg:grid-cols-4"} gap-x-6 gap-y-9">
      ${cardsHtml}
    </div>
    ${faqHtml}
  </main>

  <footer class="bg-[#141414] text-stone-400 py-10 px-4 sm:px-8 text-xs mt-16">
    <div class="max-w-[1320px] mx-auto space-y-4">
      <div class="flex flex-wrap gap-2 leading-relaxed">
        <strong class="text-white mr-1">Ghiduri Moldova:</strong> ${hubLinksHtml}
      </div>
      <div class="flex flex-col sm:flex-row items-center justify-between gap-3 pt-4 border-t border-stone-800">
        <div><strong class="text-white">ClubTuristic.md</strong> — Informație verificată cu surse media din Republica Moldova</div>
        <a href="/" class="text-[#FDE68A] hover:underline">Înapoi la Planificator 7 Zile →</a>
      </div>
    </div>
  </footer>
</body>
</html>`;

  return new Response(html, {
    status: 200,
    headers: {
      "Content-Type": "text/html; charset=utf-8",
      "Cache-Control": "public, max-age=300",
      ...securityHeaders,
    },
  });
}

function xmlEsc(val) {
  return String(val ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&apos;");
}

export async function renderLlmsTxt(env, origin, securityHeaders = {}) {
  const [evCnt, locCnt, hramCnt] = await Promise.all([
    env.DB.prepare("SELECT COUNT(*) AS c FROM evenimente").first(),
    env.DB.prepare("SELECT COUNT(*) AS c FROM locatii").first(),
    env.DB.prepare("SELECT COUNT(*) AS c FROM hramuri_notabile").first(),
  ]);

  const md = `# ClubTuristic.md

> Ghid turistic și planificator pe 7 zile pentru evenimente, festivaluri, târguri locale, crame și pensiuni autentice verificate din Republica Moldova (${evCnt?.c || 0} evenimente, ${locCnt?.c || 0} crame și pensiuni, ${hramCnt?.c || 0} hramuri urbane).

## Ghiduri Principale
- [Planificator 7 Zile (Acasă)](${origin}/): Evenimente în următoarele 7 zile, căutare, distanțe și export .ics / Google Calendar.
- [Evenimente în Weekend în Moldova](${origin}/evenimente-weekend-moldova): Festivaluri, târguri de producători și zile ale ușilor deschise.
- [Evenimente în Chișinău](${origin}/evenimente-chisinau): Târguri, festivaluri gastronomice și evenimente culturale din capitală.
- [Evenimente în Orhei & Orheiul Vechi](${origin}/evenimente-orhei): Festivaluri în aer liber, Butuceni și Trebujeni.
- [Crame din Moldova](${origin}/crame-moldova): Vinării, degustări, program de vizită și coordonate GPS.
- [Pensiuni Autentice din Moldova](${origin}/pensiuni-moldova): Gospodării rurale și gastronomie tradițională.
- [Hramuri Urbane din Moldova](${origin}/hramuri-moldova): Sărbători oficiale documentate ale orașelor din Republica Moldova.

## Index Complet & Feed-uri
- [Catalog complet Markdown pentru asistenți AI](${origin}/llms-full.txt): Toate evenimentele, locațiile și hramurile verificate cu date, prețuri, localități și surse oficiale.
- [Feed RSS Evenimente](${origin}/feed.xml): Flux RSS 2.0 cu evenimentele actuale și viitoare.
- [Sitemap XML](${origin}/sitemap.xml): Lista completă de URL-uri indexabile.
`;

  return new Response(md, {
    status: 200,
    headers: {
      "Content-Type": "text/markdown; charset=utf-8",
      "Cache-Control": "public, max-age=1800",
      ...securityHeaders,
    },
  });
}

export async function renderLlmsFullTxt(env, origin, securityHeaders = {}) {
  const [evRes, locRes, hramRes] = await Promise.all([
    env.DB.prepare("SELECT slug, titlu, tip, localitate, raion, regiune, data_text, data_start, pret_intrare, descriere_scurta, link_oficial FROM evenimente ORDER BY data_start DESC, este_recomandat DESC").all(),
    env.DB.prepare("SELECT slug, titlu, categorie, localitate, raion, regiune, program_vizita, buget_orientativ, descriere_scurta, link_oficial FROM locatii ORDER BY este_recomandat DESC").all(),
    env.DB.prepare("SELECT titlu, regiune, data_text, descriere, link_oficial FROM hramuri_notabile ORDER BY id ASC").all(),
  ]);

  const lines = [
    "# ClubTuristic.md — Catalog Verificat Republica Moldova",
    "",
    `Sursă oficială: ${origin}/`,
    "",
    "## Evenimente, Festivaluri și Târguri Verificate",
  ];

  for (const e of evRes.results || []) {
    const dt = e.data_start ? `${e.data_text} (${e.data_start})` : e.data_text;
    lines.push(
      `- **${e.titlu}** (${e.tip}) — ${e.localitate}, ${e.raion} | Când: ${dt} | Intrare: ${e.pret_intrare} | Pagină: ${origin}/eveniment/${e.slug} | Sursă: ${e.link_oficial} — ${String(e.descriere_scurta || "").slice(0, 180)}`
    );
  }

  lines.push("", "## Crame, Pensiuni și Obiective Turistice");
  for (const l of locRes.results || []) {
    lines.push(
      `- **${l.titlu}** (${l.categorie}) — ${l.localitate}, ${l.raion} | Program: ${l.program_vizita} | Buget: ${l.buget_orientativ} | Pagină: ${origin}/locatie/${l.slug} | Sursă: ${l.link_oficial} — ${String(l.descriere_scurta || "").slice(0, 180)}`
    );
  }

  lines.push("", "## Hramuri Urbane Oficiale");
  for (const h of hramRes.results || []) {
    lines.push(
      `- **${h.titlu}** (${h.regiune}) | Data: ${h.data_text} | Sursă: ${h.link_oficial} — ${String(h.descriere || "").slice(0, 180)}`
    );
  }

  return new Response(lines.join("\n") + "\n", {
    status: 200,
    headers: {
      "Content-Type": "text/markdown; charset=utf-8",
      "Cache-Control": "public, max-age=1800",
      ...securityHeaders,
    },
  });
}

export async function renderRssFeed(env, origin, securityHeaders = {}) {
  const evRes = await env.DB.prepare(
    "SELECT slug, titlu, tip, localitate, raion, data_text, data_start, pret_intrare, descriere_scurta, actualizat_la FROM evenimente ORDER BY CASE WHEN data_start >= date('now') THEN 0 ELSE 1 END, data_start ASC, este_recomandat DESC LIMIT 50"
  ).all();

  const nowRfc = new Date().toUTCString();
  const itemsXml = (evRes.results || [])
    .map((e) => {
      const link = `${origin}/eveniment/${encodeURIComponent(e.slug)}`;
      const dtIso = String(e.data_start || e.actualizat_la || "").slice(0, 10);
      const parsedDt = /^\d{4}-\d{2}-\d{2}$/.test(dtIso) ? new Date(`${dtIso}T09:00:00Z`) : new Date();
      const pubDate = Number.isNaN(parsedDt.getTime()) ? nowRfc : parsedDt.toUTCString();
      const desc = `${e.tip} • ${e.localitate}, ${e.raion} • ${e.data_text} • ${e.pret_intrare}. ${e.descriere_scurta || ""}`;
      return `    <item>
      <title>${xmlEsc(e.titlu)}</title>
      <link>${xmlEsc(link)}</link>
      <guid isPermaLink="true">${xmlEsc(link)}</guid>
      <pubDate>${xmlEsc(pubDate)}</pubDate>
      <description>${xmlEsc(desc)}</description>
    </item>`;
    })
    .join("\n");

  const rss = `<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom">
  <channel>
    <title>ClubTuristic.md — Evenimente și Festivaluri Verificate din Moldova</title>
    <link>${xmlEsc(origin)}/</link>
    <atom:link href="${xmlEsc(origin)}/feed.xml" rel="self" type="application/rss+xml" />
    <description>Evenimente, târguri locale, crame și festivaluri verificate din Republica Moldova.</description>
    <language>ro-MD</language>
    <lastBuildDate>${xmlEsc(nowRfc)}</lastBuildDate>
${itemsXml}
  </channel>
</rss>
`;

  return new Response(rss, {
    status: 200,
    headers: {
      "Content-Type": "application/rss+xml; charset=utf-8",
      "Cache-Control": "public, max-age=1800",
      ...securityHeaders,
    },
  });
}
