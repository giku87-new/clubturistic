/**
 * ClubTuristic.md — Portal Public (Travlocals / Moldova.travel / Afisha-inspired)
 * Planificator pe 7 zile, Calendar lunar, „Aproape de mine” GPS, Căutare FTS5 și Hartă Live Leaflet.
 */

const RO_MONTHS = [
  "Ianuarie", "Februarie", "Martie", "Aprilie", "Mai", "Iunie",
  "Iulie", "August", "Septembrie", "Octombrie", "Noiembrie", "Decembrie"
];
const RO_DAYS_SHORT = ["du", "lu", "ma", "mi", "jo", "vi", "sâ"];
const RO_DAYS_FULL = ["Duminică", "Luni", "Marți", "Miercuri", "Joi", "Vineri", "Sâmbătă"];

const CHISINAU_COORDS = { lat: 47.0105, lng: 28.8638 };

let activeTab = "plan"; // "plan" | "evenimente" | "locatii" | "hramuri"
let dateMode = "week7"; // "week7" | "day" | "month" | "all"
let selectedDateIso = "";
let selectedMonthIdx = null;
let selectedMonthYear = new Date().getFullYear();

let calViewYear = new Date().getFullYear();
let calViewMonth = new Date().getMonth();

let userCoords = { lat: CHISINAU_COORDS.lat, lng: CHISINAU_COORDS.lng, isGps: false };
let radiusKm = 0; // 0 = Toată țara, else 25 / 50 / 100
let filterByMapBounds = false;

let allEventsCache = [];
let allLocationsCache = [];
let allHramuriCache = [];

let searchTimer = null;
let mapMoveTimer = null;
let leafletMap = null;
let mapMarkersLayer = null;
let mapOverlayLayer = null;
let markerRegistry = new Map();

// ============================================================================
// UTILS: XSS-SAFE, DATES, HAVERSINE DISTANCE
// ============================================================================

function escapeHtml(val) {
  if (val === null || val === undefined) return "";
  return String(val)
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#39;");
}

function safeUrl(url) {
  if (!url) return "#";
  const u = String(url).trim();
  if (u.startsWith("http://") || u.startsWith("https://") || u.startsWith("/")) {
    return u;
  }
  return "#";
}

function stripDiacritics(str) {
  return String(str || "")
    .toLowerCase()
    .normalize("NFD")
    .replace(/[\u0300-\u036f]/g, "");
}

function toIsoDate(d) {
  const y = d.getFullYear();
  const m = String(d.getMonth() + 1).padStart(2, "0");
  const day = String(d.getDate()).padStart(2, "0");
  return `${y}-${m}-${day}`;
}

function parseIsoDate(iso) {
  if (!iso || !/^\d{4}-\d{2}-\d{2}$/.test(iso)) return null;
  const [y, m, d] = iso.split("-").map(Number);
  return new Date(y, m - 1, d);
}

function getNext7Days() {
  const today = new Date();
  today.setHours(0, 0, 0, 0);
  const days = [];
  for (let i = 0; i < 7; i++) {
    const d = new Date(today);
    d.setDate(today.getDate() + i);
    days.push(d);
  }
  return days;
}

function haversineKm(lat1, lng1, lat2, lng2) {
  const toRad = (v) => (v * Math.PI) / 180;
  const R = 6371;
  const dLat = toRad(lat2 - lat1);
  const dLng = toRad(lng2 - lng1);
  const a =
    Math.sin(dLat / 2) * Math.sin(dLat / 2) +
    Math.cos(toRad(lat1)) * Math.cos(toRad(lat2)) * Math.sin(dLng / 2) * Math.sin(dLng / 2);
  return Math.round(R * 2 * Math.atan2(Math.sqrt(a), Math.sqrt(1 - a)));
}

function getItemDistanceKm(item) {
  if (item.lat && item.lng) {
    return haversineKm(userCoords.lat, userCoords.lng, Number(item.lat), Number(item.lng));
  }
  return typeof item.distanta_chisinau_km === "number" ? item.distanta_chisinau_km : 999;
}

function formatDistanceLabel(km) {
  if (km >= 999) return "";
  if (userCoords.isGps) {
    return km <= 1 ? "Lângă tine" : `${km} km de tine`;
  }
  return km <= 2 ? "În Chișinău" : `${km} km de Chișinău`;
}

// ============================================================================
// SMART DAY & CALENDAR MATCHING
// ============================================================================

function getWeeklyWeekdayIndices(event) {
  const txt = stripDiacritics(`${event.data_text || ""} ${event.regula_recurenta || ""}`);
  const days = [];
  if (txt.includes("duminic")) days.push(0);
  if (txt.includes("luni")) days.push(1);
  if (txt.includes("marti")) days.push(2);
  if (txt.includes("miercuri")) days.push(3);
  if (txt.includes("joi")) days.push(4);
  if (txt.includes("vineri")) days.push(5);
  if (txt.includes("sambat")) days.push(6);
  if (days.length === 0) days.push(6); // Default weekend market: Saturday
  return days;
}

function eventMatchesDate(e, dateObj) {
  const iso = toIsoDate(dateObj);
  const dow = dateObj.getDay();
  const monthNameNorm = stripDiacritics(RO_MONTHS[dateObj.getMonth()]);

  // 1. Exact confirmed range
  if (e.data_start) {
    const start = e.data_start.slice(0, 10);
    const end = (e.data_end || e.data_start).slice(0, 10);
    if (iso >= start && iso <= end) return true;
  }

  // 2. Estimated next date
  if (e.urmatoarea_data_estimata && e.urmatoarea_data_estimata.slice(0, 10) === iso) {
    return true;
  }

  // 3. Weekly recurring (e.g. EcoLocal every Saturday)
  const statusNorm = stripDiacritics(e.status_data);
  if (statusNorm.includes("saptamanal")) {
    const activeMonthsNorm = stripDiacritics(`${e.luni_active || ""} ${e.luna_principala || ""}`);
    const monthOk =
      !activeMonthsNorm ||
      activeMonthsNorm.includes("tot anul") ||
      activeMonthsNorm.includes("permanent") ||
      activeMonthsNorm.includes(monthNameNorm);
    if (monthOk && getWeeklyWeekdayIndices(e).includes(dow)) {
      return true;
    }
  }

  // 4. Daily seasonal fair in active month (e.g. Târgul de Crăciun in Decembrie)
  const dataTxtNorm = stripDiacritics(e.data_text);
  const activeMonthsNorm = stripDiacritics(`${e.luni_active || ""} ${e.luna_principala || ""}`);
  if (
    activeMonthsNorm.includes(monthNameNorm) &&
    (dataTxtNorm.includes("zilnic") || dataTxtNorm.includes("tot parcursul") || dataTxtNorm.includes("1 decembrie") || dataTxtNorm.includes("craciun"))
  ) {
    return true;
  }

  return false;
}

function eventMatchesWeek7(e) {
  const days = getNext7Days();
  return days.some((d) => eventMatchesDate(e, d));
}

function eventMatchesMonth(e, monthIdx) {
  const monthNameNorm = stripDiacritics(RO_MONTHS[monthIdx]);
  const fields = stripDiacritics(`${e.luna_principala || ""} ${e.luni_active || ""} ${e.data_text || ""}`);
  if (fields.includes(monthNameNorm) || fields.includes("tot anul") || fields.includes("permanent")) {
    return true;
  }
  if (e.data_start) {
    const m = Number(e.data_start.slice(5, 7)) - 1;
    if (m === monthIdx) return true;
  }
  return false;
}

