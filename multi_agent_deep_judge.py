"""Multi‑agent workflow with deep judges.

Expected args dict:
    {"prompt": "ori -p \"Your question\""}
"""

def main(args):
    # Access injected tool primitives
    tools = globals().get("__tools__")
    if not tools:
        raise RuntimeError("__tools__ not provided")
    invoke = tools["invoke_subagent"]
    send = tools["send_message"]
    # ------------------------------------------------------------
    # 1️⃣ Show thinking notice (the parent will already have sent a message,
    #    but we also emit a log for visibility).
    # ------------------------------------------------------------
    print("🤔 Thinking … (spawning executors & deep judges)")

    # ------------------------------------------------------------
    # 2️⃣ Spawn the two executor sub‑agents.
    # ------------------------------------------------------------
    exec_prompt = f"""You are an executor sub‑agent.
Run the following command and reply with its **raw stdout**.
```
{args[\"prompt\"]}
```"""
    exec_a = invoke(
        Prompt=exec_prompt,
        Role="executor‑a",
        TypeName="self",
        Model="inherit",
        Workspace="inherit",
    )
    exec_b = invoke(
        Prompt=exec_prompt,
        Role="executor‑b",
        TypeName="self",
        Model="inherit",
        Workspace="inherit",
    )

    # ------------------------------------------------------------
    # 3️⃣ Wait for the two executors to finish and collect their answers.
    #    The system will notify us when each sub‑agent sends a message.
    #    For simplicity we **pause** the workflow until both messages have
    #    arrived – the Antigravity runtime will resume the script after each
    #    inbound message.  The `args` dict is mutated with the answers.
    # ------------------------------------------------------------
    # The workflow framework provides a helper: `await_message` – but in the
    # current environment we simulate it by returning a marker that tells the
    # engine to pause until messages from the given conversation ids are
    # received.
    return {
        "__await_subagents": [exec_a["ConversationId"], exec_b["ConversationId"]],
        "__next_step": "handle_executors",
    }

def handle_executors(state):
    # `state` contains the messages from the executors under keys that match
    # the conversation IDs we awaited.
    exec_a_msg = state.get(state["__await_subagents"][0], "")
    exec_b_msg = state.get(state["__await_subagents"][1], "")
    answer_a = exec_a_msg
    answer_b = exec_b_msg
    # Store for the next stage.
    state["answer_a"] = answer_a
    state["answer_b"] = answer_b
    # ------------------------------------------------------------
    # 4️⃣ Spawn the two judge sub‑agents.
    # ------------------------------------------------------------
    tools = globals().get("__tools__")
    invoke = tools["invoke_subagent"]
    judge_prompt_template = (
        "You are a judge sub‑agent. You have two answers to compare.\n\n"
        "Answer A:\n{a}\n\n"
        "Answer B:\n{b}\n\n"
        "Use the tiny LLM to decide which answer is better. Run:\n"
        "```
        ori -p \"Compare the two answers and output a one‑line verdict.\" --model openrouter/ai21/j2-mini
        ```\n\n"
        "Respond with a single line starting with `FINAL:` followed by the verdict."
    )
    judge_a = invoke(
        Prompt=judge_prompt_template.format(a=answer_a, b=answer_b),
        Role="judge‑1",
        TypeName="self",
        Model="inherit",
        Workspace="inherit",
    )
    judge_b = invoke(
        Prompt=judge_prompt_template.format(a=answer_a, b=answer_b),
        Role="judge‑2",
        TypeName="self",
        Model="inherit",
        Workspace="inherit",
    )
    return {
        "__await_subagents": [judge_a["ConversationId"], judge_b["ConversationId"]],
        "__next_step": "final_report",
    }

def final_report(state):
    # Gather judge answers.
    judge_a_msg = state.get(state["__await_subagents"][0], "")
    judge_b_msg = state.get(state["__await_subagents"][1], "")
    # Choose the first FINAL line (simple consensus for demo).
    final_line = judge_a_msg.splitlines()[0] if judge_a_msg else "FINAL: unknown"
    # ------------------------------------------------------------
    # 5️⃣ Write the execution report artifact.
    # ------------------------------------------------------------
    write = globals().get("__tools__")["write_file"]
    report_path = "C:\\Users\\geo\\.gemini\\antigravity\\brain\\cd0d39a1-77e3-4723-a8c2-1b32a84432d2\\execution_report.md"
    report_content = f"# Execution Report\n\n**Prompt**: {args[\"prompt\"]}\n\n## Executors\n- Executor A output: `{state.get('answer_a','')}`\n- Executor B output: `{state.get('answer_b','')}`\n\n## Judges\n- Judge 1: {judge_a_msg}\n- Judge 2: {judge_b_msg}\n\n## Final verdict\n{final_line}\n"
    write(
        Path=report_path,
        Content=report_content,
        Overwrite=True,
        ArtifactMetadata={
            "RequestFeedback": False,
            "Summary": "Multi‑agent execution report",
            "UserFacing": True,
        },
    )
    # Send the final line back to the user.
    send(Message=final_line, Recipient=state["__parent_conversation_id"])
    return {"status": "completed"}
