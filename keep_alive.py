import time,datetime
while True:
    print(f"Keep‑alive heartbeat: {datetime.datetime.utcnow().isoformat()}Z")
    time.sleep(30)  # 30‑second pause
