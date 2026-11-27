"""
Multi-agent triage and verification using 3 parallel OpenRouter free-tier models ($0.00).
Reads pending rows (`status='De verificat'`) from `clubturistic.db`, queries 3 independent
free OpenRouter agents in parallel, computes majority verdict, optionally marks majority
`IGNORE` rows in SQLite + re-renders `data/review_queue.md`, and writes `data/openrouter_triage_report.md`.
"""

import argparse
import concurrent.futures
import json
import os
import re
import sqlite3
import sys
import time
import urllib.error
import urllib.request

sys.stdout.reconfigure(encoding="utf-8")

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from apply_review_triage import render_review_queue  # noqa: E402

DB_PATH = os.path.join(BASE_DIR, "clubturistic.db")
KEY_PATH = os.path.join(BASE_DIR, ".openrouter_key")
REPORT_PATH = os.path.join(BASE_DIR, "data", "openrouter_triage_report.md")
OPENROUTER_URL = "https://openrouter.ai/api/v1/chat/completions"

AGENTS = [
    {
        "name": "Tourism Curator",
        "models": ["recursive/flint-v1.0:free", "openrouter/free", "nvidia/nemotron-3.5-super-vl:free"],
    },
    {
        "name": "Moldova Fact & Date Verifier",
        "models": ["baidu/ernie-5.5-flash-preview:free", "openrouter/free", "recursive/flint-v1.0:free"],
    },
    {
        "name": "Duplicate & Relevance Judge",
        "models": ["openrouter/free", "nvidia/nemotron-3.5-super-vl:free", "baidu/ernie-5.5-flash-preview:free"],
    },
]


def load_api_key() -> str:
    if not os.path.exists(KEY_PATH):
        raise FileNotFoundError(f"OpenRouter key file missing: {KEY_PATH}")
    with open(KEY_PATH, "r", encoding="utf-8") as f:
        key = f.read().strip()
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
        raise ValueError("No JSON object found in response")
    return json.loads(m.group(0))


def build_chunk_prompt(existing_compact: list[dict], chunk: list[dict]) -> str:
    return (
        "Classify EVERY item in PENDING_ITEMS for ClubTuristic.md (Moldova tourism, festivals, fairs, "
        "wineries, gastronomy, marathons, family/cultural events & major concerts). Today is 2026-11-24.\n\n"
        "Rules:\n"
        "- IGNORE: non-tourism general news, past events (< 2026-11-24), outbound foreign trips outside "
        "Republic of Moldova, small club/bar DJ nights or crafts classes, static pages, or redundant duplicates "
        "of an already-confirmed event date.\n"
        "- UPDATE_EXISTING: new confirmed dates, schedule additions, or date conflicts for an event in EXISTING_EVENTS.\n"
        "- NEW_EVENT: genuine upcoming Moldovan festivals, fairs, wine/food events, cultural/family events, "
        "marathons, or major concerts not yet in EXISTING_EVENTS.\n\n"
        'Return STRICT JSON ONLY:\n'
        '{"results": [{"id": <int>, "verdict": "NEW_EVENT"|"UPDATE_EXISTING"|"IGNORE", '
        '"clean_title": "<short clean title>", "date": "<YYYY-MM-DD or range>", '
        '"location": "<venue/city>", "category": "<short category>", "reason": "<max 8 words>"}]}\n\n'
        f"EXISTING_EVENTS={json.dumps(existing_compact, ensure_ascii=False)}\n\n"
        f"PENDING_ITEMS={json.dumps(chunk, ensure_ascii=False)}"
    )


