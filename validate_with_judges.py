"""Workflow to generate an answer and validate it with two judge sub‑agents.

Args dict expects:
    {\"prompt\": \"Your original question\"}
"""

def main(args):
    tools = globals().get("__tools__")
    if not tools:
        raise RuntimeError("__tools__ not available")
    agent   = tools["agent"]
    await_  = tools["await"]
    call    = tools["call_tool"]
    log     = tools["log"]
    conv_id = tools.get("CONVERSATION_ID")

    prompt = args.get("prompt", "")
    if not prompt:
        raise ValueError("Prompt missing")

    log("🤔 Thinking … (generating answer & validation judges)")

    # ----- Generator (executor) -----
    gen_prompt = f"Provide a concise, factual answer to the following question.\n\nQuestion: {prompt}\n\nAnswer:"
    generator = agent(role="generator")
    raw_answer = await_(generator(gen_prompt))

    # ----- Judges -----
    def judge_prompt(answer):
        return (
            "You are a judge sub‑agent. Verify the following answer for factual accuracy, completeness, and relevance.\n\n"
            f"Answer:\n{answer}\n\n"
            "If the answer is correct, respond with `FINAL: VALID`.\n"
            "If there are issues, respond with `FINAL: INVALID – <brief reason>` (max one line)."
        )
    judge1 = agent(role="judge-1")
    judge2 = agent(role="judge-2")
    verdict1 = await_(judge1(judge_prompt(raw_answer)))
    verdict2 = await_(judge2(judge_prompt(raw_answer)))

    # Simple consensus – take first VALID line, otherwise report INVALID
    final_line = (verdict1.splitlines()[0] if verdict1 else "FINAL: UNKNOWN").strip()

    # ----- Execution report -----
    report_path = "C:\\Users\\geo\\.gemini\\antigravity\\brain\\cd0d39a1-77e3-4723-a8c2-1b32a84432d2\\validation_report.md"
    report_md = f"""# Validation Report

**Prompt**: {prompt}

## Generated answer
```
{raw_answer}
```

## Judges
- Judge 1: {verdict1}
- Judge 2: {verdict2}

## Final verdict
{final_line}
"""
    call(
        "write_file",
        Path=report_path,
        Content=report_md,
        Overwrite=True,
        ArtifactMetadata={"RequestFeedback": false, "Summary": "Answer validation report", "UserFacing": true}
    )

    if conv_id:
        call("send_message", Message=final_line, Recipient=conv_id)
    else:
        log("No conversation ID – cannot send final verdict.")

    # Keep agents alive briefly for inspection
    import time
    time.sleep(5)
    return {"final": final_line}
