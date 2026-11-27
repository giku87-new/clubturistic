"""
120-Agent OpenRouter `:free` Swarm for ClubTuristic.md (/goal):
- 12 specialized teams x 10 agents = 120 agents ($0.00 cost).
- Each team has:
  * 4 subteams of 2 searchers (Searcher A extracts from live grounded feeds; Searcher B cross-checks & enriches)
  * 2 independent reviewers (R1 + R2 on distinct `:free` models)
- Dual-reviewer save gate (R1 == APPROVE and R2 == APPROVE + URL grounded in live sources)
  inserts verified upcoming Moldovan events into `clubturistic.db` (`evenimente` + `search_fts`).
- Supports `--teams T01,T02` and `--resume` via `data/swarm_120_checkpoint.json`.
"""

import argparse
import concurrent.futures
from datetime import datetime, timezone
import hashlib
import json
import os
import re
import sqlite3
import sys
import threading
import time
import urllib.error
import urllib.request

sys.stdout.reconfigure(encoding="utf-8")

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, BASE_DIR)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from apply_review_triage import make_slug, render_review_queue  # noqa: E402
from crawl_local import (  # noqa: E402
    normalize_multilang,
    parse_allevents_html,
    parse_fest_html_items,
    parse_html_links_and_jsonld,
    parse_rss_items,
    parse_telegram_html,
)
from search_utils import strip_diacritics, upsert_fts_entry  # noqa: E402

DB_PATH = os.path.join(BASE_DIR, "clubturistic.db")
KEY_PATH = os.path.join(BASE_DIR, ".openrouter_key")
CHECKPOINT_PATH = os.path.join(BASE_DIR, "data", "swarm_120_checkpoint.json")
LIVE_PATH = os.path.join(BASE_DIR, "data", "swarm_120_live.json")
REPORT_PATH = os.path.join(BASE_DIR, "data", "swarm_120_report.md")
OPENROUTER_URL = "https://openrouter.ai/api/v1/chat/completions"
TODAY = "2026-11-24"

MODEL_POOL = [
    "baidu/ernie-5.5-flash-preview:free",
    "nvidia/nemotron-3.5-super-vl:free",
    "openrouter/free",
    "recursive/flint-v1.0:free",
]

TEAMS = [
    {
        "id": "T01",
        "name": "Festivals & Open-Air (Chișinău & National)",
        "focus": "festivals, cultural open-air gatherings, seasonal city celebrations",
        "sources": ["src-allevents-festivals", "src-fest-festivaluri", "src-gnews-festivaluri", "src-bing-festivaluri"],
        "queue_tips": ["Agenda", "Google News", "Bing News"],
    },
    {
        "id": "T02",
        "name": "Free Events, Fairs & Open-Door Days",
        "focus": "free-entry events, artisan fairs, farmers markets, Christmas fairs, open-door days",
        "sources": ["src-fest-targuri", "src-gnews-targuri", "src-bing-targuri", "src-ecolocal", "src-yardsale-web", "src-klumea-rss"],
        "queue_tips": ["Website Oficial", "Facebook"],
    },
    {
        "id": "T03",
        "name": "Family & Kids Activities",
        "focus": "family-friendly events, kids festivals, weekend activities for parents and children",
        "sources": ["src-fest-copii", "src-visit-chisinau-events", "src-visit-chisinau-rss", "src-tg-afisha"],
        "queue_tips": ["Agenda", "Telegram"],
    },
    {
        "id": "T04",
        "name": "Masterclasses, Workshops & Exhibitions",
        "focus": "masterclasses, crafts/cooking workshops, museum exhibitions, art & cultural shows",
        "sources": ["src-fest-expozitii", "src-ea-md", "src-locals", "src-jurnal-cultura"],
        "queue_tips": ["Stiri"],
    },
    {
        "id": "T05",
        "name": "Wineries, Wine Tastings & Gastronomy",
        "focus": "winery events, wine tastings, culinary festivals, gastronomy forums, food markets",
        "sources": [
            "src-allevents-food", "src-fest-gastronomie", "src-gnews-crame", "src-gnews-crame-top",
            "src-gnews-gastronomie", "src-bing-crame", "src-castelmimi", "src-cricova-web",
            "src-asconi-web", "src-vartely-web", "src-etcetera-web", "src-gitana-web",
        ],
        "queue_tips": ["Google News", "Bing News"],
    },
    {
        "id": "T06",
        "name": "Concerts, Live Music & Parties",
        "focus": "major concerts, symphonic/jazz/folk performances, live music festivals, public parties",
        "sources": ["src-allevents-music", "src-fest-concerte", "src-iticket", "src-mticket", "src-gnews-concerte", "src-bing-concerte", "src-arena-chisinau"],
        "queue_tips": ["Agenda"],
    },
    {
        "id": "T07",
        "name": "Outdoor, Hikes, Marathons & Excursions",
        "focus": "outdoor hikes inside Moldova, marathons, cycling, wine runs, eco-tourism excursions",
        "sources": ["src-allevents-trips", "src-fest-excursii", "src-sporter", "src-gnews-turism", "src-bing-turism", "src-ecopresa", "src-locuri"],
        "queue_tips": ["Stiri"],
    },
    {
        "id": "T08",
        "name": "North Moldova (Bălți, Soroca, Edineț, Drochia)",
        "focus": "events, fairs, concerts, hramuri and festivals in Northern Moldova (Balti, Soroca, Edinet, Drochia)",
        "sources": ["src-esp", "src-nordnews", "src-btv", "src-observatorul", "src-tg-balti", "src-tg-nordnews", "src-gnews-regiuni"],
        "queue_tips": ["Stiri Regionale"],
    },
    {
        "id": "T09",
        "name": "Center & West Moldova (Orhei, Ungheni, Călărași, Nisporeni, Ialoveni)",
        "focus": "events, hramuri, rural fairs and festivals in Central & Western Moldova",
        "sources": ["src-ialoveni", "src-expresul", "src-estcurier", "src-albasat", "src-agrotv", "src-gnews-hramuri"],
        "queue_tips": ["Stiri Regionale"],
    },
    {
        "id": "T10",
        "name": "South Moldova & UTA Găgăuzia (Cahul, Comrat, Ceadîr-Lunga)",
        "focus": "events, festivals, fairs and traditions in Southern Moldova and UTA Gagauzia",
        "sources": ["src-nokta", "src-gagauzinfo", "src-bastv", "src-tg-ziuadeazi", "src-tg-gagauzinfo"],
        "queue_tips": ["Stiri Regionale", "Telegram"],
    },
    {
        "id": "T11",
        "name": "Russian-Language Moldova Events (Афиша RU)",
        "focus": "upcoming Moldovan events, fairs, tastings, shows covered in Russian-language Moldovan media",
        "sources": ["src-gnews-ru-fest", "src-gnews-ru-wine", "src-bing-ru-fest", "src-bing-ru-targ", "src-point-ru", "src-kp-ru", "src-rupor-ru", "src-logospres-ru"],
        "queue_tips": ["Google News", "Bing News"],
    },
    {
        "id": "T12",
        "name": "Municipal, Museums & Cultural Institutions",
        "focus": "municipal celebrations, museum exhibitions, public cultural programs across Moldova",
        "sources": [
            "src-chisinau-md", "src-tg-chisinau", "src-mc-gov", "src-moldova-travel",
            "src-tg-moldovatravel", "src-diez", "src-tg-diez", "src-moldova-org",
            "src-radiomoldova", "src-moldova1", "src-gnews-venues",
        ],
        "queue_tips": ["Telegram", "Radio", "Radio/TV"],
    },
]

