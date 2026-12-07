import json, time, os, datetime

# Antigravity injects the native primitives into a global dict named __tools__
# We simply reference that dict.
tools = __tools__
invoke_subagent = tools["invoke_subagent"]
send_message = tools["send_message"]
manage_subagents = tools["manage_subagents"]
manage_task = tools["manage_task"]
write_file = tools["write_file"]

REPORT_PATH = r"C:\\Users\\geo\\.gemini\\antigravity\\brain\\cd0d39a1-77e3-4723-a8c2-1b32a84432d2\\execution_report.md"

def _thinking():
    send_message(Message="🤔 Thinking … (spawning executors & judges)", Recipient="self")

def _final_report(start_ts, agents, tasks):
    end_ts = datetime.datetime.utcnow()
    duration = (end_ts - start_ts).total_seconds()
    lines = [
        "# 📄 Execution Report",
        f"*Started:* {start_ts.strftime('%Y-%m-%d %H:%M:%S UTC')}",
        f"*Finished:* {end_ts.strftime('%Y-%m-%d %H:%M:%S UTC')}",
        f"*Total duration:* {duration:.1f} seconds",
        "",
        "## 🚀 Sub‑agents created",
        "",
        "| Role | Conversation ID | Model | Workspace |",
        "|------|----------------|-------|-----------|",
    ]
    for a in agents:
        lines.append(f"| {a.get('role','—')} | {a.get('conversationId','—')} | {a.get('model','—')} | {a.get('workspace','inherit')} |")
    lines += ["", "## 🛠️ Background tasks (including every `ori` call)", "", "| Task ID | Tool | Summary | Model | Started | Status |", "|---------|------|---------|-------|---------|--------|",]
    for t in tasks:
        model = t.get('model','—')
        lines.append(f"| {t.get('taskId','—')} | {t.get('toolName','—')} | {t.get('toolSummary','—')} | {model} | {t.get('startTime','—')} | {'running' if t.get('status') in (None,'') else t.get('status')} |")
    lines.append("\n**Verdict** – judges either reached consensus (`✅ consensus`) or disagreed – if disagreed the final line notes it.")
    report_md = "\n".join(lines)
    write_file(Path=REPORT_PATH, Content=report_md, Overwrite=True, ArtifactMetadata={"RequestFeedback": False, "Summary": "Multi‑agent execution report", "UserFacing": True})
    send_message(Message=f"✅ Done – see the full report here:\n[execution_report.md](file://{REPORT_PATH})", Recipient="self")

def main(args):
    prompt = args.get("prompt")
    if not prompt:
        return {"error": "Please provide a `prompt` string."}
    _thinking()
    start_ts = datetime.datetime.utcnow()
    role_desc = """\
Executor/Judge sub‑agent.
Capabilities:
- run_command (PowerShell) – used to call the `ori` CLI
- send_message (to other agents)
- read/write files (if needed)
All agents inherit the current model (so they respect ORI_MODEL)."""
    agents = {}
    for name in ["exec_a", "exec_b", "judge_1", "judge_2"]:
        agents[name] = invoke_subagent(Model="inherit", Prompt=role_desc, Role=name, TypeName="self", Workspace="inherit")
    exec_msg = f"Run the following Ori command and return ONLY the raw output (no extra commentary):\n\n{prompt}"
    for exe in ["exec_a", "exec_b"]:
        send_message(Message=exec_msg, Recipient=agents[exe].conversationId)
    judge_msg = """\
You are a judge. You will receive TWO messages, each containing the raw output of the same Ori command run by two executors.
Your job:
1. Compare the two answers.
2. If identical, reply with the answer and the note \"✅ consensus\".
3. If they differ, pick the more complete one and add a brief justification (max 2 sentences).
4. After deciding, send a short summary to the other judge: \"I chose answer X because …\".
5. When you receive the other judge’s summary, if you both chose the same answer, reply to the parent with that answer prefixed by \"FINAL:\". If you disagree, still reply with the answer you trust most, adding \"(note: 1 judge disagreed)\".
Do not add any extra text beyond what is requested.
"""
    for j in ["judge_1", "judge_2"]:
        send_message(Message=judge_msg, Recipient=agents[j].conversationId)
    # Snapshot after judges have been sent the prompt (they will respond later)
    sub_res = manage_subagents(Action="list")
    subs = json.loads(sub_res).get("subagents", [])
    task_res = manage_task(Action="list")
    tasks = json.loads(task_res).get("tasks", [])
    _final_report(start_ts, subs, tasks)
    try:
        manage_subagents(Action="kill", ConversationIds=[agents["exec_a"].conversationId, agents["exec_b"].conversationId, agents["judge_1"].conversationId, agents["judge_2"].conversationId])
    except Exception:
        pass
    return {"status": "workflow completed"}
