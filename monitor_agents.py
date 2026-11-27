import json, subprocess, time, os

# Simple monitor to ensure key daemons are running.
# Checks scheduled tasks via Antigravity CLI (manage_task list) and restarts missing ones.

def list_tasks():
    result = subprocess.run(["agy", "manage_task", "list"], capture_output=True, text=True)
    try:
        return json.loads(result.stdout)
    except Exception:
        return []

def schedule_task(script_path, cron):
    subprocess.run([
        "agy", "schedule",
        "--cron", cron,
        "--prompt", f"python \"{script_path}\"",
        "--summary", "Monitor agents",
        "--user-facing", "false"
    ])

def ensure_task(name, script, cron):
    tasks = list_tasks()
    for t in tasks:
        if t.get("description", "").find(script) != -1:
            return  # Already scheduled
    schedule_task(script, cron)

if __name__ == "__main__":
    # Ensure keep_alive, pulse, brainstorm_loop are scheduled
    ensure_task("keep_alive", "C:/Users/geo/OneDrive/Documents/clubturistic.md/keep_alive.py", "*/1 * * * *")
    ensure_task("pulse", "C:/Users/geo/OneDrive/Documents/clubturistic.md/pulse.py", "*/2 * * * *")
    ensure_task("brainstorm_loop", "C:/Users/geo/.gemini/antigravity/brain/02b61870-8ba9-4eeb-b841-3e58b9333694/brainstorm_loop.py", "*/5 * * * *")
    # Re-trigger Event-Aggregator if not running (simple invocation)
    # This is a placeholder; actual re-invocation logic may be added later.
    # subprocess.run(["agy", "invoke_subagent", "--role", "Event-Aggregator", "--type", "research", "--prompt", "Run Event Aggregator to collect new events."])
    
    # Sleep a bit to avoid rapid loops when run as daemon
    time.sleep(10)
