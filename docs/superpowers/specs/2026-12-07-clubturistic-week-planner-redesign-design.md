# ClubTuristic.md — Redesign: Travlocals / Moldova.travel / Afisha-Inspired 7-Day Week Planner & Live Map

**Date:** 2026-12-07
**Status:** Approved (Final visual direction: `clubturistic_ro_md_inspired.png`)
**Scope:** Full frontend redesign of `static/index.html` and `static/js/app.js`, plus visual alignment of `static/detail.html` (keeping `static/admin.html` and all backend APIs intact).

> **Approved Visual Direction:** Full-bleed atmospheric Moldova hero with transparent floating navbar (`Moldova.travel`), centered white floating pill search bar (`Unde / Aproape de mine | Când (7 zile) | Ce cauți | Explorează`) + subtle trust strip (`Travlocals.com`), sticky minimalist typographic 7-day calendar ribbon (`7 lu  8 ma ... 12 sâ  13 du` with weekends in crimson and event dots, inspired by `Afisha.md`) + monthly calendar popover + `Tot anul` + `Hartă interactivă` toggle, airy pure-white 4-column vertical photo card gallery (`Travlocals.com`), and an integrated interactive Leaflet GPS map section with radius controls (`25 / 50 / 100 km / Toată țara`).

---

## 1. Intent & Why

Today, `clubturistic.md` functions as a utilitarian directory: a dark gradient hero without local photography, system fonts, emoji icons, and a flat grid of cards separated from the map by tabs. Visitors cannot quickly answer the most practical question for a Moldovan weekend or upcoming week: **"What is happening in the next 7 days, and what is open near me right now?"**

The redesign transforms `clubturistic.md` into an editorial-grade **7-Day Week Planner + Live Map** tailored for Moldova's tourism, gastronomy, wineries, and festivals—combining instant utility (7-day calendar strip, monthly calendar popover, GPS "Aproape de mine" distance filtering, and a live synchronized map) with warm, authentic Moldovan visual storytelling using the portal's existing 40+ real photographs.

---

## 2. Goals, Non-Goals & Anti-Goals

### Goals
- **7-Day Week Planner first:** A sticky 7-day strip (`Azi`, `Mâine`, + next 5 days, plus `Toate 7 zile` and a full monthly calendar popover) lets visitors plan any day of the upcoming week in one click.
- **Live Split-Screen Map:** Desktop users see the filtered cards and the interactive Leaflet map simultaneously, with two-way sync (card hover highlights pin; pin click previews item; optional "Caută în zona hărții" bounds filter).
- **"Aproape de mine" (Near Me):** One-click browser geolocation calculates real Haversine distance in km for every event and location, allows radius filtering (`25 km`, `50 km`, `100 km`, `Toată Moldova`), and falls back gracefully to Chișinău (`47.0105, 28.8638`) if GPS is declined or unavailable.
- **No dead/empty days:** On mid-week days or off-season dates with no dated festivals, the selected day automatically surfaces active weekly events (e.g., Saturday markets like EcoLocal) and permanently open wineries/guesthouses/attractions nearby (`Deschis azi în apropiere`), plus a shortcut to the next confirmed upcoming events.
- **Elevated Moldovan Editorial Aesthetic:** Warm cream/stone surfaces, wine burgundy & vineyard green accents, editorial serif headings paired with clean sans-serif UI text, real photography, and crisp inline SVG icons instead of raw UI emojis.
- **Cohesive Detail Page:** Align `static/detail.html` typography, palette, and header/footer with the new home page.

### Non-Goals
- No backend database schema changes or new server dependencies.
- No redesign of `static/admin.html` or admin workflows.
- No user accounts, login, or server-side saved itineraries (any client-side calendar export uses the existing `.ics` endpoint).
- No migration to a JS build pipeline (React/Vite/Next.js).

