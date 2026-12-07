#!/usr/bin/env python3
"""Check source URLs in events_verified.json for HTTP 200.
Writes a JSON file mapping each event id to a boolean `match` indicating URL reachable.
Output file: ori_verifier_8_results.json
"""
import json, os, urllib.request, urllib.error

workspace = r"C:\\Users\\geo\\OneDrive\\Documents\\clubturistic.md"
verified_path = os.path.join(workspace, "events_verified.json")
output_path = os.path.join(workspace, "ori_verifier_8_results.json")

with open(verified_path, "r", encoding="utf-8") as f:
    events = json.load(f)

results = []
for ev in events:
    ev_id = ev.get("id", "unknown")
    url = ev.get("website_social") or ev.get("source")
    match = False
    if url:
        try:
            req = urllib.request.Request(url, method="HEAD")
            with urllib.request.urlopen(req, timeout=10) as resp:
                if 200 <= resp.status < 400:
                    match = True
        except Exception:
            match = False
    results.append({"id": ev_id, "match": match, "url": url})

with open(output_path, "w", encoding="utf-8") as f:
    json.dump(results, f, ensure_ascii=False, indent=2)
print(f"Wrote {len(results)} results to {output_path}")