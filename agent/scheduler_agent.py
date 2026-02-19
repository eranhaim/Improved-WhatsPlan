import logging

from langchain.agents import create_agent
from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage, AIMessage, ToolMessage
from langgraph.checkpoint.mongodb import MongoDBSaver

from database import get_client
from agent.prompts import get_system_prompt
from agent.tools import (
    create_pending_event,
    confirm_event,
    cancel_event,
    get_pending_events,
    get_schedule,
    search_events,
    notify_user,
    request_cancellation_confirmation,
    get_pending_cancellations,
)
from config import OPENAI_API_KEY, MONGODB_DB_NAME

logger = logging.getLogger(__name__)

ALL_TOOLS = [
    create_pending_event,
    confirm_event,
    cancel_event,
    get_pending_events,
    get_schedule,
    search_events,
    notify_user,
    request_cancellation_confirmation,
    get_pending_cancellations,
]

_agent = None
_checkpointer: MongoDBSaver | None = None


def get_checkpointer() -> MongoDBSaver:
    global _checkpointer
    if _checkpointer is None:
        _checkpointer = MongoDBSaver(
            client=get_client(),
            db_name=MONGODB_DB_NAME,
        )
    return _checkpointer


def get_agent():
    global _agent
    if _agent is None:
        llm = ChatOpenAI(
            model="gpt-4o",
            api_key=OPENAI_API_KEY,
            temperature=0,
        )
        _agent = create_agent(
            model=llm,
            tools=ALL_TOOLS,
            system_prompt=get_system_prompt(),
            checkpointer=get_checkpointer(),
        )
    return _agent


def process_message(
    chat_id: str, sender: str, direction: str, text: str
) -> str:
    """Process a single WhatsApp message through the agent.

    Returns the agent's textual output (used for self-chat replies).
    Each chat_id maps to its own conversation thread in MongoDB via the checkpointer.
    """
    agent = get_agent()

    formatted_input = (
        f"[CHAT: {chat_id}] [DIRECTION: {direction}] [SENDER: {sender}]\n"
        f"{text}"
    )

    try:
        result = agent.invoke(
            {"messages": [HumanMessage(content=formatted_input)]},
            config={"configurable": {"thread_id": chat_id}},
        )
        _log_agent_decisions(result["messages"])
        last_message = result["messages"][-1]
        return last_message.content
    except Exception as e:
        logger.error("Agent error for chat %s: %s", chat_id, e, exc_info=True)
        return "ERROR"


def _log_agent_decisions(messages: list) -> None:
    """Walk the agent's message list and log every tool call and its result."""
    tool_calls_found = []

    for msg in messages:
        if isinstance(msg, AIMessage) and getattr(msg, "tool_calls", None):
            for tc in msg.tool_calls:
                tool_calls_found.append(tc)
                args_str = ", ".join(
                    f"{k}={repr(v)}" for k, v in tc.get("args", {}).items()
                )
                logger.info(
                    "AGENT DECISION | tool: %s | args: %s",
                    tc.get("name", "?"),
                    args_str,
                )

        if isinstance(msg, ToolMessage):
            logger.info(
                "TOOL RESULT    | %s",
                msg.content[:200],
            )

    if not tool_calls_found:
        logger.info("AGENT DECISION | No action taken (no tools called)")