### Anti-Goals
- **Empty planner states:** Showing "0 evenimente" on a Tuesday without surfacing open wineries/places nearby would make the site feel broken.
- **Breaking Cloudflare or local parity:** Any change that breaks `server.py` (FastAPI + SQLite) or `cloudflare/worker.js` (Cloudflare Workers + KV static assets) is unacceptable.
- **Visual clutter:** Keeping the old wall of emoji chips and stacked filter rows on top of a split-screen layout would crush the viewport; controls must be compact and scannable.
- **Breaking SEO or XSS safety:** Must preserve JSON-LD, OpenGraph/Twitter meta tags, canonical URLs, and `escapeHtml()` / `safeUrl()` sanitization.

---

## 3. Constraints

- **Stack:** Vanilla HTML + Tailwind CSS (CDN) + Google Fonts (`Fraunces` + `Plus Jakarta Sans`) + Leaflet 1.9.4 + modular vanilla JS in `static/js/`. No bundler required.
- **Existing API Contract:** Must work exclusively with the existing endpoints:
  - `GET /api/stats`
  - `GET /api/evenimente`
  - `GET /api/locatii`
  - `GET /api/hramuri`
  - `GET /api/harta`
  - `POST /api/propuneri`
  - `GET /eveniment/{slug}` and `GET /locatie/{slug}`
  - Existing `.ics` export endpoint (if present per item)
- **Data Reality (`seed_data.json` / SQLite):**
  - Events carry `lat`, `lng`, `distanta_chisinau_km`, `data_start`, `data_end`, `urmatoarea_data_estimata`, `status_data` (including `"Săptămânal activ"`), `data_text`, `regula_recurenta`, `luna_principala`, `luni_active`, `sezon`, `pret_intrare`, `ce_gusti`, `imagine_url`.
  - Locations (`locatii`) are permanent destinations with `lat`, `lng`, `distanta_chisinau_km`, `categorie`/`tip`, `imagine_url`.
- **Responsive:** Must work cleanly on desktop (`≥1024px` split-screen) and mobile (`<1024px` list view with floating `Hartă / Listă` toggle button).

---

## 4. Approaches Considered

| Approach | Summary | Trade-offs | Decision |
|---|---|---|---|
| **1. Split-Screen Week Planner + Live Map** | Compact editorial header + sticky 7-day strip & monthly calendar popover + 55/45 split-screen (cards left, synchronized Leaflet map right) + GPS "Aproape de mine". Mobile uses a floating List/Map toggle. | Less vertical space for a massive hero banner; requires careful mobile toggle UX. Delivers the fastest "when + where" planning flow. | **Selected** (user choice) |
| **2. Editorial Weekend Magazine + Planner Below** | Full-bleed travel magazine hero, followed vertically by a 7-day planner section, full-width map below, and curated collections. | Strong first visual impression, but users must scroll back and forth between calendar, cards, and map. | Rejected |
| **3. Map-First Discovery App** | Full-screen map immediately on load with floating 7-day strip and slide-over drawer. | Fastest pure map lookup, but feels like a utility map rather than a warm Moldovan travel guide and compresses photography. | Rejected |

---

## 5. Detailed Design (Selected Approach)

### 5.1 Visual System
- **Palette:**
  - Page canvas: Warm Cream `#FAF7F2`
  - Cards & sticky surfaces: Crisp White `#FFFFFF` with subtle border `#E7E2D8`
  - Primary brand / Events accent: Moldovan Wine Burgundy `#7A1C2E` (hover `#631524`)
  - Secondary / Wineries & Nature accent: Vineyard Green `#2D5A3D`
  - Highlight / CTA / GPS accent: Warm Amber `#C87D20`
  - Text: Deep Charcoal `#1C1917` (primary), Warm Muted Stone `#57534E` (secondary)
- **Typography:**
  - Display / Headings: `Fraunces` (serif, optical size, warm editorial character)
  - UI / Body: `Plus Jakarta Sans` (clean, legible with Romanian diacritics `ă â î ș ț`)
- **Iconography:** Consistent 16–18px inline stroke SVG icons (Lucide style) replacing emojis in navigation, filters, badges, and buttons.