// ============================================================================
// DATA LOADING
// ============================================================================

async function fetchStats() {
  try {
    const res = await fetch("/api/stats");
    if (!res.ok) return;
    const stats = await res.json();
    const set = (id, val) => {
      const el = document.getElementById(id);
      if (el) el.innerText = val;
    };
    set("cnt-evenimente", stats.evenimente);
    set("cnt-locatii", stats.locatii);
    set("cnt-hramuri", stats.hramuri_notabile);
  } catch (e) {
    console.warn("Eroare stats:", e);
  }
}

async function preloadAllData() {
  try {
    const [evRes, locRes, hrRes] = await Promise.all([
      fetch("/api/evenimente"),
      fetch("/api/locatii"),
      fetch("/api/hramuri"),
    ]);
    if (evRes.ok) allEventsCache = (await evRes.json()).items || [];
    if (locRes.ok) allLocationsCache = (await locRes.json()).items || [];
    if (hrRes.ok) allHramuriCache = (await hrRes.json()).items || [];
  } catch (e) {
    console.error("Eroare preîncărcare date:", e);
  }
}

// ============================================================================
// 7-DAY TYPOGRAPHIC RIBBON & MONTHLY CALENDAR MODAL
// ============================================================================

function renderWeekStrip() {
  const strip = document.getElementById("weekDaysStrip");
  if (!strip) return;

  const days = getNext7Days();
  strip.innerHTML = days
    .map((d, idx) => {
      const iso = toIsoDate(d);
      const dow = d.getDay();
      const isWeekend = dow === 0 || dow === 6;
      const isActive = dateMode === "day" && selectedDateIso === iso;
      const hasEvents = allEventsCache.some((e) => eventMatchesDate(e, d));
      const dayLabel = idx === 0 ? "azi" : RO_DAYS_SHORT[dow];

      const wrapCls = isActive
        ? "px-3.5 py-1.5 rounded-2xl bg-[#FFF1F3] border border-[#B91C3C]/30 shadow-2xs"
        : "px-2 py-1.5 rounded-2xl hover:bg-stone-100 transition";
      const numCls = isActive
        ? "text-lg font-extrabold leading-none text-[#B91C3C]"
        : isWeekend
        ? "text-lg font-bold leading-none text-[#B91C3C]"
        : idx === 0
        ? "text-lg font-bold leading-none text-[#141414]"
        : "text-lg font-medium leading-none text-stone-600";
      const subCls = isActive || isWeekend
        ? "text-[11px] font-bold text-[#B91C3C] mt-1"
        : "text-[11px] font-medium text-stone-400 mt-1";

      return `
        <button type="button" onclick="selectSingleDay('${iso}')" class="text-center ${wrapCls} shrink-0" title="${RO_DAYS_FULL[dow]}, ${d.getDate()} ${RO_MONTHS[d.getMonth()]}">
          <div class="${numCls}">${d.getDate()}</div>
          <div class="${subCls}">${dayLabel}</div>
          <div class="flex justify-center gap-1 mt-1 h-1.5">
            ${hasEvents ? `<span class="w-1.5 h-1.5 rounded-full bg-[#B91C3C]"></span>` : ""}
            <span class="w-1.5 h-1.5 rounded-full bg-emerald-600/60"></span>
          </div>
        </button>
      `;
    })
    .join("");

  // Sync active states of "Toate 7 zile" & "Tot anul"
  const btn7 = document.getElementById("btnAll7Days");
  const btnAll = document.getElementById("btnAllYear");
  if (btn7) {
    btn7.className =
      dateMode === "week7"
        ? "px-4 py-2 rounded-full bg-[#141414] text-white text-xs font-bold transition shadow-xs"
        : "px-4 py-2 rounded-full bg-stone-100 hover:bg-stone-200 text-stone-700 text-xs font-semibold transition";
  }
  if (btnAll) {
    btnAll.className =
      dateMode === "all"
        ? "px-3.5 py-2 rounded-full bg-[#141414] text-white text-xs font-bold transition"
        : "px-3.5 py-2 rounded-full border border-stone-300 hover:border-stone-500 text-xs font-semibold text-stone-700 transition";
  }

  updateHeroDateLabel();
}

function updateHeroDateLabel() {
  const el = document.getElementById("heroDateLabel");
  if (!el) return;
  const span = el.querySelector("span");
  if (!span) return;

  if (dateMode === "week7") {
    const days = getNext7Days();
    const first = days[0];
    const last = days[6];
    const sameMonth = first.getMonth() === last.getMonth();
    span.innerText = sameMonth
      ? `${first.getDate()}–${last.getDate()} ${RO_MONTHS[first.getMonth()]} (7 zile)`
      : `${first.getDate()} ${RO_MONTHS[first.getMonth()].slice(0, 3)} – ${last.getDate()} ${RO_MONTHS[last.getMonth()].slice(0, 3)}`;
  } else if (dateMode === "day" && selectedDateIso) {
    const d = parseIsoDate(selectedDateIso);
    span.innerText = d ? `${RO_DAYS_FULL[d.getDay()]}, ${d.getDate()} ${RO_MONTHS[d.getMonth()]}` : selectedDateIso;
  } else if (dateMode === "month" && selectedMonthIdx !== null) {
    span.innerText = `Luna ${RO_MONTHS[selectedMonthIdx]} ${selectedMonthYear}`;
  } else {
    span.innerText = "Tot anul (catalog complet)";
  }
}

function selectDateMode(mode) {
  dateMode = mode;
  if (mode !== "day") selectedDateIso = "";
  if (mode !== "month") selectedMonthIdx = null;
  if (mode === "week7" && activeTab === "hramuri") {
    activeTab = "plan";
    syncTabButtons();
  }
  renderWeekStrip();
  applyAndRender();
}

function selectSingleDay(iso) {
  dateMode = "day";
  selectedDateIso = iso;
  selectedMonthIdx = null;
  if (activeTab === "hramuri" || activeTab === "locatii") {
    activeTab = "plan";
    syncTabButtons();
  }
  renderWeekStrip();
  applyAndRender();
}

function openCalendarModal() {
  const modal = document.getElementById("calendarModal");
  if (!modal) return;
  renderCalendarModal();
  modal.classList.remove("hidden");
}

function closeCalendarModal() {
  const modal = document.getElementById("calendarModal");
  if (modal) modal.classList.add("hidden");
}

function shiftCalendarMonth(delta) {
  calViewMonth += delta;
  if (calViewMonth < 0) {
    calViewMonth = 11;
    calViewYear -= 1;
  } else if (calViewMonth > 11) {
    calViewMonth = 0;
    calViewYear += 1;
  }
  renderCalendarModal();
}

