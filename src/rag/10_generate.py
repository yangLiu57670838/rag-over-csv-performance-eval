# Purpose: step 8. Ask the LLM to answer from the retrieved chunks.
#
# Input:  the question, the chunk texts from search (and rerank, if used),
#         and the model named in the config (one API model, or a small
#         local model via Ollama).
# Output: the model's answer text, plus token counts and seconds.
#
# The prompt uses only the retrieved text. The question is not rewritten.
# No tools in this step. The model call itself is not in this draft.
# The no-retrieval and code-tool baselines are steps 11 and 12.
# Next: 13_evaluate.py.
#
# Payload, in order:
#   1. System instruction, including the negative rule.
#   2. Retrieved chunks, each with its source row id.
#   3. The original question.

# Refusal scoring looks for this exact string (see 13_evaluate.py).
REFUSAL = "I don't know"

SYSTEM_PROMPT = """You answer a question about a statistical table.

Use only the rows inside <context>. Do not use outside knowledge. Do not supply a number, a name, or a year that is not written there.

The row_id line is an identifier, not a value. Read the numbers from the row text under it.

Compare two values only when both numbers are written in the context. Do not average, sum, or judge a trend unless every row the question needs is present. If the context has no numbers, or any needed row is missing, answer exactly: I don't know

Reply with the answer only. No explanation.
If the question asks for a number, give that number.
If it asks which of two is larger, name the larger one.
If it asks whether a value went up or down, answer up or down.
If you cannot answer from the context, answer exactly: I don't know"""


def build_prompt(question, chunks):
    """Return (system_prompt, user_message) for one question.

    chunks: search results in rank order. Each item is a dict with
    "row_id" and "text". text is the chunk body (title line plus the row).
    The question must be the original benchmark question.
    """
    blocks = []
    for chunk in chunks:
        row_id = str(chunk.get("row_id", "")).strip()
        text = str(chunk.get("text", "")).strip()
        blocks.append(f"[row_id: {row_id}]\n{text}")
    if blocks:
        context = "\n\n".join(blocks)
    else:
        context = "(no rows retrieved)"
    user_message = (
        "<context>\n"
        f"{context}\n"
        "</context>\n\n"
        f"Question: {question}"
    )
    return SYSTEM_PROMPT, user_message