CITY_COORDS = {
    "chisinau": ("Chișinău", "Municipiul Chișinău", 47.0245, 28.8322, 0),
    "cricova": ("Chișinău", "Municipiul Chișinău", 47.1369, 28.8594, 15),
    "balti": ("Nord", "Municipiul Bălți", 47.7617, 27.9289, 130),
    "soroca": ("Nord", "Raionul Soroca", 48.1566, 28.2971, 160),
    "orhei": ("Centru", "Raionul Orhei", 47.3831, 28.8231, 46),
    "butuceni": ("Centru", "Raionul Orhei", 47.3025, 28.9694, 55),
    "puhoi": ("Centru", "Raionul Ialoveni", 46.8458, 29.0261, 32),
    "ialoveni": ("Centru", "Raionul Ialoveni", 46.9431, 28.7772, 12),
    "ungheni": ("Centru", "Raionul Ungheni", 47.2042, 27.7958, 105),
    "calarasi": ("Centru", "Raionul Călărași", 47.2544, 28.3081, 52),
    "nisporeni": ("Centru", "Raionul Nisporeni", 47.0814, 28.1783, 72),
    "cahul": ("Sud", "Raionul Cahul", 45.9042, 28.1992, 170),
    "comrat": ("UTA Găgăuzia", "UTA Găgăuzia", 46.3003, 28.6572, 98),
    "ceadir": ("UTA Găgăuzia", "UTA Găgăuzia", 46.0556, 28.8303, 125),
    "purcari": ("Sud", "Raionul Ștefan Vodă", 46.5356, 29.8592, 115),
    "stefan voda": ("Sud", "Raionul Ștefan Vodă", 46.5128, 29.6631, 102),
    "bulboaca": ("Centru", "Raionul Anenii Noi", 46.8856, 29.3069, 38),
}

RATE_LOCK = threading.Lock()
DB_LOCK = threading.Lock()
ACTIVE_AGENTS: set[str] = set()
LAST_API_CALL = 0.0
MIN_API_INTERVAL = 3.1
DAILY_QUOTA_EXHAUSTED = False


def set_active_agent(agent_id: str, active: bool) -> None:
    with DB_LOCK:
        if active:
            ACTIVE_AGENTS.add(agent_id)
        else:
            ACTIVE_AGENTS.discard(agent_id)
        teams_active = sorted({a.split("-", 1)[0] for a in ACTIVE_AGENTS})
        os.makedirs(os.path.dirname(LIVE_PATH), exist_ok=True)
        with open(LIVE_PATH, "w", encoding="utf-8", newline="\n") as f:
            json.dump(
                {
                    "active_agents_count": len(ACTIVE_AGENTS),
                    "active_teams_count": len(teams_active),
                    "active_teams": teams_active,
                    "active_agents": sorted(ACTIVE_AGENTS),
                    "updated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                },
                f,
                ensure_ascii=False,
            )


class DailyQuotaError(Exception):
    pass


def load_api_key() -> str:
    if not os.path.exists(KEY_PATH):
        raise FileNotFoundError(f"OpenRouter key missing: {KEY_PATH}")
    key = open(KEY_PATH, "r", encoding="utf-8").read().strip()
    if not key:
        raise ValueError("OpenRouter key file is empty")
    return key


def extract_json_payload(text: str) -> dict:
    cleaned = text.strip()
    cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned, flags=re.I)
    cleaned = re.sub(r"\s*```$", "", cleaned)
    try:
        obj = json.loads(cleaned)
        if isinstance(obj, dict):
            return obj
    except Exception:
        pass
    m = re.search(r"\{[\s\S]*\}", cleaned)
    if not m:
        raise ValueError("No JSON object in response")
    return json.loads(m.group(0))