function renderCalendarModal() {
  const titleEl = document.getElementById("calMonthTitle");
  const gridEl = document.getElementById("calDaysGrid");
  if (!titleEl || !gridEl) return;

  titleEl.innerText = `${RO_MONTHS[calViewMonth]} ${calViewYear}`;

  const firstDay = new Date(calViewYear, calViewMonth, 1);
  const startOffset = (firstDay.getDay() + 6) % 7; // Monday = 0
  const daysInMonth = new Date(calViewYear, calViewMonth + 1, 0).getDate();
  const todayIso = toIsoDate(new Date());

  let html = "";
  for (let i = 0; i < startOffset; i++) {
    html += `<div></div>`;
  }

  for (let day = 1; day <= daysInMonth; day++) {
    const d = new Date(calViewYear, calViewMonth, day);
    const iso = toIsoDate(d);
    const hasEvent = allEventsCache.some((e) => eventMatchesDate(e, d));
    const isToday = iso === todayIso;
    const isSelected = dateMode === "day" && selectedDateIso === iso;
    const isWeekend = d.getDay() === 0 || d.getDay() === 6;

    const btnCls = isSelected
      ? "bg-[#B91C3C] text-white font-bold"
      : isToday
      ? "bg-[#141414] text-white font-bold"
      : isWeekend
      ? "hover:bg-rose-50 text-[#B91C3C] font-semibold"
      : "hover:bg-stone-100 text-stone-800 font-medium";

    html += `
      <button type="button" onclick="selectSingleDay('${iso}'); closeCalendarModal();"
              class="h-10 rounded-xl flex flex-col items-center justify-center transition ${btnCls}">
        <span class="leading-none">${day}</span>
        ${hasEvent ? `<span class="w-1.5 h-1.5 rounded-full mt-1 ${isSelected || isToday ? "bg-amber-300" : "bg-[#B91C3C]"}"></span>` : `<span class="h-1.5 mt-1"></span>`}
      </button>
    `;
  }

  gridEl.innerHTML = html;
}

function selectWholeCalendarMonth() {
  dateMode = "month";
  selectedMonthIdx = calViewMonth;
  selectedMonthYear = calViewYear;
  selectedDateIso = "";
  closeCalendarModal();
  renderWeekStrip();
  applyAndRender();
}

// ============================================================================
// GPS "APROAPE DE MINE" & RADIUS
// ============================================================================

function toggleNearMe() {
  if (!userCoords.isGps) {
    requestUserLocation();
  } else {
    // Cycle radius when already GPS active
    const order = [50, 25, 100, 0];
    const next = order[(order.indexOf(radiusKm) + 1) % order.length];
    setRadiusKm(next);
  }
}

function requestUserLocation() {
  const hint = document.getElementById("gpsStatusHint");
  const btnText = document.getElementById("mapGpsBtnText");
  if (!navigator.geolocation) {
    if (hint) hint.innerText = "Browserul nu suportă GPS — folosim Chișinău ca referință.";
    setRadiusKm(50);
    return;
  }

  if (btnText) btnText.innerText = "Se detectează locația GPS...";
  navigator.geolocation.getCurrentPosition(
    (pos) => {
      userCoords = {
        lat: pos.coords.latitude,
        lng: pos.coords.longitude,
        isGps: true,
      };
      if (radiusKm === 0) radiusKm = 50;
      if (btnText) btnText.innerText = "✓ Locația ta GPS este activă";
      if (hint) {
        hint.innerText = `Locație detectată (${userCoords.lat.toFixed(3)}°N, ${userCoords.lng.toFixed(3)}°E)`;
      }
      syncRadiusUI();
      applyAndRender();
      if (leafletMap) {
        leafletMap.setView([userCoords.lat, userCoords.lng], 10);
      }
    },
    () => {
      userCoords = { lat: CHISINAU_COORDS.lat, lng: CHISINAU_COORDS.lng, isGps: false };
      if (btnText) btnText.innerText = "Activează „Aproape de mine” (GPS)";
      if (hint) hint.innerText = "Acces GPS refuzat — folosim Chișinău ca referință.";
      if (radiusKm === 0) radiusKm = 50;
      syncRadiusUI();
      applyAndRender();
    },
    { enableHighAccuracy: false, timeout: 7000 }
  );
}

function setRadiusKm(km) {
  radiusKm = Number(km) || 0;
  syncRadiusUI();
  applyAndRender();
}

function syncRadiusUI() {
  document.querySelectorAll(".radius-pill").forEach((btn) => {
    const r = Number(btn.dataset.radius);
    if (r === radiusKm) {
      btn.className = "radius-pill px-3.5 py-1.5 rounded-full bg-[#B91C3C] border border-[#B91C3C] text-xs font-bold text-white transition";
    } else {
      btn.className = "radius-pill px-3.5 py-1.5 rounded-full bg-white border border-stone-300 text-xs font-semibold text-stone-700 hover:border-stone-500 transition";
    }
  });

  const heroLabel = document.getElementById("heroNearMeLabel");
  if (heroLabel) {
    const span = heroLabel.querySelector("span");
    if (span) {
      if (userCoords.isGps) {
        span.innerText = radiusKm > 0 ? `Lângă tine • ${radiusKm} km` : "Lângă tine (GPS activ)";
      } else {
        span.innerText = radiusKm > 0 ? `Rază ${radiusKm} km (Chișinău)` : "Aproape de mine";
      }
    }
  }
}

// ============================================================================
// TABS & FILTER CONTROLS
// ============================================================================

function syncTabButtons() {
  document.querySelectorAll(".nav-tab-btn").forEach((btn) => {
    const isAct = btn.id === `nav-${activeTab}`;
    btn.setAttribute("aria-selected", isAct ? "true" : "false");
    btn.className = isAct
      ? "nav-tab-btn text-white font-semibold border-b-2 border-white pb-1 transition"
      : "nav-tab-btn hover:text-white pb-1 border-b-2 border-transparent transition";
  });

  document.querySelectorAll(".mob-tab-btn").forEach((btn) => {
    const isAct = btn.id === `mob-${activeTab}`;
    btn.className = isAct
      ? "mob-tab-btn px-3.5 py-1.5 rounded-full text-xs font-bold bg-[#141414] text-white shrink-0"
      : "mob-tab-btn px-3.5 py-1.5 rounded-full text-xs font-semibold bg-stone-100 text-stone-700 shrink-0";
  });
}

function updateFilterVisibility() {
  const typeEl = document.getElementById("typeFilter");
  const seasonEl = document.getElementById("seasonFilter");
  const freeWrap = document.getElementById("freeOnlyWrap");
  const confWrap = document.getElementById("confirmedOnlyWrap");
  const hramNotice = document.getElementById("hramuriNotice");
  const mapSec = document.getElementById("mapSection");

  if (hramNotice) hramNotice.classList.toggle("hidden", activeTab !== "hramuri");
  if (mapSec) mapSec.classList.toggle("hidden", activeTab === "hramuri");

  if (activeTab === "plan") {
    typeEl.classList.remove("hidden");
    seasonEl.classList.add("hidden");
    freeWrap.classList.remove("hidden");
    confWrap.classList.remove("hidden");
    typeEl.innerHTML = `
      <option value="Toate">Toate categoriile</option>
      <optgroup label="Evenimente">
        <option value="Festival Gastronomic">Festival Gastronomic</option>
        <option value="Festival Cultural & Muzică">Festival Cultural &amp; Muzică</option>
        <option value="Târg Producători & Meșteșuguri">Târg Producători &amp; Meșteșuguri</option>
        <option value="Ziua Ușilor Deschise & Vin">Ziua Ușilor Deschise &amp; Vin</option>
        <option value="Târg Sezonier">Târg Sezonier</option>
      </optgroup>
      <optgroup label="Crame & Locuri">
        <option value="Cramă & Resort Turistic">Cramă &amp; Resort Turistic</option>
        <option value="Pensiune & Gastronomie">Pensiune &amp; Gastronomie</option>
        <option value="Meșteșuguri & Obiective">Meșteșuguri &amp; Obiective</option>
        <option value="Natură & Patrimoniu">Natură &amp; Patrimoniu</option>
      </optgroup>
    `;
  } else if (activeTab === "evenimente") {
    typeEl.classList.remove("hidden");
    seasonEl.classList.remove("hidden");
    freeWrap.classList.remove("hidden");
    confWrap.classList.remove("hidden");
    typeEl.innerHTML = `
      <option value="Toate">Toate tipurile de evenimente</option>
      <option value="Festival Gastronomic">Festival Gastronomic</option>
      <option value="Festival Cultural & Muzică">Festival Cultural &amp; Muzică</option>
      <option value="Târg Producători & Meșteșuguri">Târg Producători &amp; Meșteșuguri</option>
      <option value="Ziua Ușilor Deschise & Vin">Ziua Ușilor Deschise &amp; Vin</option>
      <option value="Sport & Vin">Sport &amp; Vin</option>
      <option value="Târg Sezonier">Târg Sezonier</option>
    `;
  } else if (activeTab === "locatii") {
    typeEl.classList.remove("hidden");
    seasonEl.classList.add("hidden");
    freeWrap.classList.add("hidden");
    confWrap.classList.add("hidden");
    typeEl.innerHTML = `
      <option value="Toate">Toate categoriile de locuri</option>
      <option value="Cramă & Resort Turistic">Cramă &amp; Resort Turistic</option>
      <option value="Pensiune & Gastronomie">Pensiune &amp; Gastronomie</option>
      <option value="Meșteșuguri & Obiective">Meșteșuguri &amp; Obiective</option>
      <option value="Natură & Patrimoniu">Natură &amp; Patrimoniu</option>
    `;
  } else {
    typeEl.classList.add("hidden");
    seasonEl.classList.add("hidden");
    freeWrap.classList.add("hidden");
    confWrap.classList.add("hidden");
  }
}

function switchTab(tabName) {
  activeTab = tabName;
  if (tabName === "evenimente" && dateMode === "week7") {
    dateMode = "all";
  } else if (tabName === "plan" && dateMode === "all") {
    dateMode = "week7";
  }
  syncTabButtons();
  updateFilterVisibility();
  renderWeekStrip();
  applyAndRender();
}

function triggerHeroExplore() {
  applyAndRender();
  const el = document.getElementById("exploreSection");
  if (el) el.scrollIntoView({ behavior: "smooth", block: "start" });
}

function scrollToMap() {
  if (activeTab === "hramuri") {
    switchTab("plan");
  }
  const mapEl = document.getElementById("mapSection");
  if (mapEl) {
    mapEl.scrollIntoView({ behavior: "smooth", block: "center" });
    setTimeout(() => {
      if (leafletMap) leafletMap.invalidateSize();
    }, 350);
  }
}

function clearSearchAndReturnToWeek() {
  document.getElementById("searchInput").value = "";
  dateMode = "week7";
  selectedDateIso = "";
  selectedMonthIdx = null;
  renderWeekStrip();
  applyAndRender();
}

function resetAllFilters() {
  document.getElementById("searchInput").value = "";
  document.getElementById("regionSelect").value = "Toate";
  document.getElementById("typeFilter").value = "Toate";
  document.getElementById("seasonFilter").value = "Toate";
  document.getElementById("freeOnlyCheck").checked = false;
  document.getElementById("confirmedOnlyCheck").checked = false;
  document.getElementById("mapBoundsCheck").checked = false;
  filterByMapBounds = false;
  radiusKm = 0;
  dateMode = activeTab === "plan" ? "week7" : "all";
  selectedDateIso = "";
  selectedMonthIdx = null;
  syncRadiusUI();
  renderWeekStrip();
  applyAndRender();
}

// ============================================================================
// CORE FILTERING, SORTING & RENDERING PIPELINE
// ============================================================================

function passesSpatialFilters(item) {
  const region = document.getElementById("regionSelect").value;
  if (region !== "Toate" && item.regiune !== region) return false;
  if (radiusKm > 0 && getItemDistanceKm(item) > radiusKm) return false;
  if (filterByMapBounds && leafletMap && item.lat && item.lng) {
    const bounds = leafletMap.getBounds();
    if (!bounds.contains([Number(item.lat), Number(item.lng)])) return false;
  }
  return true;
}

function sortItems(items, isLocation = false) {
  const mode = document.getElementById("sortSelect").value;
  const copy = [...items];
  if (mode === "distance") {
    copy.sort((a, b) => getItemDistanceKm(a) - getItemDistanceKm(b));
  } else if (mode === "date" && !isLocation) {
    copy.sort((a, b) => {
      const da = a.data_start || a.urmatoarea_data_estimata || "9999-12-31";
      const db = b.data_start || b.urmatoarea_data_estimata || "9999-12-31";
      return da.localeCompare(db);
    });
  } else {
    copy.sort((a, b) => (b.este_recomandat || 0) - (a.este_recomandat || 0));
  }
  return copy;
}

async function applyAndRender() {
  const q = document.getElementById("searchInput").value.trim();
  const typeVal = document.getElementById("typeFilter").value;
  const seasonVal = document.getElementById("seasonFilter").value;
  const freeOnly = document.getElementById("freeOnlyCheck").checked;
  const confOnly = document.getElementById("confirmedOnlyCheck").checked;
  const regionVal = document.getElementById("regionSelect").value;

  // Toggle Reset button visibility
  const hasFilters = q || typeVal !== "Toate" || seasonVal !== "Toate" || freeOnly || confOnly || regionVal !== "Toate" || radiusKm > 0 || filterByMapBounds;
  document.getElementById("resetFiltersBtn").classList.toggle("hidden", !hasFilters);

  // If searching, fetch from server FTS5 endpoints so Romanian synonyms/diacritics work
  let eventsPool = allEventsCache;
  let locsPool = allLocationsCache;
  let hramuriPool = allHramuriCache;

  const widenSearch = Boolean(q) && (dateMode === "week7" || dateMode === "day");
  document.getElementById("searchWideNotice").classList.toggle("hidden", !widenSearch);

  if (q) {
    const qp = new URLSearchParams({ q });
    const [evRes, locRes, hrRes] = await Promise.all([
      fetch(`/api/evenimente?${qp.toString()}`),
      fetch(`/api/locatii?${qp.toString()}`),
      fetch(`/api/hramuri?${qp.toString()}`),
    ]);
    if (evRes.ok) eventsPool = (await evRes.json()).items || [];
    if (locRes.ok) locsPool = (await locRes.json()).items || [];
    if (hrRes.ok) hramuriPool = (await hrRes.json()).items || [];
  }

  // Filter Events
  const filteredEvents = sortItems(
    eventsPool.filter((e) => {
      if (!passesSpatialFilters(e)) return false;
      if (typeVal !== "Toate" && e.tip !== typeVal) return false;
      if (activeTab === "evenimente" && seasonVal !== "Toate" && e.sezon !== seasonVal) return false;
      if (freeOnly && !stripDiacritics(e.pret_intrare).includes("gratuit")) return false;
      if (confOnly && !stripDiacritics(e.status_data).includes("confirmat") && !stripDiacritics(e.status_data).includes("saptamanal")) return false;

      if (!widenSearch) {
        if (dateMode === "week7" && !eventMatchesWeek7(e)) return false;
        if (dateMode === "day" && selectedDateIso) {
          const d = parseIsoDate(selectedDateIso);
          if (d && !eventMatchesDate(e, d)) return false;
        }
        if (dateMode === "month" && selectedMonthIdx !== null) {
          if (!eventMatchesMonth(e, selectedMonthIdx)) return false;
        }
      }
      return true;
    }),
    false
  );

  // Filter Permanent Locations
  const filteredLocs = sortItems(
    locsPool.filter((loc) => {
      if (!passesSpatialFilters(loc)) return false;
      if (typeVal !== "Toate") {
        // On Plan tab, if user picked an Event type, don't empty locations unless they picked a Location category
        const isLocCat = allLocationsCache.some((x) => x.categorie === typeVal);
        if (activeTab === "locatii" || isLocCat) {
          if (loc.categorie !== typeVal) return false;
        }
      }
      return true;
    }),
    true
  );

  // Filter Hramuri
  const filteredHramuri = hramuriPool.filter((h) => {
    if (regionVal !== "Toate" && h.regiune !== regionVal) return false;
    if (dateMode === "month" && selectedMonthIdx !== null) {
      const mNorm = stripDiacritics(RO_MONTHS[selectedMonthIdx]);
      if (!stripDiacritics(h.luna_principala || h.data_text).includes(mNorm)) return false;
    }
    return true;
  });

  renderHeadingAndResults(filteredEvents, filteredLocs, filteredHramuri, widenSearch);

  if (activeTab !== "hramuri") {
    const mapEvents = activeTab === "locatii" ? [] : filteredEvents;
    const mapLocs = activeTab === "evenimente" ? [] : filteredLocs;
    updateMapPins(mapEvents, mapLocs);
  }
}

function renderHeadingAndResults(events, locs, hramuri, widenSearch) {
  const headingEl = document.getElementById("sectionHeading");
  const summaryEl = document.getElementById("resultsSummary");
  const root = document.getElementById("resultsRoot");
  const emptyEl = document.getElementById("emptyState");

  const radiusTxt = radiusKm > 0 ? ` în raza de ${radiusKm} km` : "";

  if (activeTab === "plan") {
    if (widenSearch) {
      headingEl.innerText = `Rezultate pentru „${document.getElementById("searchInput").value.trim()}”`;
    } else if (dateMode === "day" && selectedDateIso) {
      const d = parseIsoDate(selectedDateIso);
      headingEl.innerText = d ? `Plan pentru ${RO_DAYS_FULL[d.getDay()]}, ${d.getDate()} ${RO_MONTHS[d.getMonth()]}` : "Plan zilnic";
    } else if (dateMode === "month" && selectedMonthIdx !== null) {
      headingEl.innerText = `Evenimente & locuri în ${RO_MONTHS[selectedMonthIdx]}`;
    } else if (dateMode === "all") {
      headingEl.innerText = "Toate experiențele verificate din Moldova";
    } else {
      headingEl.innerText = userCoords.isGps ? "În această săptămână lângă tine" : "În această săptămână în Moldova";
    }

    summaryEl.innerText = `${events.length} evenimente • ${locs.length} crame, pensiuni & obiective deschise${radiusTxt}`;

    if (events.length === 0 && locs.length === 0) {
      root.innerHTML = "";
      emptyEl.classList.remove("hidden");
      return;
    }
    emptyEl.classList.add("hidden");

    const eventsSectionHtml =
      events.length > 0
        ? `
          <section>
            <div class="flex items-center justify-between mb-5">
              <h3 class="text-sm font-bold uppercase tracking-wider text-[#B91C3C] flex items-center gap-2">
                <span class="w-2 h-2 rounded-full bg-[#B91C3C]"></span>
                Evenimente &amp; Târguri (${events.length})
              </h3>
              ${dateMode !== "all" ? `<button onclick="selectDateMode('all')" class="text-xs font-semibold text-stone-500 hover:text-[#141414]">Vezi tot anul →</button>` : ""}
            </div>
            <div class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-6">
              ${events.map(renderEventCard).join("")}
            </div>
          </section>
        `
        : `
          <section class="bg-[#FAF8F5] border border-stone-200 rounded-3xl p-6 flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4">
            <div>
              <div class="text-xs font-bold uppercase tracking-wider text-[#B91C3C]">Zi liniștită pentru festivaluri</div>
              <p class="text-sm text-stone-700 mt-1">Nu sunt festivaluri programate exact în această zi — vezi mai jos <strong>cramele și locurile deschise azi</strong> sau răsfoiește toate evenimentele anului.</p>
            </div>
            <button onclick="selectDateMode('all')" class="px-5 py-2.5 rounded-full bg-[#141414] hover:bg-stone-800 text-white text-xs font-bold shrink-0 transition">
              Vezi tot calendarul anual →
            </button>
          </section>
        `;

    const locsSectionHtml =
      locs.length > 0
        ? `
          <section>
            <div class="flex items-center justify-between mb-5">
              <h3 class="text-sm font-bold uppercase tracking-wider text-emerald-800 flex items-center gap-2">
                <span class="w-2 h-2 rounded-full bg-emerald-700"></span>
                Deschis azi în apropiere — Crame, Pensiuni &amp; Obiective (${locs.length})
              </h3>
              <span class="text-xs text-stone-400">Sortate după distanță</span>
            </div>
            <div class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-6">
              ${locs.map(renderLocationCard).join("")}
            </div>
          </section>
        `
        : "";

    root.innerHTML = eventsSectionHtml + locsSectionHtml;
    return;
  }

  if (activeTab === "evenimente") {
    headingEl.innerText = dateMode === "month" && selectedMonthIdx !== null
      ? `Evenimente & Festivaluri în ${RO_MONTHS[selectedMonthIdx]}`
      : "Evenimente, Festivaluri & Târguri";
    summaryEl.innerText = `${events.length} evenimente verificate${radiusTxt}`;
    if (events.length === 0) {
      root.innerHTML = "";
      emptyEl.classList.remove("hidden");
      return;
    }
    emptyEl.classList.add("hidden");
    root.innerHTML = `<div class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-6">${events.map(renderEventCard).join("")}</div>`;
    return;
  }

  if (activeTab === "locatii") {
    headingEl.innerText = "Crame, Pensiuni & Destinații Autentice";
    summaryEl.innerText = `${locs.length} locații verificate deschise tot anul${radiusTxt}`;
    if (locs.length === 0) {
      root.innerHTML = "";
      emptyEl.classList.remove("hidden");
      return;
    }
    emptyEl.classList.add("hidden");
    root.innerHTML = `<div class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-6">${locs.map(renderLocationCard).join("")}</div>`;
    return;
  }

  // Hramuri
  headingEl.innerText = "Hramuri Urbane Notabile";
  summaryEl.innerText = `${hramuri.length} hramuri documentate în presă`;
  if (hramuri.length === 0) {
    root.innerHTML = "";
    emptyEl.classList.remove("hidden");
    return;
  }
  emptyEl.classList.add("hidden");
  root.innerHTML = `<div class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-6">${hramuri.map(renderHramCard).join("")}</div>`;
}

// ============================================================================
// TRAVLOCALS-STYLE AIRY CARD TEMPLATES
// ============================================================================

function getEventTopBadge(e) {
  const s = stripDiacritics(e.status_data);
  if (s.includes("saptamanal")) {
    return `<span class="px-3 py-1 rounded-full bg-white/95 text-[#141414] text-[11px] font-bold shadow-xs">Săptămânal</span>`;
  }
  if (e.data_start && s.includes("confirmat")) {
    return `<span class="px-3 py-1 rounded-full bg-[#B91C3C] text-white text-[11px] font-bold shadow-xs">✓ Confirmat</span>`;
  }
  return `<span class="px-3 py-1 rounded-full bg-white/95 text-[#141414] text-[11px] font-bold shadow-xs">${escapeHtml(e.luna_principala || e.sezon)}</span>`;
}

function renderEventCard(e) {
  const slugSafe = encodeURIComponent(e.slug);
  const imgSafe = safeUrl(e.imagine_url);
  const km = getItemDistanceKm(e);
  const distTxt = formatDistanceLabel(km);
  const key = `ev-${e.slug}`;

  return `
    <article class="group flex flex-col"
             onmouseenter="highlightMapPin('${escapeHtml(key)}', true)"
             onmouseleave="highlightMapPin('${escapeHtml(key)}', false)">
      <div class="relative aspect-[4/4.2] rounded-2xl overflow-hidden bg-stone-100 mb-3 shadow-xs">
        <a href="/eveniment/${slugSafe}" class="block w-full h-full">
          <img src="${escapeHtml(imgSafe)}" alt="${escapeHtml(e.titlu)}" loading="lazy"
               class="w-full h-full object-cover group-hover:scale-105 transition duration-500">
        </a>
        <div class="pointer-events-none absolute inset-0 bg-gradient-to-t from-black/45 via-transparent to-black/15"></div>

        <div class="absolute top-3 left-3 flex items-center gap-1.5">
          ${getEventTopBadge(e)}
        </div>

        <button type="button" onclick="openQuickPreview('eveniment', '${escapeHtml(e.slug)}')"
                title="Previzualizare rapidă"
                class="absolute top-3 right-3 w-8 h-8 rounded-full bg-white/90 hover:bg-white text-[#141414] flex items-center justify-center shadow-xs transition opacity-90 group-hover:opacity-100">
          <svg class="w-4 h-4" fill="none" stroke="currentColor" stroke-width="2" viewBox="0 0 24 24"><path d="M1 12s4-8 11-8 11 8 11 8-4 8-11 8-11-8-11-8z"/><circle cx="12" cy="12" r="3"/></svg>
        </button>

        ${distTxt ? `<span class="absolute bottom-3 left-3 px-2.5 py-1 rounded-full bg-black/60 backdrop-blur-sm text-white text-[11px] font-semibold">${escapeHtml(distTxt)}</span>` : ""}
      </div>

      <div class="text-[11px] font-bold text-[#B91C3C] uppercase tracking-wide truncate">
        ${escapeHtml(e.tip)} ${e.pret_intrare && stripDiacritics(e.pret_intrare).includes("gratuit") ? "• Gratuit" : ""}
      </div>
      <a href="/eveniment/${slugSafe}" class="block mt-0.5">
        <h3 class="font-bold text-[15px] text-[#141414] group-hover:text-[#B91C3C] transition leading-snug line-clamp-2">
          ${escapeHtml(e.titlu)}
        </h3>
      </a>
      <div class="text-xs text-stone-500 mt-1 line-clamp-1">${escapeHtml(e.data_text)}</div>
      <div class="text-xs text-stone-400 mt-0.5 line-clamp-1">${escapeHtml(e.localitate)}, ${escapeHtml(e.raion)}</div>
    </article>
  `;
}

function renderLocationCard(loc) {
  const slugSafe = encodeURIComponent(loc.slug);
  const imgSafe = safeUrl(loc.imagine_url);
  const km = getItemDistanceKm(loc);
  const distTxt = formatDistanceLabel(km);
  const key = `loc-${loc.slug}`;

  return `
    <article class="group flex flex-col"
             onmouseenter="highlightMapPin('${escapeHtml(key)}', true)"
             onmouseleave="highlightMapPin('${escapeHtml(key)}', false)">
      <div class="relative aspect-[4/4.2] rounded-2xl overflow-hidden bg-stone-100 mb-3 shadow-xs">
        <a href="/locatie/${slugSafe}" class="block w-full h-full">
          <img src="${escapeHtml(imgSafe)}" alt="${escapeHtml(loc.titlu)}" loading="lazy"
               class="w-full h-full object-cover group-hover:scale-105 transition duration-500">
        </a>
        <div class="pointer-events-none absolute inset-0 bg-gradient-to-t from-black/45 via-transparent to-black/15"></div>

        <span class="absolute top-3 left-3 px-3 py-1 rounded-full bg-white/95 text-[#141414] text-[11px] font-bold shadow-xs">
          Deschis azi
        </span>

        <button type="button" onclick="openQuickPreview('locatie', '${escapeHtml(loc.slug)}')"
                title="Previzualizare rapidă"
                class="absolute top-3 right-3 w-8 h-8 rounded-full bg-white/90 hover:bg-white text-[#141414] flex items-center justify-center shadow-xs transition opacity-90 group-hover:opacity-100">
          <svg class="w-4 h-4" fill="none" stroke="currentColor" stroke-width="2" viewBox="0 0 24 24"><path d="M1 12s4-8 11-8 11 8 11 8-4 8-11 8-11-8-11-8z"/><circle cx="12" cy="12" r="3"/></svg>
        </button>

        ${distTxt ? `<span class="absolute bottom-3 left-3 px-2.5 py-1 rounded-full bg-black/60 backdrop-blur-sm text-white text-[11px] font-semibold">${escapeHtml(distTxt)}</span>` : ""}
      </div>

      <div class="text-[11px] font-bold text-emerald-700 uppercase tracking-wide truncate">
        ${escapeHtml(loc.categorie)}
      </div>
      <a href="/locatie/${slugSafe}" class="block mt-0.5">
        <h3 class="font-bold text-[15px] text-[#141414] group-hover:text-emerald-700 transition leading-snug line-clamp-2">
          ${escapeHtml(loc.titlu)}
        </h3>
      </a>
      <div class="text-xs text-stone-500 mt-1 line-clamp-1">${escapeHtml(loc.localitate)} • ${escapeHtml(loc.program_vizita || loc.buget_orientativ || "")}</div>
    </article>
  `;
}

function renderHramCard(h) {
  const imgSafe = safeUrl(h.imagine_url);
  const linkSafe = safeUrl(h.link_oficial);
  const surseHtml = (h.surse_media || [])
    .map(
      (s) =>
        `<a href="${escapeHtml(safeUrl(s.url))}" target="_blank" rel="noopener noreferrer" class="underline text-[#B91C3C] hover:text-[#9F1239]">${escapeHtml(s.publicatie)}</a>`
    )
    .join(" • ");

  return `
    <article class="bg-white rounded-2xl border border-stone-200 overflow-hidden shadow-xs flex flex-col justify-between">
      <div>
        <div class="relative aspect-video bg-stone-100 overflow-hidden">
          <img src="${escapeHtml(imgSafe)}" alt="${escapeHtml(h.titlu)}" loading="lazy" class="w-full h-full object-cover">
          <span class="absolute top-3 left-3 bg-[#141414]/85 text-[#FDE68A] px-3 py-1 rounded-full text-[10px] font-bold">
            Hram Urban Verificat
          </span>
          <span class="absolute top-3 right-3 bg-white/95 text-stone-800 px-2.5 py-1 rounded-full text-[10px] font-bold">
            ${escapeHtml(h.regiune)}
          </span>
        </div>

        <div class="p-5">
          <div class="text-xs font-bold text-[#B91C3C] mb-1">${escapeHtml(h.data_text)}</div>
          <h3 class="font-editorial text-xl text-[#141414] mb-2">${escapeHtml(h.titlu)}</h3>
          <p class="text-xs text-stone-600 mb-3 leading-relaxed">${escapeHtml(h.descriere)}</p>
          <div class="text-[11px] bg-[#FAF8F5] rounded-xl p-3 text-stone-700 border border-stone-200/70">
            <strong>Ce se întâmplă:</strong> ${escapeHtml(h.ce_se_intampla)}
          </div>
        </div>
      </div>

      <div class="px-5 py-3.5 bg-[#FAF8F5] border-t border-stone-200/70 flex items-center justify-between text-[11px]">
        <div class="truncate max-w-[200px] text-stone-500">Surse: ${surseHtml || "Oficial"}</div>
        <a href="${escapeHtml(linkSafe)}" target="_blank" rel="noopener noreferrer" class="font-bold text-[#B91C3C] hover:underline">
          Site oficial ↗
        </a>
      </div>
    </article>
  `;
}

// ============================================================================
// INTERACTIVE LEAFLET MAP (CartoDB Voyager + OSM fallback + GPS Radius)
// ============================================================================

function initMap() {
  if (leafletMap) return;
  const mapEl = document.getElementById("moldovaMap");
  if (!mapEl) return;

  leafletMap = L.map("moldovaMap", { scrollWheelZoom: false }).setView([47.12, 28.72], 8);

  const voyager = L.tileLayer("https://{s}.basemaps.cartocdn.com/rastertiles/voyager/{z}/{x}/{y}{r}.png", {
    maxZoom: 18,
    attribution: "&copy; OpenStreetMap &copy; CARTO",
  });
  voyager.on("tileerror", () => {
    L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
      maxZoom: 18,
      attribution: "&copy; OpenStreetMap",
    }).addTo(leafletMap);
  });
  voyager.addTo(leafletMap);

  mapOverlayLayer = L.layerGroup().addTo(leafletMap);
  mapMarkersLayer = L.layerGroup().addTo(leafletMap);

  leafletMap.on("moveend", () => {
    if (!filterByMapBounds) return;
    clearTimeout(mapMoveTimer);
    mapMoveTimer = setTimeout(applyAndRender, 260);
  });
}