### 5.2 Top Navigation & Compact Editorial Banner
- **Sticky Header (`64px`):**
  - Left: `ClubTuristic.md` logo + serif wordmark.
  - Center: Unified search bar (`Caută festivaluri, crame, cireșe, Orhei...`) + **"Aproape de mine"** GPS pill button. Clicking the GPS button requests `navigator.geolocation.getCurrentPosition()`, shows active state (`Lângă tine • 50 km` with inline radius selector `25 / 50 / 100 km / Toată Moldova`), and falls back to Chișinău with a subtle tooltip if denied.
  - Right: `+ Propune` CTA button (opens existing Propose Event modal) and subtle `Admin` icon link.
- **Compact Editorial Welcome Strip (above the sticky planner, scrolls away naturally):**
  - Full-width warm photographic banner (`~160px` desktop height) using `/static/images/butuceni.jpg` with a refined dark-burgundy scrim, editorial headline (*„Descoperă Moldova în următoarele 7 zile”*), and 3 live pills (upcoming events count, open wineries & places count, 100% verified badge).

### 5.3 Sticky 7-Day Week Planner Strip + Monthly Calendar Popover
- Sticks directly below the header (`top: 64px`, `z-30`).
- **Day Pills:**
  - `Toate 7 zile` (default active view on the `Plan 7 Zile` tab showing the full upcoming 7-day window + nearby open places)
  - 7 consecutive day buttons starting from today: e.g., `Azi • 7 Dec`, `Mâine • 8 Dec`, `Mie • 9 Dec`, `Joi • 10 Dec`, `Vin • 11 Dec`, `Sâm • 12 Dec`, `Dum • 13 Dec`.
  - Each day pill displays small dot indicators (burgundy dot if dated/weekly events exist on that day; green dot indicating open places).
  - `Tot anul` pill (or switching directly to the `Evenimente` / `Hramuri` tabs) removes the 7-day date scope so visitors can browse the entire annual catalog regardless of season.
- **Monthly Calendar Button (`Calendar complet`):**
  - Opens a clean popover (or bottom sheet on mobile) displaying a month grid with prev/next month arrows.
  - Days with confirmed, estimated, or weekly events show subtle dots; clicking any date filters to that date, and clicking a month header filters by that entire month.