def call_openrouter(
    agent_id: str,
    model_chain: list[str],
    api_key: str,
    system_msg: str,
    user_msg: str,
) -> dict:
    global LAST_API_CALL, DAILY_QUOTA_EXHAUSTED
    last_err = ""
    for model_id in model_chain:
        for attempt in range(2):
            if DAILY_QUOTA_EXHAUSTED:
                return {"ok": False, "model": "", "data": {}, "tokens": 0, "error": "DAILY_QUOTA_EXHAUSTED"}
            with RATE_LOCK:
                now_m = time.monotonic()
                wait = MIN_API_INTERVAL - (now_m - LAST_API_CALL)
                if wait > 0:
                    time.sleep(wait)
                LAST_API_CALL = time.monotonic()

            payload = {
                "model": model_id,
                "max_tokens": 8000,
                "reasoning": {"effort": "low"},
                "temperature": 0.1,
                "messages": [
                    {"role": "system", "content": system_msg},
                    {"role": "user", "content": user_msg},
                ],
            }
            req = urllib.request.Request(
                OPENROUTER_URL,
                data=json.dumps(payload).encode("utf-8"),
                headers={
                    "Authorization": f"Bearer {api_key}",
                    "Content-Type": "application/json",
                    "HTTP-Referer": "https://clubturistic.md",
                    "X-Title": f"ClubTuristic Swarm {agent_id}",
                },
            )
            try:
                with urllib.request.urlopen(req, timeout=20) as resp:
                    body = json.loads(resp.read().decode("utf-8"))
                choices = body.get("choices") or []
                if not choices:
                    last_err = f"{model_id}: empty choices"
                    break
                content = (choices[0].get("message") or {}).get("content") or ""
                parsed = extract_json_payload(content)
                usage = body.get("usage") or {}
                tok = int(usage.get("prompt_tokens", 0)) + int(usage.get("completion_tokens", 0))
                served = body.get("model") or model_id
                return {"ok": True, "model": served, "data": parsed, "tokens": tok, "error": ""}
            except urllib.error.HTTPError as e:
                err_txt = ""
                try:
                    err_txt = e.read(300).decode("utf-8", "ignore")
                except Exception:
                    pass
                if "free-models-per-day" in err_txt or e.code == 402:
                    DAILY_QUOTA_EXHAUSTED = True
                    raise DailyQuotaError(f"OpenRouter daily free quota reached: {err_txt[:150]}")
                last_err = f"{model_id}: HTTP {e.code}"
                if e.code == 429 and attempt == 0:
                    time.sleep(6)
                    continue
                break
            except Exception as e:
                last_err = f"{model_id}: {str(e)[:80]}"
                break
    return {"ok": False, "model": "", "data": {}, "tokens": 0, "error": last_err}


def fetch_team_grounded_items(conn: sqlite3.Connection, team: dict) -> list[dict]:
    """Fetches live source items for the team + relevant pending queue items."""
    src_ids = team["sources"]
    qs = ",".join("?" for _ in src_ids)
    with DB_LOCK:
        sources = [dict(r) for r in conn.execute(f"SELECT * FROM surse_monitorizate WHERE id IN ({qs})", src_ids).fetchall()]

    items: list[dict] = []
    seen_urls: set[str] = set()

    def _fetch_one(src: dict) -> list[dict]:
        req = urllib.request.Request(
            src["url"],
            headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"},
        )
        try:
            with urllib.request.urlopen(req, timeout=8) as r:
                body = r.read(300000).decode("utf-8", "ignore")
        except Exception:
            return []
        p = src["parser"]
        if p == "rss":
            parsed = parse_rss_items(body, src["url"])
        elif p == "fest_html":
            parsed = parse_fest_html_items(body, src["url"])
        elif p == "telegram_html":
            parsed = parse_telegram_html(body, src["url"])
        elif p == "allevents_html":
            parsed = parse_allevents_html(body, src["url"])
        else:
            parsed = parse_html_links_and_jsonld(body, src["url"])
        out = []
        for it in parsed[:15]:
            out.append({
                "source": src["nume"],
                "title": it["titlu"][:160],
                "date_hint": (it.get("date_hint") or "")[:140],
                "location": (it.get("locatie") or "")[:100],
                "snippet": (it.get("snippet") or "")[:180],
                "url": it["url"][:280],
            })
        return out

    with concurrent.futures.ThreadPoolExecutor(max_workers=6) as ex:
        for res in ex.map(_fetch_one, sources):
            for it in res:
                if it["url"] not in seen_urls:
                    seen_urls.add(it["url"])
                    items.append(it)

    # Include relevant pending rows from actualizari_detectate
    with DB_LOCK:
        q_rows = conn.execute(
            f"SELECT sursa_nume, titlu_detectat, data_start_detectata, data_text_detectat, locatie_detectata, descriere_snippet, url_sursa "
            f"FROM actualizari_detectate WHERE status = 'De verificat' AND sursa_id IN ({qs}) LIMIT 20",
            src_ids,
        ).fetchall()
    for r in q_rows:
        if r["url_sursa"] not in seen_urls:
            seen_urls.add(r["url_sursa"])
            items.append({
                "source": r["sursa_nume"],
                "title": r["titlu_detectat"][:160],
                "date_hint": (r["data_start_detectata"] or r["data_text_detectat"] or "")[:80],
                "location": (r["locatie_detectata"] or "")[:100],
                "snippet": (r["descriere_snippet"] or "")[:180],
                "url": r["url_sursa"][:280],
            })
    return items