function updateMapPins(events, locs) {
  initMap();
  if (!leafletMap || !mapMarkersLayer) return;

  mapMarkersLayer.clearLayers();
  mapOverlayLayer.clearLayers();
  markerRegistry.clear();

  // Draw user GPS reference marker & radius circle
  if (userCoords.isGps || radiusKm > 0) {
    L.circleMarker([userCoords.lat, userCoords.lng], {
      radius: 7,
      color: "#ffffff",
      fillColor: "#D97706",
      fillOpacity: 1,
      weight: 3,
    })
      .bindTooltip(userCoords.isGps ? "Locația ta GPS" : "Chișinău (referință)")
      .addTo(mapOverlayLayer);

    if (radiusKm > 0) {
      L.circle([userCoords.lat, userCoords.lng], {
        radius: radiusKm * 1000,
        color: "#B91C3C",
        weight: 1.5,
        dashArray: "6 6",
        fillColor: "#B91C3C",
        fillOpacity: 0.06,
      }).addTo(mapOverlayLayer);
    }
  }

  let count = 0;

  events.forEach((e) => {
    if (!e.lat || !e.lng) return;
    count++;
    const km = getItemDistanceKm(e);
    const key = `ev-${e.slug}`;
    const shortTitle = e.titlu.length > 20 ? `${e.titlu.slice(0, 18)}…` : e.titlu;
    const icon = L.divIcon({
      className: "",
      html: `<div class="ct-pin ct-pin-event" data-pin-key="${escapeHtml(key)}">${escapeHtml(shortTitle)}</div>`,
      iconSize: null,
    });
    const marker = L.marker([Number(e.lat), Number(e.lng)], { icon });
    marker.bindPopup(`
      <div style="font-family:'Plus Jakarta Sans',sans-serif">
        <img src="${escapeHtml(safeUrl(e.imagine_url))}" style="width:100%;height:115px;object-fit:cover;display:block">
        <div style="padding:12px">
          <div style="font-size:10px;font-weight:700;color:#B91C3C;text-transform:uppercase">${escapeHtml(e.tip)}</div>
          <div style="font-size:14px;font-weight:700;color:#141414;margin:2px 0 4px;line-height:1.25">${escapeHtml(e.titlu)}</div>
          <div style="font-size:11px;color:#57534E;margin-bottom:8px">${escapeHtml(e.data_text)} • ${escapeHtml(formatDistanceLabel(km))}</div>
          <a href="/eveniment/${encodeURIComponent(e.slug)}" style="font-size:12px;font-weight:700;color:#B91C3C;text-decoration:none">Vezi detalii →</a>
        </div>
      </div>
    `);
    marker.addTo(mapMarkersLayer);
    markerRegistry.set(key, marker);
  });

  locs.forEach((loc) => {
    if (!loc.lat || !loc.lng) return;
    count++;
    const km = getItemDistanceKm(loc);
    const key = `loc-${loc.slug}`;
    const shortTitle = loc.titlu.length > 20 ? `${loc.titlu.slice(0, 18)}…` : loc.titlu;
    const icon = L.divIcon({
      className: "",
      html: `<div class="ct-pin ct-pin-loc" data-pin-key="${escapeHtml(key)}">${escapeHtml(shortTitle)}</div>`,
      iconSize: null,
    });
    const marker = L.marker([Number(loc.lat), Number(loc.lng)], { icon });
    marker.bindPopup(`
      <div style="font-family:'Plus Jakarta Sans',sans-serif">
        <img src="${escapeHtml(safeUrl(loc.imagine_url))}" style="width:100%;height:115px;object-fit:cover;display:block">
        <div style="padding:12px">
          <div style="font-size:10px;font-weight:700;color:#047857;text-transform:uppercase">${escapeHtml(loc.categorie)}</div>
          <div style="font-size:14px;font-weight:700;color:#141414;margin:2px 0 4px;line-height:1.25">${escapeHtml(loc.titlu)}</div>
          <div style="font-size:11px;color:#57534E;margin-bottom:8px">${escapeHtml(loc.localitate)} • ${escapeHtml(formatDistanceLabel(km))}</div>
          <a href="/locatie/${encodeURIComponent(loc.slug)}" style="font-size:12px;font-weight:700;color:#047857;text-decoration:none">Vezi detalii →</a>
        </div>
      </div>
    `);
    marker.addTo(mapMarkersLayer);
    markerRegistry.set(key, marker);
  });

  const pinCountEl = document.getElementById("mapPinCount");
  if (pinCountEl) pinCountEl.innerText = `${count} puncte pe hartă`;
}