def call_openrouter_chunk(agent_name: str, models: list[str], api_key: str, prompt: str, chunk_idx: int) -> dict:
    last_err = ""
    for model_id in models:
        t0 = time.monotonic()
        payload = {
            "model": model_id,
            "max_tokens": 6000,
            "reasoning": {"effort": "low"},
            "messages": [
                {
                    "role": "system",
                    "content": (
                        "You are a strict Moldova tourism & cultural events data curator for ClubTuristic.md. "
                        "Today's date is 2026-11-24. Always respond with valid JSON only, no markdown commentary."
                    ),
                },
                {"role": "user", "content": prompt},
            ],
            "temperature": 0.1,
        }
        req = urllib.request.Request(
            OPENROUTER_URL,
            data=json.dumps(payload).encode("utf-8"),
            headers={
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json",
                "HTTP-Referer": "https://clubturistic.md",
                "X-Title": "ClubTuristic Event Triage",
            },
        )
        try:
            with urllib.request.urlopen(req, timeout=35) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            elapsed = time.monotonic() - t0
            choices = data.get("choices") or []
            if not choices:
                last_err = f"{model_id}: empty choices"
                print(f"TRY|{agent_name}|c{chunk_idx}|{model_id}|{elapsed:.1f}s|empty_choices", flush=True)
                continue
            content = (choices[0].get("message") or {}).get("content") or ""
            parsed = extract_json_payload(content)
            usage = data.get("usage") or {}
            served = data.get("model") or model_id
            print(f"TRY|{agent_name}|c{chunk_idx}|{served}|{elapsed:.1f}s|OK({len(parsed.get('results') or [])})", flush=True)
            return {
                "ok": True,
                "served_model": served,
                "results": parsed.get("results") or [],
                "prompt_tokens": usage.get("prompt_tokens", 0),
                "completion_tokens": usage.get("completion_tokens", 0),
            }
        except urllib.error.HTTPError as e:
            elapsed = time.monotonic() - t0
            err_body = ""
            try:
                err_body = e.read(300).decode("utf-8", "ignore")
            except Exception:
                pass
            last_err = f"{model_id}: HTTP {e.code} {err_body[:120]}"
            print(f"TRY|{agent_name}|c{chunk_idx}|{model_id}|{elapsed:.1f}s|HTTP_{e.code}", flush=True)
        except Exception as e:
            elapsed = time.monotonic() - t0
            last_err = f"{model_id}: {str(e)[:120]}"
            print(f"TRY|{agent_name}|c{chunk_idx}|{model_id}|{elapsed:.1f}s|ERR:{str(e)[:60]}", flush=True)
    return {"ok": False, "error": last_err, "served_model": "", "results": [], "prompt_tokens": 0, "completion_tokens": 0}


