#!/usr/bin/env python3
"""Merge new events into events_verified.json.
Reads `events_verified.json` (existing verified events) and `new_events.json`
adds any events whose `id` is not already present, then overwrites
`events_verified.json` with the combined list.
"""
import json, os

workspace = r"C:\\Users\\geo\\OneDrive\\Documents\\clubturistic.md"
verified_path = os.path.join(workspace, "events_verified.json")
new_path = os.path.join(workspace, "new_events.json")

with open(verified_path, "r", encoding="utf-8") as f:
    verified = json.load(f)
with open(new_path, "r", encoding="utf-8") as f:
    new_events = json.load(f)

# Build dict of existing IDs for quick lookup
existing_ids = {ev.get("id") for ev in verified}
merged = verified[:]
for ev in new_events:
    if ev.get("id") not in existing_ids:
        merged.append(ev)

with open(verified_path, "w", encoding="utf-8") as f:
    json.dump(merged, f, ensure_ascii=False, indent=2)
print(f"Merged {len(new_events)} new events; total now {len(merged)}")