function highlightMapPin(key, isActive) {
  const el = document.querySelector(`[data-pin-key="${CSS.escape(key)}"]`);
  if (el) {
    el.classList.toggle("ct-pin-active", isActive);
  }
}

// ============================================================================
// QUICK PREVIEW & PROPOSE MODALS
// ============================================================================

async function openQuickPreview(kind, slug) {
  const endpoint =
    kind === "eveniment"
      ? `/api/evenimente/${encodeURIComponent(slug)}`
      : `/api/locatii/${encodeURIComponent(slug)}`;
  try {
    const res = await fetch(endpoint);
    if (!res.ok) return;
    const item = await res.json();
    const detailPath =
      kind === "eveniment"
        ? `/eveniment/${encodeURIComponent(item.slug)}`
        : `/locatie/${encodeURIComponent(item.slug)}`;
    const bodyText = kind === "eveniment" ? item.cum_a_fost_real : item.ce_merita_vazut;
    const km = getItemDistanceKm(item);

    const surseList = (item.surse_media || [])
      .map(
        (s) =>
          `<li><a href="${escapeHtml(safeUrl(s.url))}" target="_blank" rel="noopener noreferrer" class="text-[#B91C3C] hover:underline font-medium">${escapeHtml(s.titlu)} (${escapeHtml(s.publicatie)}) ↗</a></li>`
      )
      .join("");

    document.getElementById("previewContent").innerHTML = `
      <div class="aspect-video bg-stone-200 overflow-hidden rounded-t-3xl relative">
        <img src="${escapeHtml(safeUrl(item.imagine_url))}" alt="${escapeHtml(item.titlu)}" class="w-full h-full object-cover">
        <div class="absolute bottom-3 left-4 bg-black/65 backdrop-blur-sm text-white text-[10px] px-2.5 py-1 rounded-full">
          Foto: ${escapeHtml(item.imagine_credit)}
        </div>
      </div>
      <div class="p-6 sm:p-7 space-y-4">
        <div>
          <span class="text-[11px] font-bold uppercase tracking-wider text-[#B91C3C]">${escapeHtml(item.tip || item.categorie)}</span>
          <h3 class="font-editorial text-2xl sm:text-3xl text-[#141414] mt-1 leading-tight">${escapeHtml(item.titlu)}</h3>
          <div class="text-xs text-stone-500 mt-1.5">${escapeHtml(item.localitate)}, ${escapeHtml(item.raion)} • ${escapeHtml(formatDistanceLabel(km))}</div>
        </div>

        <div class="bg-[#FAF8F5] border border-stone-200 rounded-2xl p-4 text-xs space-y-1.5">
          <div><strong>Când:</strong> ${escapeHtml(item.data_text || item.program_vizita)}</div>
          ${item.regula_recurenta ? `<div><strong>Recurență:</strong> ${escapeHtml(item.regula_recurenta)}</div>` : ""}
          ${item.ultima_editie_verificata ? `<div><strong>Ultima ediție verificată:</strong> ${escapeHtml(item.ultima_editie_verificata)}</div>` : ""}
          <div><strong>Acces / Buget:</strong> ${escapeHtml(item.pret_intrare || item.buget_orientativ)}</div>
        </div>

        <div class="text-xs sm:text-sm text-stone-700 leading-relaxed space-y-1.5">
          <h4 class="font-bold text-[#141414]">${kind === "eveniment" ? "Cum a fost la edițiile anterioare:" : "Ce merită văzut și făcut aici:"}</h4>
          <p>${escapeHtml(bodyText)}</p>
        </div>

        ${item.ce_gusti ? `<div class="bg-stone-100 rounded-2xl p-3.5 text-xs text-stone-800"><strong>Ce guști aici:</strong> ${escapeHtml(item.ce_gusti)}</div>` : ""}

        ${surseList ? `<div class="text-xs"><h4 class="font-bold text-[#141414] mb-1.5">Surse Media &amp; Linkuri Oficiale:</h4><ul class="space-y-1">${surseList}</ul></div>` : ""}

        <div class="pt-2 flex flex-wrap gap-2">
          <a href="${escapeHtml(detailPath)}" class="flex-1 text-center bg-[#B91C3C] hover:bg-[#9F1239] text-white font-bold py-2.5 px-5 rounded-full text-xs transition">
            Deschide Pagina Completă →
          </a>
          ${kind === "eveniment" ? `<a href="/api/evenimente/${encodeURIComponent(item.slug)}/ics" class="bg-[#FAF8F5] border border-stone-300 hover:bg-stone-100 text-[#141414] font-bold py-2.5 px-4 rounded-full text-xs transition">+ Calendar (.ics)</a>` : ""}
          <a href="https://www.google.com/maps/search/?api=1&query=${encodeURIComponent(`${item.lat},${item.lng}`)}" target="_blank" rel="noopener noreferrer"
             class="bg-[#141414] hover:bg-stone-800 text-white font-bold py-2.5 px-4 rounded-full text-xs transition">
            Google Maps ↗
          </a>
        </div>
      </div>
    `;
    document.getElementById("previewModal").classList.remove("hidden");
  } catch (e) {
    console.error(e);
  }
}