def call_openrouter_agent(agent: dict, api_key: str, existing_compact: list[dict], pending_compact: list[dict]) -> dict:
    chunk_size = 12
    chunks = [pending_compact[i:i + chunk_size] for i in range(0, len(pending_compact), chunk_size)]
    all_results: list[dict] = []
    served_models: list[str] = []
    ptok = 0
    ctok = 0
    last_err = ""
    for idx, ch in enumerate(chunks, 1):
        res = call_openrouter_chunk(agent["name"], agent["models"], api_key, build_chunk_prompt(existing_compact, ch), idx)
        if res["ok"] and res["results"]:
            all_results.extend(res["results"])
            if res["served_model"] not in served_models:
                served_models.append(res["served_model"])
            ptok += res["prompt_tokens"]
            ctok += res["completion_tokens"]
        else:
            last_err = res.get("error", "chunk failed")
    return {
        "agent": agent["name"],
        "requested_model": agent["models"][0],
        "served_model": ", ".join(served_models),
        "ok": len(all_results) > 0,
        "error": last_err,
        "results": all_results,
        "prompt_tokens": ptok,
        "completion_tokens": ctok,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="OpenRouter free-agent triage for ClubTuristic.md")
    parser.add_argument("--apply-ignores", action="store_true", help="Mark majority IGNORE items as Ignorat in clubturistic.db")
    args = parser.parse_args()

    api_key = load_api_key()
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        pending_rows = conn.execute(
            """
            SELECT id, sursa_nume, sursa_tip, eveniment_id, eveniment_titlu,
                   titlu_detectat, data_start_detectata, data_end_detectata,
                   data_text_detectat, locatie_detectata, url_sursa
            FROM actualizari_detectate
            WHERE status = 'De verificat'
            ORDER BY id
            """
        ).fetchall()

        existing_rows = conn.execute(
            "SELECT id, titlu, data_start, data_text FROM evenimente ORDER BY id"
        ).fetchall()

        if not pending_rows:
            print("NO_PENDING_ITEMS=0")
            return

        pending_compact = [
            {
                "id": r["id"],
                "source": r["sursa_nume"],
                "existing_event_id": r["eveniment_id"] or "",
                "title": r["titlu_detectat"],
                "date": r["data_start_detectata"] or r["data_text_detectat"] or "",
                "location": r["locatie_detectata"] or "",
                "url": r["url_sursa"],
            }
            for r in pending_rows
        ]
        existing_compact = [
            {"id": r["id"], "title": r["titlu"], "date": r["data_start"] or r["data_text"]}
            for r in existing_rows
        ]

        with concurrent.futures.ThreadPoolExecutor(max_workers=len(AGENTS)) as ex:
            agent_outputs = list(ex.map(lambda ag: call_openrouter_agent(ag, api_key, existing_compact, pending_compact), AGENTS))

        successful = [a for a in agent_outputs if a["ok"] and a["results"]]
        if len(successful) < 2:
            for a in agent_outputs:
                print(f"AGENT_STATUS: {a['agent']} ok={a['ok']} model={a['served_model']} err={a.get('error','')}")
            raise SystemExit(f"Too few OpenRouter agents returned valid JSON ({len(successful)}/3)")

        votes_by_id: dict[int, list[dict]] = {r["id"]: [] for r in pending_rows}
        for a in successful:
            for item in a["results"]:
                try:
                    iid = int(item.get("id"))
                except Exception:
                    continue
                if iid in votes_by_id:
                    v = str(item.get("verdict") or "IGNORE").upper().strip()
                    if v not in ("NEW_EVENT", "UPDATE_EXISTING", "IGNORE"):
                        v = "IGNORE"
                    votes_by_id[iid].append({"agent": a["agent"], "verdict": v, **item})

        row_by_id = {r["id"]: dict(r) for r in pending_rows}
        final_new, final_upd, final_ign = [], [], []

        for iid, row in row_by_id.items():
            vlist = votes_by_id.get(iid, [])
            counts = {"NEW_EVENT": 0, "UPDATE_EXISTING": 0, "IGNORE": 0}
            for x in vlist:
                counts[x["verdict"]] += 1
            # Majority rule (>= 2 of responding agents), tie-break safely toward keeping/reviewing unless >=2 IGNORE
            if counts["IGNORE"] >= 2:
                verdict = "IGNORE"
            elif counts["UPDATE_EXISTING"] >= 2 or (row["eveniment_id"] and counts["UPDATE_EXISTING"] >= 1 and counts["IGNORE"] < 2):
                verdict = "UPDATE_EXISTING"
            elif counts["NEW_EVENT"] >= 2 or (counts["NEW_EVENT"] >= 1 and counts["IGNORE"] < 2):
                verdict = "NEW_EVENT"
            else:
                verdict = "IGNORE"

            pick = next((x for x in vlist if x["verdict"] == verdict), vlist[0] if vlist else {})
            entry = {
                "id": iid,
                "verdict": verdict,
                "votes": f"{counts['NEW_EVENT']}N/{counts['UPDATE_EXISTING']}U/{counts['IGNORE']}I",
                "title": (pick.get("clean_title") or row["titlu_detectat"]).replace("|", "/"),
                "date": (pick.get("date") or row["data_start_detectata"] or row["data_text_detectat"] or "—").replace("|", "/"),
                "location": (pick.get("location") or row["locatie_detectata"] or "Chișinău / Moldova").replace("|", "/"),
                "category": (pick.get("category") or row["sursa_tip"]).replace("|", "/"),
                "reason": (pick.get("reason") or "").replace("|", "/"),
                "existing": row["eveniment_titlu"] or row["eveniment_id"] or "",
                "url": row["url_sursa"],
            }
            if verdict == "NEW_EVENT":
                final_new.append(entry)
            elif verdict == "UPDATE_EXISTING":
                final_upd.append(entry)
            else:
                final_ign.append(entry)

        ignored_applied = 0
        if args.apply_ignores and final_ign:
            ign_ids = [x["id"] for x in final_ign]
            q_marks = ",".join("?" for _ in ign_ids)
            cur = conn.execute(f"UPDATE actualizari_detectate SET status = 'Ignorat' WHERE id IN ({q_marks})", ign_ids)
            ignored_applied = cur.rowcount
            conn.commit()
            render_review_queue(conn)

        os.makedirs(os.path.dirname(REPORT_PATH), exist_ok=True)
        lines = [
            "# OpenRouter Free-Agent Triage Report — ClubTuristic.md",
            "",
            "- **Cost:** `$0.00` (OpenRouter `:free` tier)",
            f"- **Items Evaluated:** {len(pending_rows)} | **New Events:** {len(final_new)} | **Updates/Conflicts:** {len(final_upd)} | **Dismissed (`IGNORE`):** {len(final_ign)} (applied: {ignored_applied})",
            "",
            "## Agents Used",
        ]
        for a in agent_outputs:
            status = f"`{a['served_model']}` ({a['prompt_tokens']}+{a['completion_tokens']} tok)" if a["ok"] else f"FAILED ({a.get('error','')})"
            lines.append(f"- **{a['agent']}:** {status}")

        lines.extend(["", "## Table A — Recommended New Upcoming Moldovan Events", ""])
        if final_new:
            lines.append("| ID | Event | Date | Location | Category | Votes | Source |")
            lines.append("|---:|---|---|---|---|---|---|")
            for x in final_new:
                lines.append(f"| `{x['id']}` | {x['title']} | {x['date']} | {x['location']} | {x['category']} | {x['votes']} | [link]({x['url']}) |")
        else:
            lines.append("_None._")

        lines.extend(["", "## Table B — Updates / Date Conflicts for Existing Events", ""])
        if final_upd:
            lines.append("| ID | Existing Event | Proposed Title / Note | Date | Votes | Source |")
            lines.append("|---:|---|---|---|---|---|")
            for x in final_upd:
                lines.append(f"| `{x['id']}` | {x['existing'] or x['title']} | {x['reason'] or x['title']} | {x['date']} | {x['votes']} | [link]({x['url']}) |")
        else:
            lines.append("_None._")

        lines.extend(["", "## Dismissed by Majority (`IGNORE`)", ""])
        if final_ign:
            lines.append("| ID | Title | Votes | Reason |")
            lines.append("|---:|---|---|---|")
            for x in final_ign:
                lines.append(f"| `{x['id']}` | {x['title'][:80]} | {x['votes']} | {x['reason']} |")
        else:
            lines.append("_None._")

        with open(REPORT_PATH, "w", encoding="utf-8", newline="\n") as f:
            f.write("\n".join(lines) + "\n")

        print(
            f"OPENROUTER_TRIAGE_OK RESPONDING={len(successful)}/3 "
            f"NEW={len(final_new)} UPDATE={len(final_upd)} IGNORE={len(final_ign)} APPLIED_IGNORED={ignored_applied}"
        )
        for a in agent_outputs:
            print(f"AGENT|{a['agent']}|ok={a['ok']}|model={a['served_model']}|items={len(a['results'])}")
    finally:
        conn.close()


if __name__ == "__main__":
    main()
