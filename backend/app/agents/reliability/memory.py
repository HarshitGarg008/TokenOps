from typing import TypedDict


class ConversationTurn(TypedDict):
    objective: str
    response: str


MAX_HISTORY_TURNS = 10
MAX_HISTORY_CHARS = 24000
MAX_RESPONSE_CHARS = 4000


def build_conversation_history(
    previous_state: dict,
) -> list[ConversationTurn]:

    history = list(previous_state.get("conversation_history", []))

    if previous_state.get("status") == "completed" and previous_state.get(
        "final_response"
    ):
        history.append(
            {
                "objective": previous_state["objective"][:2000],
                "response": previous_state["final_response"][:MAX_RESPONSE_CHARS],
            }
        )

    selected = []
    total_chars = 0

    for turn in reversed(history[-MAX_HISTORY_TURNS:]):
        size = len(turn["objective"]) + len(turn["response"])

        if total_chars + size > MAX_HISTORY_CHARS:
            break

        selected.append(turn)
        total_chars += size

    return list(reversed(selected))