function closePreviewModal() {
  document.getElementById("previewModal").classList.add("hidden");
}

function openProposeModal() {
  document.getElementById("propFeedback").classList.add("hidden");
  document.getElementById("proposeModal").classList.remove("hidden");
}

function closeProposeModal() {
  document.getElementById("proposeModal").classList.add("hidden");
}

async function submitProposal(ev) {
  ev.preventDefault();
  const fb = document.getElementById("propFeedback");
  const payload = {
    tip_entitate: document.getElementById("propTip").value,
    titlu: document.getElementById("propTitlu").value,
    localitate: document.getElementById("propLocalitate").value,
    raion: document.getElementById("propRaion").value,
    data_text: document.getElementById("propData").value,
    link_sursa: document.getElementById("propLink").value,
    descriere: document.getElementById("propDesc").value,
    contact_expeditor: document.getElementById("propContact").value,
  };

  try {
    const res = await fetch("/api/propuneri", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    const out = await res.json();
    if (!res.ok) {
      throw new Error(out.detail ? JSON.stringify(out.detail) : "Eroare la trimitere.");
    }
    fb.className = "p-3 rounded-xl text-xs font-semibold bg-emerald-100 text-emerald-900";
    fb.innerText = "✓ Mulțumim! Propunerea a fost înregistrată pentru verificare editorială.";
    fb.classList.remove("hidden");
    document.getElementById("proposeForm").reset();
  } catch (err) {
    fb.className = "p-3 rounded-xl text-xs font-semibold bg-red-100 text-red-900";
    fb.innerText = `Eroare: ${err.message}`;
    fb.classList.remove("hidden");
  }
}

// ============================================================================
// INIT
// ============================================================================

window.addEventListener("DOMContentLoaded", async () => {
  // Check URL ?q=... param (JSON-LD SearchAction)
  const urlQ = new URLSearchParams(window.location.search).get("q");
  if (urlQ) {
    document.getElementById("searchInput").value = urlQ;
  }

  syncTabButtons();
  updateFilterVisibility();
  syncRadiusUI();

  await Promise.all([fetchStats(), preloadAllData()]);
  renderWeekStrip();
  await applyAndRender();

  // Event listeners
  document.getElementById("searchInput").addEventListener("input", () => {
    clearTimeout(searchTimer);
    searchTimer = setTimeout(applyAndRender, 240);
  });

  ["regionSelect", "typeFilter", "seasonFilter", "freeOnlyCheck", "confirmedOnlyCheck", "sortSelect"].forEach((id) => {
    const el = document.getElementById(id);
    if (el) el.addEventListener("change", applyAndRender);
  });

  const boundsCheck = document.getElementById("mapBoundsCheck");
  if (boundsCheck) {
    boundsCheck.addEventListener("change", (ev) => {
      filterByMapBounds = ev.target.checked;
      applyAndRender();
    });
  }

  // Close modals on backdrop click or Escape
  ["calendarModal", "previewModal", "proposeModal"].forEach((id) => {
    const m = document.getElementById(id);
    if (m) {
      m.addEventListener("click", (ev) => {
        if (ev.target === m) m.classList.add("hidden");
      });
    }
  });
  document.addEventListener("keydown", (ev) => {
    if (ev.key === "Escape") {
      closeCalendarModal();
      closePreviewModal();
      closeProposeModal();
    }
  });
});