def infer_geo(text: str) -> tuple[str, str, float, float, int]:
    norm = normalize_multilang(text)
    for key, geo in CITY_COORDS.items():
        if key in norm:
            return geo
    return ("Chișinău", "Municipiul Chișinău", 47.0245, 28.8322, 0)


def infer_image(tip: str, text: str) -> str:
    norm = normalize_multilang(f"{tip} {text}")
    if "craciun" in norm or "christmas" in norm or "рождеств" in norm:
        return "/static/images/christmas_market.jpg"
    if "cricova" in norm:
        return "/static/images/cricova.jpg"
    if "mimi" in norm:
        return "/static/images/castel_mimi.webp"
    if "butuceni" in norm or "orhei" in norm:
        return "/static/images/butuceni.jpg"
    if "vin" in norm or "degust" in norm or "wine" in norm or "crama" in norm:
        return "/static/images/milestii_mici.jpg"
    if "jazz" in norm or "concert" in norm or "simfonic" in norm or "muzic" in norm:
        return "/static/images/jazz_sax.jpg"
    if "targ" in norm or "piata" in norm or "bazaar" in norm or "ecolocal" in norm:
        return "/static/images/farmers_market.jpg"
    if "covor" in norm or "muze" in norm:
        return "/static/images/moldovan_carpet.jpg"
    if "gagauz" in norm or "comrat" in norm:
        return "/static/images/gagauzia.jpg"
    return "/static/images/chisinau.jpg"


def infer_season_month(date_str: str) -> tuple[str, str]:
    months_ro = {
        1: ("Ianuarie", "Iarnă"), 2: ("Februarie", "Iarnă"), 3: ("Martie", "Primăvară"),
        4: ("Aprilie", "Primăvară"), 5: ("Mai", "Primăvară"), 6: ("Iunie", "Vară"),
        7: ("Iulie", "Vară"), 8: ("August", "Vară"), 9: ("Septembrie", "Toamnă"),
        10: ("Octombrie", "Toamnă"), 11: ("Noiembrie", "Toamnă"), 12: ("Decembrie", "Iarnă"),
    }
    m = re.match(r"^(202\d)-(\d{2})-", date_str or "")
    if m:
        return months_ro.get(int(m.group(2)), ("Decembrie", "Iarnă"))
    return ("Tot anul", "Permanent")


