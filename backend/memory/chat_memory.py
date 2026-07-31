"""
Conversation memory module — ChatMemoryBuffer (LlamaIndex built-in).

Why ChatMemoryBuffer for Project 2 (vs summarized memory):
This is a sliding-window style buffer — it keeps recent chat turns up to a
token budget, dropping the oldest messages once the budget is exceeded.
Project 2's scope is "intermediate" — full conversation summarization
(ChatSummaryMemoryBuffer) adds real complexity that's better justified in
a later, more advanced project (e.g. Project 6's enterprise scale). This
is the "build first, measure, then tune" default: start simple, upgrade
only if conversations in practice get long enough to need it.

token_limit controls how much of the chat history is kept in context
before older turns get dropped — this is a budget, not a message count,
so it adapts to how verbose the conversation actually is.
"""

from llama_index.core.memory import ChatMemoryBuffer

DEFAULT_TOKEN_LIMIT = 3000


def get_chat_memory(token_limit: int = DEFAULT_TOKEN_LIMIT) -> ChatMemoryBuffer:
    """
    Returns a fresh ChatMemoryBuffer instance for a single conversation
    session. Each end-user session should get its own memory instance —
    do not share one buffer across multiple users/conversations.
    """
    return ChatMemoryBuffer.from_defaults(token_limit=token_limit)
