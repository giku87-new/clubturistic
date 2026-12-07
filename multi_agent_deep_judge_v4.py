"""Robust multi‑agent workflow with clear summary and cost reporting.

Args: {"prompt": "ori -p \"Your question\""}
"""

def main(args):
    # ----- injected primitives -----
    tools = globals().get("__tools__")
    if not tools:
        raise RuntimeError("__tools__ not available")
    agent   = tools["agent"]          # create a sub‑agent
    await_  = tools["await"]           # wait for an agent turn
    call    = tools["call_tool"]      # call any tool (write_file, send_message, …)
    log     = tools["log"]
    conv_id = tools.get("CONVERSATION_ID")

    prompt = args.get("prompt")
    if not prompt:
        raise ValueError("Prompt missing")

    # --- 1️⃣ Thinking notice ---------------------------------------------------
    log("🤔 Thinking … (spawning executors & judges)")

    # --- 2️⃣ Executors --------------------------------------------------------
    exec_prompt = f"You are an executor sub‑agent. Run the following command and reply with its raw stdout.\n```\n{prompt}\n```"
    exec_a = agent(role="executor‑a")
    exec_b = agent(role="executor‑b")
    answer_a = await_(exec_a(exec_prompt))
    answer_b = await_(exec_b(exec_prompt))

    # --- 3️⃣ Judges -----------------------------------------------------------
    def judge_prompt(a, b):
        return (
            "You are a judge sub‑agent. Compare the two answers and output a one‑line verdict.\n\n"
            f"Answer A:\n{a}\n\n"
            f"Answer B:\n{b}\n\n"
            "Run the tiny LLM (ai21/j2‑mini) via ori:\n```
            ori -p \"Compare and output ONE line verdict.\" --model openrouter/ai21/j2-mini
            ```\n\n"
            "Respond with `FINAL: …`"
        )
    judge1 = agent(role="judge‑1")
    judge2 = agent(role="judge‑2")
    verdict1 = await_(judge1(judge_prompt(answer_a, answer_b)))
    verdict2 = await_(judge2(judge_prompt(answer_a, answer_b)))
    final_line = (verdict1.splitlines()[0] if verdict1 else "FINAL: unknown").strip()

    # --- 4️⃣ Execution report ---------------------------------------------------
    report_path = "C:\\Users\\geo\\.gemini\\antigravity\\brain\\cd0d39a1-77e3-4723-a8c2-1b32a84432d2\\execution_report.md"
    # Short highlight rows (top & bottom)
    highlight_top = (
        "🗂️ Task: " + prompt + "\n"
        "🤖 Agents used: executor‑a (openrouter/free), executor‑b (openrouter/free), "
        "judge‑1 (openrouter/ai21/j2-mini), judge‑2 (openrouter/ai21/j2-mini)\n"
    )
    highlight_bottom = "💰 Cost: $0.00 (free‑tier models)\n"
    report_md = (
        f"# Execution Report\n\n"
        f"{highlight_top}\n"
        f"## Executors\n"
        f"- Executor A output:\n```
{answer_a}
```\n"
        f"- Executor B output:\n```
{answer_b}
```\n\n"
        f"## Judges\n"
        f"- Judge 1 output:\n```
{verdict1}
```\n"
        f"- Judge 2 output:\n```
{verdict2}
```\n\n"
        f"## Final verdict\n{final_line}\n\n"
        f"{highlight_bottom}"
    )
    call(
        "write_file",
        Path=report_path,
        Content=report_md,
        Overwrite=True,
        ArtifactMetadata={
            "RequestFeedback": False,
            "Summary": "Multi‑agent execution report",
            "UserFacing": True
        }
    )

    # --- 5️⃣ Send final verdict back -------------------------------------------
    if conv_id:
        call("send_message", Message=final_line, Recipient=conv_id)
    else:
        log("No CONVERSATION_ID – cannot send final message.")

    # Keep agents alive briefly so you can inspect them with manage_subagents.
    import time
    time.sleep(5)
    return {"final": final_line}