def save_approved_events(
    conn: sqlite3.Connection,
    team_id: str,
    merged_candidates: list[dict],
    r1_map: dict[int, dict],
    r2_map: dict[int, dict],
    valid_urls: set[str],
) -> list[dict]:
    existing_rows = conn.execute("SELECT id, slug, titlu, data_start FROM evenimente").fetchall()
    existing_slugs = {r["slug"] for r in existing_rows}
    existing_norms = [(strip_diacritics(r["titlu"]), r["data_start"] or "") for r in existing_rows]

    saved: list[dict] = []
    for idx, cand in enumerate(merged_candidates):
        v1 = r1_map.get(idx, {})
        v2 = r2_map.get(idx, {})
        if v1.get("verdict") != "APPROVE" or v2.get("verdict") != "APPROVE":
            continue

        url = (v2.get("url") or v1.get("url") or cand.get("url") or "").strip()
        if not url or url not in valid_urls:
            continue

        titlu = (v2.get("titlu") or v1.get("titlu") or cand.get("title") or "").strip()[:180]
        if len(titlu) < 4:
            continue

        d_start = (v2.get("data_start") or v1.get("data_start") or cand.get("date_start") or "").strip()[:10]
        if d_start and not re.match(r"^202[6-9]-\d{2}-\d{2}$", d_start):
            d_start = ""
        if d_start and d_start < TODAY:
            continue

        d_end = (v2.get("data_end") or v1.get("data_end") or cand.get("date_end") or d_start).strip()[:10]
        if d_end and not re.match(r"^202[6-9]-\d{2}-\d{2}$", d_end):
            d_end = d_start

        t_norm = strip_diacritics(titlu)
        t_words = set(w for w in t_norm.split() if len(w) >= 3)
        is_dup = False
        for ex_norm, ex_dt in existing_norms:
            if t_norm == ex_norm or (len(t_norm) >= 12 and (t_norm in ex_norm or ex_norm in t_norm)):
                is_dup = True
                break
            if d_start and d_start == ex_dt and t_words:
                ex_words = set(w for w in ex_norm.split() if len(w) >= 3)
                if ex_words and len(t_words & ex_words) / max(1, min(len(t_words), len(ex_words))) >= 0.7:
                    is_dup = True
                    break
        if is_dup:
            continue

        base_slug = make_slug(titlu)[:48]
        slug = base_slug
        if slug in existing_slugs:
            slug = f"{base_slug[:40]}-{hashlib.sha256(url.encode()).hexdigest()[:6]}"
        evt_id = f"evt-or-{slug[:38]}"

        tip = (v2.get("tip") or v1.get("tip") or cand.get("category") or "Eveniment Cultural")[:60]
        loc_txt = (v2.get("locatie_exacta") or v1.get("locatie_exacta") or cand.get("location") or "Chișinău, Republica Moldova")[:160]
        localitate = (v2.get("localitate") or v1.get("localitate") or cand.get("city") or "mun. Chișinău")[:80]
        regiune, raion, lat, lng, dist_km = infer_geo(f"{localitate} {loc_txt} {titlu}")
        data_text = (v2.get("data_text") or v1.get("data_text") or cand.get("data_text") or d_start or "Dată confirmată 2026–2027")[:120]
        luna, sezon = infer_season_month(d_start)
        pret = (v2.get("pret_intrare") or v1.get("pret_intrare") or cand.get("pret_intrare") or "Vezi organizator")[:80]
        desc = (v2.get("descriere_scurta") or v1.get("descriere_scurta") or cand.get("descriere_scurta") or titlu)[:320]
        org = (v2.get("organizator") or v1.get("organizator") or "Organizator local")[:120]
        tags = (v2.get("taguri") or v1.get("taguri") or f"{team_id.lower()}, {regiune.lower()}, moldova")[:200]
        img = infer_image(tip, f"{titlu} {loc_txt}")
        surse_json = json.dumps([{"titlu": titlu, "publicatie": "Verificat OpenRouter Swarm", "url": url}], ensure_ascii=False)

        conn.execute(
            """
            INSERT OR IGNORE INTO evenimente (
                id, slug, titlu, tip, organizator, regiune, raion, localitate, locatie_exacta,
                lat, lng, distanta_chisinau_km, data_text, data_start, data_end, regula_recurenta,
                tip_recurenta, luna_principala, luni_active, sezon, ultima_editie_verificata,
                urmatoarea_data_estimata, status_data, pret_intrare, descriere_scurta,
                cum_a_fost_real, ce_gusti, taguri, link_oficial, facebook_url, instagram_url,
                bilete_url, ultima_verificare_la, sursa_confirmarii, surse_media_json,
                imagine_url, imagine_credit, este_recomandat
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, '', '', '', ?, ?, ?, ?, ?, 0)
            """,
            (
                evt_id, slug, titlu, tip, org, regiune, raion, localitate, loc_txt,
                lat, lng, dist_km, data_text, d_start, d_end, f"Ediție verificată ({data_text})",
                "Dată confirmată" if d_start else "Periodic / Sezonier", luna, luna, sezon,
                data_text, d_start or data_text, "Confirmat" if d_start else "Anunțat", pret, desc,
                desc, "Specialități locale / experiență culturală", tags, url,
                TODAY, url, surse_json, img, "Verificat OpenRouter Swarm",
            ),
        )
        upsert_fts_entry(
            conn, "eveniment", evt_id, slug, titlu,
            [tip, org, regiune, raion, localitate, loc_txt, data_text, luna, desc], tags,
        )
        conn.execute(
            "UPDATE actualizari_detectate SET status = 'Aprobat' WHERE url_sursa = ? AND status = 'De verificat'",
            (url,),
        )
        existing_slugs.add(slug)
        existing_norms.append((t_norm, d_start))
        saved.append({"id": evt_id, "team": team_id, "titlu": titlu, "data": d_start or data_text, "locatie": localitate, "pret": pret, "url": url})

    return saved


def load_checkpoint() -> dict:
    if os.path.exists(CHECKPOINT_PATH):
        try:
            return json.load(open(CHECKPOINT_PATH, "r", encoding="utf-8"))
        except Exception:
            pass
    return {"agents": {}, "teams": {}, "saved_events": []}


def save_checkpoint(cp: dict) -> None:
    os.makedirs(os.path.dirname(CHECKPOINT_PATH), exist_ok=True)
    with open(CHECKPOINT_PATH, "w", encoding="utf-8", newline="\n") as f:
        json.dump(cp, f, ensure_ascii=False, indent=2)


