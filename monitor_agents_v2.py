import json, time, datetime
# Antigravity injects __tools__ dict with native primitives
tools = __tools__
manage_subagents = tools["manage_subagents"]
manage_task = tools["manage_task"]
write_file = tools["write_file"]

REPORT_PATH = r"C:\\Users\\geo\\.gemini\\antigravity\\brain\\cd0d39a1-77e3-4723-a8c2-1b32a84432d2\\agent_dashboard.md"

def render_dashboard(subagents, tasks):
    now = datetime.datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S UTC')
    lines = [f"# 📊 Agent & Task Dashboard (updated {now})", "", "## 📋 Sub‑agents (live)", "", "| Role | Conversation ID | Model | Workspace |", "|------|----------------|-------|-----------|",]
    for a in subagents:
        lines.append(f"| {a.get('role','—')} | {a.get('conversationId','—')} | {a.get('model','—')} | {a.get('workspace','inherit')} |")
    lines += ["", "## 🏃 Background tasks (running/recent)", "", "| Task ID | Tool | Summary | Model | Started | Status |", "|---------|------|---------|-------|---------|--------|",]
    for t in tasks:
        model = t.get('model','—')
        lines.append(f"| {t.get('taskId','—')} | {t.get('toolName','—')} | {t.get('toolSummary','—')} | {model} | {t.get('startTime','—')} | {'running' if t.get('status') in (None,'') else t.get('status')} |")
    lines.append("\n*Dashboard updates every 30 seconds.*")
    return "\n".join(lines)

def main(_):
    while True:
        sub_res = manage_subagents(Action="list")
        subs = json.loads(sub_res).get('subagents', [])
        task_res = manage_task(Action="list")
        tasks = json.loads(task_res).get('tasks', [])
        md = render_dashboard(subs, tasks)
        write_file(Path=REPORT_PATH, Content=md, Overwrite=True, ArtifactMetadata={"RequestFeedback": False, "Summary": "Live agent dashboard", "UserFacing": True})
        time.sleep(30)
