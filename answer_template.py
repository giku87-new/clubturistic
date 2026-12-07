"""Helper script to format answers with a standard template.

Expected args (JSON dict passed via run_workflow `Args`):
    {
        "task": "short description of what was asked",
        "answer": "final answer text",
        "tool": "tool or sub‑agent name that performed the work",
        "models": ["model1", "model2"],
        "cost": 0.0,               # numeric, in USD
        "prompt": "prompt sent to the tool (optional)",
        "output": "raw output from the tool (optional)"
    }

The script prints a markdown block ready to be returned by the workflow.
"""

def format_template(args):
    import json, datetime
    task = args.get("task", "")
    answer = args.get("answer", "")
    tool = args.get("tool", "")
    models = args.get("models", [])
    cost = args.get("cost", 0.0)
    prompt = args.get("prompt", "")
    output = args.get("output", "")
    timestamp = datetime.datetime.utcnow().isoformat() + "Z"

    models_line = ", ".join(models) if models else "‑"
    cost_str = f"${cost:.2f}" if isinstance(cost, (int, float)) else "‑"

    md = []
    md.append(f"🗂️ **Task:** {task}\n")
    md.append(f"🤖 **Agent / tool executed:** {tool}\n")
    md.append(f"💡 **Models used:** {models_line}\n")
    md.append(f"💰 **Cost:** {cost_str}\n")
    md.append("---\n")
    md.append("**Answer**\n")
    md.append(f"{answer}\n")
    md.append("---\n")
    if prompt or output:
        md.append("**Details (optional)**\n")
        if prompt:
            md.append(f"- **Prompt sent:** `{prompt}`\n")
        if output:
            md.append(f"- **Output received:** `{output}`\n")
        md.append(f"- **Timestamp:** {timestamp}\n")
    print("\n".join(md))

if __name__ == "__main__":
    import sys, json
    # When called from a workflow the args are passed via stdin as JSON
    args = json.load(sys.stdin)
    format_template(args)