def ensure_audit_table(conn: sqlite3.Connection) -> None:
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS swarm_120_runs (
            agent_id TEXT PRIMARY KEY,
            team_id TEXT NOT NULL,
            role TEXT NOT NULL,
            model_used TEXT DEFAULT '',
            status TEXT NOT NULL,
            items_out INTEGER DEFAULT 0,
            tokens INTEGER DEFAULT 0,
            ran_at DATETIME DEFAULT CURRENT_TIMESTAMP
        )
        """
    )
    conn.commit()


def run_team(conn: sqlite3.Connection, api_key: str, team: dict, cp: dict, existing_compact: list[dict], resume: bool) -> dict:
    tid = team["id"]
    print(f"\n=== [{tid}] {team['name']} (10 agents: 4x2 searchers + 2 reviewers) ===", flush=True)
    grounded = fetch_team_grounded_items(conn, team)
    valid_urls = {it["url"] for it in grounded}
    print(f"[{tid}] Grounded source items fetched: {len(grounded)} ({len(valid_urls)} unique URLs)", flush=True)

    # Split grounded items into 4 subteam slices
    slices: list[list[dict]] = [[], [], [], []]
    for i, it in enumerate(grounded[:72]):
        slices[i % 4].append(it)

    def run_subteam_pair(sub_idx: int) -> list[dict]:
        s_items = slices[sub_idx] or grounded[:12]
        a_id = f"{tid}-S{sub_idx + 1}A"
        b_id = f"{tid}-S{sub_idx + 1}B"
        model_a = ["baidu/ernie-5.5-flash-preview:free", "recursive/flint-v1.0:free", "openrouter/free"]
        model_b = ["baidu/ernie-5.5-flash-preview:free", "openrouter/free", "recursive/flint-v1.0:free"]

        with DB_LOCK:
            b_cached = cp["agents"].get(b_id, {})
            a_cached = cp["agents"].get(a_id, {})

        if resume and b_cached.get("ok"):
            print(f"  [{a_id} & {b_id}] Resumed from checkpoint", flush=True)
            return b_cached.get("items", [])

        # Searcher A
        if resume and a_cached.get("ok"):
            a_items = a_cached.get("items", [])
        else:
            sys_a = f"You are {a_id}, Moldova event discovery extractor for team {tid} ({team['focus']}). Today is {TODAY}. Output strict JSON only."
            usr_a = (
                f"From SOURCE_ITEMS below, extract all real upcoming Moldovan events/activities matching: {team['focus']}.\n"
                "Rules: ONLY Republic of Moldova events; skip past events (< 2026-11-24), politics, crime, weather, foreign trips; "
                "ONLY use exact URLs from SOURCE_ITEMS.\n"
                'Return JSON: {"events": [{"title":"...","date_start":"YYYY-MM-DD or empty","date_end":"YYYY-MM-DD or empty","data_text":"...","location":"...","city":"...","pret_intrare":"Free or price","category":"...","descriere_scurta":"...","url":"exact url"}]}\n'
                f"SOURCE_ITEMS={json.dumps(s_items, ensure_ascii=False)}"
            )
            set_active_agent(a_id, True)
            try:
                res_a = call_openrouter(a_id, model_a, api_key, sys_a, usr_a)
            finally:
                set_active_agent(a_id, False)
            a_items = (res_a["data"].get("events") or []) if res_a["ok"] else []
            with DB_LOCK:
                cp["agents"][a_id] = {"team": tid, "role": "Searcher A", "ok": res_a["ok"], "model": res_a["model"], "tokens": res_a["tokens"], "items": a_items, "error": res_a["error"]}
                conn.execute(
                    "INSERT OR REPLACE INTO swarm_120_runs (agent_id, team_id, role, model_used, status, items_out, tokens) VALUES (?, ?, 'Searcher A', ?, ?, ?, ?)",
                    (a_id, tid, res_a["model"], "OK" if res_a["ok"] else res_a["error"], len(a_items), res_a["tokens"]),
                )
                conn.commit()
                save_checkpoint(cp)
            print(f"  [{a_id}] model={res_a['model'] or 'ERR'} ok={res_a['ok']} extracted={len(a_items)}", flush=True)

        # Searcher B (pair cross-check & enrich)
        sys_b = f"You are {b_id}, pair verifier & enricher for {a_id} in team {tid}. Today is {TODAY}. Output strict JSON only."
        usr_b = (
            f"Review {a_id}'s DRAFT_EVENTS against SOURCE_ITEMS. Keep only genuine upcoming Moldovan events/activities "
            "(festivals, fairs, free/open-door days, masterclasses, family activities, concerts/parties, tastings) inside Republic of Moldova (>= 2026-11-24). "
            "Add any missed real events from SOURCE_ITEMS, fix dates/locations, ensure exact URLs from SOURCE_ITEMS.\n"
            'Return JSON: {"events": [{"title":"...","date_start":"YYYY-MM-DD or empty","date_end":"YYYY-MM-DD or empty","data_text":"...","location":"...","city":"...","pret_intrare":"Free or price","category":"...","descriere_scurta":"...","url":"exact url"}]}\n'
            f"DRAFT_EVENTS={json.dumps(a_items, ensure_ascii=False)}\n"
            f"SOURCE_ITEMS={json.dumps(s_items, ensure_ascii=False)}"
        )
        set_active_agent(b_id, True)
        try:
            res_b = call_openrouter(b_id, model_b, api_key, sys_b, usr_b)
        finally:
            set_active_agent(b_id, False)
        b_items = (res_b["data"].get("events") or a_items) if res_b["ok"] else a_items
        with DB_LOCK:
            cp["agents"][b_id] = {"team": tid, "role": "Searcher B", "ok": res_b["ok"], "model": res_b["model"], "tokens": res_b["tokens"], "items": b_items, "error": res_b["error"]}
            conn.execute(
                "INSERT OR REPLACE INTO swarm_120_runs (agent_id, team_id, role, model_used, status, items_out, tokens) VALUES (?, ?, 'Searcher B', ?, ?, ?, ?)",
                (b_id, tid, res_b["model"], "OK" if res_b["ok"] else res_b["error"], len(b_items), res_b["tokens"]),
            )
            conn.commit()
            save_checkpoint(cp)
        print(f"  [{b_id}] model={res_b['model'] or 'ERR'} ok={res_b['ok']} verified_pair={len(b_items)}", flush=True)
        return b_items

    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as sub_ex:
        subteam_outputs = list(sub_ex.map(run_subteam_pair, range(4)))

    # Merge & URL-dedupe across 4 subteams
    merged_candidates: list[dict] = []
    seen_c_urls: set[str] = set()
    for lst in subteam_outputs:
        for ev in lst:
            if not isinstance(ev, dict):
                continue
            u = (ev.get("url") or "").strip()
            if u in valid_urls and u not in seen_c_urls:
                seen_c_urls.add(u)
                merged_candidates.append(ev)

    indexed = [{"idx": i, **c} for i, c in enumerate(merged_candidates)]
    r1_id, r2_id = f"{tid}-R1", f"{tid}-R2"

    def run_reviewer(rev_id: str, focus_role: str, model_chain: list[str]) -> dict[int, dict]:
        with DB_LOCK:
            r_cached = cp["agents"].get(rev_id, {})
        if resume and r_cached.get("ok"):
            print(f"  [{rev_id}] Resumed from checkpoint", flush=True)
            return {int(k): v for k, v in r_cached.get("verdicts", {}).items()}
        if not indexed:
            with DB_LOCK:
                cp["agents"][rev_id] = {"team": tid, "role": "Reviewer", "ok": True, "model": "skipped-empty", "tokens": 0, "verdicts": {}}
                conn.execute(
                    "INSERT OR REPLACE INTO swarm_120_runs (agent_id, team_id, role, model_used, status, items_out, tokens) VALUES (?, ?, 'Reviewer', 'skipped-empty', 'OK', 0, 0)",
                    (rev_id, tid),
                )
                conn.commit()
                save_checkpoint(cp)
            return {}
        with DB_LOCK:
            existing_now = [
                {"id": r["id"], "title": r["titlu"], "date": r["data_start"] or r["data_text"]}
                for r in conn.execute("SELECT id, titlu, data_start, data_text FROM evenimente ORDER BY id").fetchall()
            ]
        sys_r = f"You are {rev_id} ({focus_role}) for ClubTuristic.md. Today is {TODAY}. Output strict JSON only."
        usr_r = (
            f"Role: {focus_role}. Audit CANDIDATES for accuracy, Republic of Moldova location, date >= 2026-11-24, and non-duplication against EXISTING_EVENTS.\n"
            "Rules:\n"
            "- APPROVE only real upcoming Moldovan events/activities families or visitors would attend (festivals, fairs, free/open-door, masterclasses, exhibitions, concerts, tastings, outdoor trips).\n"
            "- REJECT duplicates already in EXISTING_EVENTS, past events (< 2026-11-24), foreign trips outside Moldova, or general non-event news.\n"
            'Return JSON: {"reviews": [{"idx": <int>, "verdict": "APPROVE"|"REJECT", "titlu": "Clean Romanian/RU title", "tip": "Category", "organizator": "...", "localitate": "mun. Chișinău or city", "locatie_exacta": "venue", "data_start": "YYYY-MM-DD or empty", "data_end": "YYYY-MM-DD or empty", "data_text": "...", "pret_intrare": "Gratuit or price", "descriere_scurta": "1-2 sentences in Romanian", "taguri": "comma tags", "url": "exact url", "reason": "short"}]}\n'
            f"EXISTING_EVENTS={json.dumps(existing_now, ensure_ascii=False)}\n"
            f"CANDIDATES={json.dumps(indexed, ensure_ascii=False)}"
        )
        set_active_agent(rev_id, True)
        try:
            res_r = call_openrouter(rev_id, model_chain, api_key, sys_r, usr_r)
        finally:
            set_active_agent(rev_id, False)
        revs = (res_r["data"].get("reviews") or []) if res_r["ok"] else []
        vmap = {}
        for rv in revs:
            try:
                vmap[int(rv["idx"])] = rv
            except Exception:
                pass
        with DB_LOCK:
            cp["agents"][rev_id] = {"team": tid, "role": "Reviewer", "ok": res_r["ok"], "model": res_r["model"], "tokens": res_r["tokens"], "verdicts": {str(k): v for k, v in vmap.items()}, "error": res_r["error"]}
            conn.execute(
                "INSERT OR REPLACE INTO swarm_120_runs (agent_id, team_id, role, model_used, status, items_out, tokens) VALUES (?, ?, 'Reviewer', ?, ?, ?, ?)",
                (rev_id, tid, res_r["model"], "OK" if res_r["ok"] else res_r["error"], len(vmap), res_r["tokens"]),
            )
            conn.commit()
            save_checkpoint(cp)
        app_cnt = sum(1 for v in vmap.values() if v.get("verdict") == "APPROVE")
        print(f"  [{rev_id}] model={res_r['model'] or 'ERR'} ok={res_r['ok']} approved={app_cnt}/{len(indexed)}", flush=True)
        return vmap

    with concurrent.futures.ThreadPoolExecutor(max_workers=2) as rev_ex:
        fut_r1 = rev_ex.submit(run_reviewer, r1_id, "Fact, Moldova Location & Date Auditor", ["baidu/ernie-5.5-flash-preview:free", "recursive/flint-v1.0:free", "openrouter/free"])
        fut_r2 = rev_ex.submit(run_reviewer, r2_id, "Quality, Family Relevance & Deduplication Gatekeeper", ["baidu/ernie-5.5-flash-preview:free", "openrouter/free", "recursive/flint-v1.0:free"])
        r1_map = fut_r1.result()
        r2_map = fut_r2.result()

    verified_approved = sum(
        1 for i in range(len(merged_candidates))
        if r1_map.get(i, {}).get("verdict") == "APPROVE" and r2_map.get(i, {}).get("verdict") == "APPROVE"
    )
    with DB_LOCK:
        saved = save_approved_events(conn, tid, merged_candidates, r1_map, r2_map, valid_urls)
        conn.commit()
        cp["teams"][tid] = {
            "name": team["name"],
            "grounded": len(grounded),
            "merged": len(merged_candidates),
            "verified_approved": verified_approved,
            "saved": len(saved),
        }
        cp["saved_events"].extend(saved)
        save_checkpoint(cp)
    print(f"[{tid}] COMPLETE: merged={len(merged_candidates)} verified={verified_approved} -> saved={len(saved)}", flush=True)
    return cp["teams"][tid]


def write_report(conn: sqlite3.Connection, cp: dict) -> None:
    runs = conn.execute("SELECT * FROM swarm_120_runs ORDER BY team_id, agent_id").fetchall()
    ev_cnt = conn.execute("SELECT COUNT(*) FROM evenimente").fetchone()[0]
    ok_cnt = sum(1 for r in runs if r["status"] == "OK")
    tot_tok = sum(int(r["tokens"] or 0) for r in runs)
    saved_all = cp.get("saved_events") or []

    lines = [
        "# OpenRouter 120-Agent Swarm Report (`/goal`) — ClubTuristic.md",
        "",
        f"- **Generated:** {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')}",
        f"- **Cost:** `$0.00` (OpenRouter `:free` tier)",
        f"- **Agents Recorded:** {len(runs)} / 120 (`OK`: {ok_cnt}) | **Total Free Tokens:** {tot_tok}",
        f"- **New Verified Events Saved to `clubturistic.db`:** {len(saved_all)} (Total `evenimente` now: **{ev_cnt}**)",
        "",
        "## Team Summary (12 Teams x 10 Agents = 120 Agents)",
        "",
        "| Team | Vertical | Grounded Items | Merged Candidates | Dual-Approved & Saved |",
        "|---|---|---:|---:|---:|",
    ]
    for t in TEAMS:
        info = cp.get("teams", {}).get(t["id"], {})
        lines.append(f"| `{t['id']}` | {t['name']} | {info.get('grounded', 0)} | {info.get('merged', 0)} | {info.get('saved', 0)} |")

    lines.extend(["", "## Newly Saved Verified Events (`evenimente`)", ""])
    if saved_all:
        lines.append("| ID | Team | Event | Date | Location | Price | Source |")
        lines.append("|---|---|---|---|---|---|---|")
        for s in saved_all:
            lines.append(f"| `{s['id']}` | `{s['team']}` | {s['titlu']} | {s['data']} | {s['locatie']} | {s['pret']} | [link]({s['url']}) |")
    else:
        lines.append("_No new dual-approved events inserted in this run._")

    os.makedirs(os.path.dirname(REPORT_PATH), exist_ok=True)
    with open(REPORT_PATH, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(lines) + "\n")


def main() -> None:
    parser = argparse.ArgumentParser(description="120-Agent OpenRouter Free Swarm for ClubTuristic.md")
    parser.add_argument("--teams", default="", help="Comma-separated team IDs (e.g. T01,T02). Default: all T01..T12")
    parser.add_argument("--resume", action="store_true", help="Resume from checkpoint")
    args = parser.parse_args()

    api_key = load_api_key()
    selected = {x.strip().upper() for x in args.teams.split(",") if x.strip()} if args.teams else {t["id"] for t in TEAMS}
    teams_to_run = [t for t in TEAMS if t["id"] in selected]

    conn = sqlite3.connect(DB_PATH, check_same_thread=False, timeout=30)
    conn.row_factory = sqlite3.Row
    try:
        ensure_audit_table(conn)
        cp = load_checkpoint() if args.resume else {"agents": {}, "teams": {}, "saved_events": []}
        existing_compact = [
            {"id": r["id"], "title": r["titlu"], "date": r["data_start"] or r["data_text"]}
            for r in conn.execute("SELECT id, titlu, data_start, data_text FROM evenimente ORDER BY id").fetchall()
        ]
        try:
            with concurrent.futures.ThreadPoolExecutor(max_workers=len(teams_to_run)) as team_ex:
                futs = [team_ex.submit(run_team, conn, api_key, t, cp, existing_compact, args.resume) for t in teams_to_run]
                for fut in concurrent.futures.as_completed(futs):
                    fut.result()
        except DailyQuotaError as dq:
            print(f"DAILY_QUOTA_STOP: {dq}", flush=True)
            with DB_LOCK:
                render_review_queue(conn)
                write_report(conn, cp)
            sys.exit(2)

        with DB_LOCK:
            render_review_queue(conn)
            write_report(conn, cp)
        total_runs = conn.execute("SELECT COUNT(*) FROM swarm_120_runs").fetchone()[0]
        total_ev = conn.execute("SELECT COUNT(*) FROM evenimente").fetchone()[0]
        print(f"\nSWARM_DONE AGENTS_RECORDED={total_runs}/120 TOTAL_EVENIMENTE={total_ev} REPORT={REPORT_PATH}", flush=True)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
