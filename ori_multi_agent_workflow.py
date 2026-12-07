import json, time, os
from antigravity import invoke_subagent, send_message, manage_subagents, manage_task

def main(args):
    prompt = args.get("prompt")
    if not prompt:
        return {"error": "You must supply a 'prompt' string."}

    # --------------------------------------------------------------
    # 1️⃣ Define a generic sub‑agent that can run Ori commands
    # --------------------------------------------------------------
    role_desc = """\
Executor/Judge sub‑agent.
Capabilities:
- run_command (PowerShell)
- send_message (to other agents)
- read/write files (if needed)
All agents inherit the current model (so they use the free‑router)."""
    # Ensure the sub‑agent type exists (only once per conversation)
    # If already defined the call is a no‑op.
    # define_subagent not needed because we use 'self' type which already has tools.

    # ------------------------------------------------------------------
    # 2️⃣ Spawn the four agents
    # ------------------------------------------------------------------
    agents = {}
    for name in ["exec_a", "exec_b", "judge_1", "judge_2"]:
        agents[name] = invoke_subagent(
            Model="inherit",
            Prompt=role_desc,
            Role=name,
            TypeName="self",
            Workspace="inherit"
        )

    # ------------------------------------------------------------------
    # 3️⃣ Give Executors their work
    # ------------------------------------------------------------------
    exec_prompt = f"Run the following Ori task and return ONLY the raw output (no extra text):\n\n{prompt}"
    for exe in ["exec_a", "exec_b"]:
        send_message(Message=exec_prompt, Recipient=agents[exe].conversationId)

    # ------------------------------------------------------------------
    # 4️⃣ Judges wait for both outputs, compare, and decide
    # ------------------------------------------------------------------
    judge_prompt = """\
You are a judge. You will receive two messages, each containing the raw
output of the same Ori task run by two independent agents. 
Your job:
1. Compare the two answers.
2. If they are identical, respond with the answer and the note "✅ consensus".
3. If they differ, pick the one that looks more complete and add a brief
   justification (max 2 sentences).
4. After you have decided, send a short message to the other judge
   (Judge‑2 ↔ Judge‑1) summarising your choice: "I chose answer X because …".
5. When you receive the other judge’s summary, if you both chose the same
   answer, reply to the parent with that answer prefixed by "FINAL:".
   If you disagree, pick the answer you trust more and still reply with
   "FINAL: … (note: 1 judge disagreed)".
"""
    for j in ["judge_1", "judge_2"]:
        send_message(Message=judge_prompt, Recipient=agents[j].conversationId)

    # ------------------------------------------------------------------
    # 5️⃣ Orchestrate the flow – we wait for a FINAL message from a judge.
    # ------------------------------------------------------------------
    # The system will deliver the FINAL message to us automatically; the
    # workflow can simply end here. The parent conversation will receive the
    # final answer in the next turn.
    # (No active polling needed – Antigravity notifies us when a sub‑agent
    # sends a message.)

    # ------------------------------------------------------------------
    # 6️⃣ (optional) Clean‑up sub‑agents
    # ------------------------------------------------------------------
    manage_subagents(Action="kill", ConversationIds=[
        agents["exec_a"].conversationId,
        agents["exec_b"].conversationId,
        agents["judge_1"].conversationId,
        agents["judge_2"].conversationId,
    ])

    return {"status": "workflow launched – final answer will appear shortly"}
