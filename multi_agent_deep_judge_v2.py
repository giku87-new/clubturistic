"""Multi‑agent workflow with deep judges using run_workflow primitives.

Args dict expects:
    {"prompt": "ori -p \"Your question\""}
"""

def main(args):
    # Primitive utilities injected by run_workflow
    agent = globals().get("agent")
    await_ = globals().get("await")  # ``await`` is a keyword, but the runtime provides a callable named "await"
    call_tool = globals().get("call_tool")
    log = globals().get("log")
    # ``CONVERSATION_ID`` is provided by the runtime for sending messages back.
    CONVERSATION_ID = globals().get("CONVERSATION_ID")

    prompt = args.get("prompt", "")
    if not prompt:
        raise ValueError("Prompt argument missing")

    # ------------------------------------------------------------
    # 1️⃣ Thinking notice
    # ------------------------------------------------------------
    log("🤔 Thinking … (spawning executors & deep judges)")

    # ------------------------------------------------------------
    # 2️⃣ Executors – run the user command twice
    # ------------------------------------------------------------
    exec_a = agent(role="executor‑a")
    exec_b = agent(role="executor‑b")
    exec_prompt = f"You are an executor sub‑agent. Run the following command and reply with its raw stdout.\n```
{prompt}
```"
    answer_a = await_(exec_a(exec_prompt))
    answer_b = await_(exec_b(exec_prompt))

    # ------------------------------------------------------------
    # 3️⃣ Judges – compare the two answers using a tiny LLM
    # ------------------------------------------------------------
    judge = agent(role="judge")
    def judge_prompt(a, b):
        return (
            "You are a judge sub‑agent. You have two answers to compare.\n\n"
            f"Answer A:\n{a}\n\n"
            f"Answer B:\n{b}\n\n"
            "Use the tiny LLM to decide which answer is better. Run:\n"
            "```
            ori -p \"Compare the two answers and output a one‑line verdict.\" --model openrouter/ai21/j2-mini
            ```\n\n"
            "Respond with a single line starting with `FINAL:` followed by the verdict."
        )
    # Two independent judges
    judge1 = agent(role="judge‑1")
    judge2 = agent(role="judge‑2")
    verdict1 = await_(judge1(judge_prompt(answer_a, answer_b)))
    verdict2 = await_(judge2(judge_prompt(answer_a, answer_b)))

    # Simple consensus – take the first FINAL line we got
    final_line = (verdict1.splitlines()[0] if verdict1 else "FINAL: unknown").strip()

    # ------------------------------------------------------------
    # 4️⃣ Write execution report artifact
    # ------------------------------------------------------------
    report_path = "C:\\Users\\geo\\.gemini\\antigravity\\brain\\cd0d39a1-77e3-4723-a8c2-1b32a84432d2\\execution_report.md"
    report_content = (
        f"# Execution Report\n\n"
        f"**Prompt**: {prompt}\n\n"
        f"## Executors\n"
        f"- Executor A output:\n```
{answer_a}
```\n"
        f"- Executor B output:\n```
{answer_b}
```\n\n"
        f"## Judges\n"
        f"- Judge 1:\n```
{verdict1}
```\n"
        f"- Judge 2:\n```
{verdict2}
```\n\n"
        f"## Final verdict\n{final_line}\n"
    )
    # Use the generic write_file tool via call_tool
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

    # ------------------------------------------------------------
    # 5️⃣ Send final verdict back to the user
    # ------------------------------------------------------------
    if CONVERSATION_ID:
        call_tool(
            "send_message",
            Message=final_line,
            Recipient=CONVERSATION_ID,
        )
    else:
        log("No conversation ID available to send final message.")
    # Also return the final line as workflow output for visibility
    return {"final": final_line}
