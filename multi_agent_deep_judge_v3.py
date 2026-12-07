"""Multi‑agent workflow with deep judges using run_workflow primitives.

Args dict expects:
    {\"prompt\": \"ori -p \"Your question\"\"}\n"""

def main(args):
    # Access injected primitives
    tools = globals().get("__tools__")
    if not tools:
        raise RuntimeError("__tools__ not available")
    agent = tools["agent"]
    await_ = tools["await"]
    call_tool = tools["call_tool"]
    log = tools["log"]
    CONVERSATION_ID = tools.get("CONVERSATION_ID")

    prompt = args.get("prompt", "")
    if not prompt:
        raise ValueError("Prompt argument missing")

    # 1️⃣ Thinking notice
    log("🤔 Thinking … (spawning executors & deep judges)")

    # 2️⃣ Executors – run the command twice
    exec_prompt = f"You are an executor sub‑agent. Run the following command and reply with its raw stdout.\n```\n{prompt}\n```"
    exec_a = agent(role="executor‑a")
    exec_b = agent(role="executor‑b")
    answer_a = await_(exec_a(exec_prompt))
    answer_b = await_(exec_b(exec_prompt))

    # 3️⃣ Judges – compare answers using tiny LLM
    def judge_prompt(a, b):
        return (
            "You are a judge sub‑agent. You have two answers to compare.\n\n"
            f"Answer A:\n{a}\n\n"
            f"Answer B:\n{b}\n\n"
            "Use the tiny LLM to decide which answer is better. Run:\n"
            "```\n"
            "ori -p \"Compare the two answers and output a one‑line verdict.\" --model openrouter/ai21/j2-mini\n"
            "```\n\n"
            "Respond with a single line starting with `FINAL:` followed by the verdict."
        )
    judge1 = agent(role="judge‑1")
    judge2 = agent(role="judge‑2")
    verdict1 = await_(judge1(judge_prompt(answer_a, answer_b)))
    verdict2 = await_(judge2(judge_prompt(answer_a, answer_b)))
    final_line = (verdict1.splitlines()[0] if verdict1 else "FINAL: unknown").strip()

    # 4️⃣ Write execution report artifact
    report_path = "C:\\Users\\geo\\.gemini\\antigravity\\brain\\cd0d39a1-77e3-4723-a8c2-1b32a84432d2\\execution_report.md"
    report_content = (
        f"# Execution Report\n\n"
        f"**Prompt**: {prompt}\n\n"
        f"## Executors\n"
        f"- Executor A output:\n```\n{answer_a}\n```\n"
        f"- Executor B output:\n```\n{answer_b}\n```\n\n"
        f"## Judges\n"
        f"- Judge 1:\n```\n{verdict1}\n```\n"
        f"- Judge 2:\n```\n{verdict2}\n```\n\n"
        f"## Final verdict\n{final_line}\n"
    )
    call_tool(
        "write_file",
        Path=report_path,
        Content=report_content,
        Overwrite=True,
        ArtifactMetadata={
            "RequestFeedback": False,
            "Summary": "Multi‑agent execution report",
            "UserFacing": True,
        },
    )

    # 5️⃣ Send final verdict back to the user
    if CONVERSATION_ID:
        call_tool(
            "send_message",
            Message=final_line,
            Recipient=CONVERSATION_ID,
        )
    else:
        log("No conversation ID to send final verdict.")
    return {"final": final_line}
