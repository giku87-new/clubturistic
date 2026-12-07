import time, datetime
while True:
    print(f"Pulse at {datetime.datetime.utcnow().isoformat()}Z")
    time.sleep(30)
