#!/usr/bin/env python3
"""
LangGraph agent that writes a concise answer, self‑critics,
and rewrites if needed (max 2 rounds).
"""

import os
from typing import TypedDict, Dict

# LangChain / LangGraph imports
from langchain_openai import ChatOpenAI
from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import MemorySaver

# --------------------------------------------------------------------------- #
# 1. State definition
# --------------------------------------------------------------------------- #

class ReflectState(TypedDict):
    question: str          # original user question
    draft: str             # current answer draft
    critique: str          # critic comments (empty until first critique)
    verdict: str           # "ok" or "needs_revision"
    round: int             # current rewrite round (0 before any rewrite)
    max_rounds: int        # maximum allowed rewrites

# --------------------------------------------------------------------------- #
# 2. LLM wrapper
# --------------------------------------------------------------------------- #

# Load API key from env; if missing, the call will fail – user must set it.
os.environ.setdefault("OPENAI_API_KEY", os.getenv("BROJS_PAT_TOKEN", ""))

llm = ChatOpenAI(
    base_url="https://llm.brojs.ru/v1",
    api_key=os.getenv("BROJS_PAT_TOKEN"),
    model="openai/gpt-oss-20b",
    temperature=0.1,
)

# --------------------------------------------------------------------------- #
# 3. Node implementations
# --------------------------------------------------------------------------- #

def draft_answer(state: ReflectState) -> Dict[str, str]:
    """Generate the first draft (5–10 sentences)."""
    prompt = (
        f"Write a concise answer of 5–10 sentences to the following question:\n\n"
        f"{state['question']}\n\nAnswer:"
    )
    response = llm.invoke(prompt)
    draft_text = response.content.strip()
    print("\n=== Draft ===")
    print(draft_text)
    return {"draft": draft_text, "verdict": "", "critique": ""}

def reflect(state: ReflectState) -> Dict[str, str]:
    """Critic the current draft and decide if revision is needed."""
    prompt = (
        f"You are a critical reviewer. Read the following answer and give:\n"
        f"1. Verdict: either 'ok' or 'needs_revision'.\n"
        f"2. 2–3 bullet‑point critiques (no more than 3 lines).\n\n"
        f"Answer draft:\n{state['draft']}\n\n"
        f"Respond in the following format:\n"
        f"Verdict: <ok|needs_revision>\n"
        f"Critique:\n- ...\n- ..."
    )
    response = llm.invoke(prompt)
    text = response.content.strip()
    print("\n=== Critique ===")
    print(text)

    # Parse verdict and critique
    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
    verdict_line = next((l for l in lines if l.lower().startswith("verdict:")), "")
    verdict = verdict_line.split(":", 1)[-1].strip().lower()
    critique_start = next((i for i, l in enumerate(lines) if l.lower().startswith("critique:")), -1)
    critique_lines = lines[critique_start + 1 :] if critique_start != -1 else []
    critique_text = "\n".join(critique_lines).strip()

    return {"verdict": verdict, "critique": critique_text}

def rewrite(state: ReflectState) -> Dict[str, str]:
    """Rewrite the draft based on the critic's feedback."""
    prompt = (
        f"You are revising an answer. Use the following critiques to improve it.\n"
        f"Critiques:\n{state['critique']}\n\n"
        f"Current answer:\n{state['draft']}\n\n"
        f"Produce a revised answer (5–10 sentences)."
    )
    response = llm.invoke(prompt)
    new_draft = response.content.strip()
    print("\n=== Rewritten Draft ===")
    print(new_draft)

    return {"draft": new_draft, "round": state["round"] + 1}

# --------------------------------------------------------------------------- #
# 4. Graph construction
# --------------------------------------------------------------------------- #

builder = StateGraph(ReflectState)

# Add nodes
builder.add_node("draft_answer", draft_answer)
builder.add_node("reflect", reflect)
builder.add_node("rewrite", rewrite)

# Edges
builder.add_edge(START, "draft_answer")
builder.add_edge("draft_answer", "reflect")

def decide_next(state: ReflectState):
    """Conditional edge after reflection."""
    if state["verdict"] == "ok":
        return END
    # needs_revision
    if state["round"] < state["max_rounds"]:
        return "rewrite"
    return END

builder.add_conditional_edges("reflect", decide_next)
builder.add_edge("rewrite", "reflect")

# Default values for the initial state
initial_state: ReflectState = {
    "question": "",
    "draft": "",
    "critique": "",
    "verdict": "",
    "round": 0,
    "max_rounds": 2,
}

# Compile graph with in‑memory checkpointing (so we can see intermediate states)
graph = builder.compile(checkpointer=MemorySaver())

# --------------------------------------------------------------------------- #
# 5. Demo execution
# --------------------------------------------------------------------------- #

def main():
    demo_question = (
        "Explain to a student the difference between tool and resource in MCP."
    )
    # Prepare initial state with the question
    init_state = {**initial_state, "question": demo_question}

    config = {"configurable": {"thread_id": "demo_thread"}}
    final_state = graph.invoke(init_state, config=config)

    print("\n=== Final Answer ===")
    print(final_state["draft"])
    print(f"\nTotal rounds performed: {final_state['round']}")

if __name__ == "__main__":
    main()
