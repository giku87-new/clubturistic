# Agents Pipeline for Family‑Friendly Open‑Door Events

## Overview
This document captures the multi‑agent workflow designed to discover, verify, and curate family‑friendly open‑door events (festivals, fairs, museum open days, etc.). The Antigravity GPT model acts as the final coordinator and judge.

## Pipeline Steps
1. **Event‑Searcher** – Broad web search to collect raw event data. Output: `events_raw.json`.
2. **Fact‑Checker** – Validates each event’s name, location, and date against the source URL. Output: `events_verified.json`.
3. **Ori‑Verifier 1 … Ori‑Verifier 20** – Twenty independent verification agents re‑fetch each source and report a boolean `match` plus notes. Outputs: `verifier_1.json` … `verifier_20.json`.
4. **Coordinator (Antigravity GPT)** – Aggregates verifier results. Keeps an event only if a majority (≥ 11) of the Ori verifiers agree (`match:true`) **and** the Fact‑Checker marked it `verified:true`. Generates:
   - `family_events.csv` – final curated list.
   - `goal_summary.md` – summary of counts, conflicts, and next steps.

## Execution Model
- All subagents run in **branch** workspaces to keep their file changes isolated.
- The coordinator runs after all verifier agents have completed.
- The workflow is intended for a long‑running `/goal` operation; it will continue until the CSV and summary are produced.

## Files
- `events_raw.json` – Raw events pulled from the web.
- `events_verified.json` – Fact‑checked events with `verified:true/false`.
- `verifier_X.json` – Individual Ori verifier reports (X = 1‑20).
- `family_events.csv` – Final curated list for review.
- `goal_summary.md` – Human‑readable summary.