- **Day-Matching Rules (Client-Side on Loaded Dataset):**
  1. **Exact Dated Events:** `data_start` ≤ selected date ≤ `data_end` (or `data_start === selectedDate` when `data_end` is empty).
  2. **Weekly Recurring Events:** `status_data` contains `săptămânal` / `saptamanal` — matched to the day of week referenced in `data_text` / `regula_recurenta` (defaulting to Saturday for weekend farmers' markets like EcoLocal if "sâmbătă" is present).
  3. **Estimated Events:** `urmatoarea_data_estimata === selectedDate`.
  4. **Permanent Open Places (`locatii`):** Always eligible under the secondary **"Deschis azi în apropiere"** section on any selected day, sorted by distance from the user (or Chișinău).
  5. If a selected day has 0 dated/weekly events, show a compact info strip (*„Nu sunt festivaluri programate exact în această zi — iată cele mai apropiate locuri deschise azi și următoarele evenimente confirmate”*) with a one-click button to jump to the next dated event.

### 5.4 Search, Tab Behavior & Mixed-Entity Filtering *(Architect Calls)*
- **Search (`/?q=...` & search input):** Uses the existing server FTS5 endpoints (`/api/evenimente?q=...`, `/api/locatii?q=...`, `/api/hramuri?q=...`) so Romanian diacritics and synonym expansion (`cirese` → `cireșar`) keep working identically. When a non-empty search query is entered (or loaded from `/?q=...`), the planner automatically widens out of the 7-day window to `Tot anul` (with a subtle indicator pill `Căutare în tot anul • Revino la 7 zile`) so seasonal searches like `"Bostaniada"` in December never return false 0 results.
- **Tab Scoping:**
  - `Plan 7 Zile` *(default)*: Scoped to the active 7-day / calendar selection. Renders **two distinct sections** in the left pane: (1) `Evenimente în această perioadă` and (2) `Deschis azi în apropiere — Crame, Pensiuni & Obiective`, each sorted by the active sort order (`Distanță`, `Dată`, `Recomandate`). Event-only toggles (`Gratuit`, `Doar confirmate`) filter the Events section while leaving `Deschis azi în apropiere` visible. The Category/Type dropdown uses `<optgroup>` to separate Event types and Location categories.
  - `Evenimente`: Defaults to `Tot anul` (shows all seasonal events + retains the `Sezon` filter); selecting a day or month in the strip filters it to that date/month.
  - `Crame & Locuri`: Shows all permanent destinations with distance sorting and category filter (unaffected by the date strip).
  - `Hramuri`: Because `hramuri_notabile` records have no `lat`/`lng` coordinates and link directly to `link_oficial`, selecting `Hramuri` preserves the existing `hramuriNotice` editorial disclaimer, collapses the right-hand map pane so cards expand to full width, and hides map/GPS-radius controls and the mobile `Hartă` toggle.

### 5.5 Split-Screen Workspace (List + Live Map)
- **Layout:**
  - Desktop (`≥1024px`): Two-column split below the sticky week strip: **Left pane (~55%)** scrollable list & filters; **Right pane (~45%)** sticky Leaflet map (`height: calc(100vh - 128px)`).
  - Mobile (`<1024px`): Full-width list view by default + floating bottom pill button **`Hartă (N)` / `Listă`** to toggle to full-height map view while preserving all active filters.
- **Filter Bar (top of left pane):**
  - Segmented tabs: `Plan 7 Zile` (combined), `Evenimente`, `Crame & Locuri`, `Hramuri`.
  - Compact filter pills: Region dropdown, Category/Type dropdown, `Gratuit` toggle, `Doar confirmate` toggle, Sort selector (`Distanță`, `Dată`, `Recomandate`), and `Resetează` link when filters are active.
- **Redesigned Cards:**
  - 2-column grid on desktop inside the left pane (1-column on mobile).
  - 16:10 image with rounded corners, subtle zoom on hover, top-left status/date badge (`Sămbătă • Săptămânal`, `Confirmat`, `Deschis azi`), top-right distance badge (`14 km`).
  - Serif title, locality + region, 1-line `ce_gusti` or short description, and footer row with entry price (`Gratuit` / price) + `Detalii →` link.
  - Clicking a card opens the quick preview modal (or navigates directly to `/eveniment/{slug}` / `/locatie/{slug}` from the modal/link).
- **Live Synchronized Leaflet Map:**
  - Tiles: CartoDB Voyager (`https://{s}.basemaps.cartocdn.com/rastertiles/voyager/{z}/{x}/{y}{r}.png`) for a clean, modern cartographic look, with automatic fallback to standard OpenStreetMap tiles on tile error.
  - Custom markers: Burgundy circle pin for events, Vineyard Green circle pin for wineries/places, pulsing Amber dot + translucent radius circle for the user's GPS location when active.
  - **Interactions:**
    - Hovering a card highlights and elevates the corresponding map marker.
    - Clicking a map marker opens a styled photo popup with title, distance, date, and `Vezi detalii` link.
    - Compact map overlay toggle: `Filtrează după zona hărții` (filters left list to visible map bounds when enabled).

### 5.6 Detail Page (`static/detail.html`) Alignment
- Apply the same Google Fonts (`Fraunces` + `Plus Jakarta Sans`), warm cream canvas (`#FAF7F2`), burgundy/green accents, clean SVG icons, and matching sticky header/footer.
- Keep `window.__INITIAL_ITEM__` server-side injection, JSON-LD, meta tags, and Leaflet detail map untouched in structure.

---

## 6. Left to the Builder

- Exact Tailwind utility classes, spacing tokens, and animation curves.
- Exact inline SVG path definitions for icons.
- Modular organization of JS helpers (whether inside `static/js/app.js` or split into `static/js/planner.js` + `static/js/app.js`).
- Exact Leaflet marker DOM/CSS styling and popup HTML template.
- Debounce timings for search input and map `moveend` bounds filtering.
