import logging
from typing import Optional

from langchain_core.tools import tool

from context import current_user_id
from services import event_service
from services.notification_service import notify_user
from agent import vectorstore

logger = logging.getLogger(__name__)


def _uid() -> str:
    return current_user_id.get()


@tool
def create_pending_event(
    title: str,
    date: str,
    chat_id: str,
    proposed_by: str,
    time: Optional[str] = None,
    description: Optional[str] = None,
    participants: Optional[str] = None,
) -> str:
    """Create a new pending event proposal.

    Args:
        title: Short name for the event.
        date: Event date in YYYY-MM-DD format.
        chat_id: The WhatsApp chat ID where the proposal was made.
        proposed_by: 'user' if the user proposed, or the contact phone number.
        time: Optional event time in HH:MM format.
        description: Optional description of the event.
        participants: Optional comma-separated phone numbers of participants.
    """
    uid = _uid()
    participant_list = (
        [p.strip() for p in participants.split(",") if p.strip()]
        if participants
        else []
    )
    event_data = {
        "title": title,
        "date": date,
        "time": time,
        "description": description,
        "chat_id": chat_id,
        "participants": participant_list,
        "proposed_by": proposed_by,
        "status": "pending",
    }
    event_id = event_service.create_event(uid, event_data)

    all_events = event_service.get_all_active_events(uid)
    vectorstore.rebuild_vectorstore(uid, all_events)

    logger.info(
        "EVENT CREATED (pending) | user: %s | id: %s | title: '%s' | date: %s",
        uid, event_id, title, date,
    )
    return f"Pending event created — ID: {event_id}"


@tool
def confirm_event(event_id: str) -> str:
    """Confirm a pending event, changing its status to confirmed.

    Args:
        event_id: The MongoDB ObjectId string of the event to confirm.
    """
    uid = _uid()
    event = event_service.get_event_by_id(uid, event_id)
    if not event:
        return f"Event {event_id} not found."
    if event["status"] != "pending":
        return f"Event {event_id} is already {event['status']}."

    event_service.update_event_status(uid, event_id, "confirmed")

    all_events = event_service.get_all_active_events(uid)
    vectorstore.rebuild_vectorstore(uid, all_events)

    logger.info(
        "EVENT CONFIRMED | user: %s | id: %s | title: '%s'",
        uid, event_id, event["title"],
    )
    return f"Event '{event['title']}' on {event['date']} confirmed successfully."


@tool
def cancel_event(event_id: str) -> str:
    """Cancel an event. Only call this after the user has confirmed cancellation.

    Args:
        event_id: The MongoDB ObjectId string of the event to cancel.
    """
    uid = _uid()
    event = event_service.get_event_by_id(uid, event_id)
    if not event:
        return f"Event {event_id} not found."

    event_service.update_event_status(uid, event_id, "cancelled")
    event_service.delete_pending_cancellation(uid, event_id)

    all_events = event_service.get_all_active_events(uid)
    vectorstore.rebuild_vectorstore(uid, all_events)

    notify_user(uid, f"Event '{event['title']}' on {event['date']} has been cancelled.")
    logger.info(
        "EVENT CANCELLED | user: %s | id: %s | title: '%s'",
        uid, event_id, event["title"],
    )
    return f"Event '{event['title']}' on {event['date']} has been cancelled."


@tool
def get_pending_events(chat_id: str) -> str:
    """Get all pending (unconfirmed) events for a specific chat.

    Args:
        chat_id: The WhatsApp chat ID to look up pending events for.
    """
    uid = _uid()
    events = event_service.get_pending_events_for_chat(uid, chat_id)
    if not events:
        return "No pending events for this chat."

    lines = []
    for e in events:
        time_str = f" at {e['time']}" if e.get("time") else ""
        lines.append(
            f"- ID: {e['_id']} | {e['title']} on {e['date']}{time_str} "
            f"(proposed by: {e['proposed_by']})"
        )
    return "\n".join(lines)


@tool
def get_schedule(start_date: str, end_date: str) -> str:
    """Get confirmed events in a date range.

    Args:
        start_date: Start of range in YYYY-MM-DD format.
        end_date: End of range in YYYY-MM-DD format.
    """
    uid = _uid()
    events = event_service.get_events_by_date_range(uid, start_date, end_date)
    if not events:
        return f"No confirmed events between {start_date} and {end_date}."

    lines = [f"Schedule from {start_date} to {end_date}:"]
    for e in events:
        time_str = f" at {e['time']}" if e.get("time") else ""
        lines.append(f"- {e['date']}{time_str}: {e['title']}")
        if e.get("description"):
            lines.append(f"  {e['description']}")
    return "\n".join(lines)


@tool
def search_events(query: str) -> str:
    """Semantic search over all events in the knowledge base.
    Use for queries like 'meetings with David' or 'events in March'.

    Args:
        query: Natural language search query.
    """
    uid = _uid()
    results = vectorstore.search(uid, query, k=5)
    if not results:
        return "No matching events found."

    lines = ["Matching events:"]
    for doc in results:
        lines.append(
            f"- {doc.page_content} (ID: {doc.metadata.get('event_id', 'N/A')})"
        )
    return "\n".join(lines)


@tool
def notify_user_tool(message: str) -> str:
    """Send a WhatsApp notification to the user's self-chat.
    Use for event confirmations and general updates (NOT for cancellation requests
    -- use request_cancellation_confirmation for those).

    Args:
        message: The notification message to send.
    """
    uid = _uid()
    notify_user(uid, message)
    return f"User notified: {message}"


@tool
def request_cancellation_confirmation(
    event_id: str,
    event_title: str,
    date: str,
    reason: str,
) -> str:
    """Ask the user whether to cancel a specific event.
    Stores the pending cancellation so the self-chat agent can resolve it when
    the user replies. Do NOT call cancel_event yet.

    Args:
        event_id: MongoDB ObjectId string of the event.
        event_title: Human-readable title of the event.
        date: Date of the event in YYYY-MM-DD format.
        reason: Why cancellation was detected (e.g. "David said he can't make it").
    """
    uid = _uid()
    event_service.store_pending_cancellation(uid, event_id, event_title, date, reason)

    message = (
        f"It looks like '{event_title}' on {date} may need to be cancelled "
        f"({reason}). Should I cancel it? (Event ID: {event_id})"
    )
    notify_user(uid, message)
    return f"Cancellation confirmation requested for event {event_id}."


@tool
def get_pending_cancellations() -> str:
    """Get all events awaiting the user's cancellation confirmation.
    Use this in self-chat when the user seems to be responding to a cancellation
    request (e.g. replies 'yes', 'go ahead', 'cancel it').
    """
    uid = _uid()
    items = event_service.get_all_pending_cancellations(uid)
    if not items:
        return "No cancellations are currently awaiting confirmation."

    lines = ["Events awaiting cancellation confirmation:"]
    for item in items:
        lines.append(
            f"- '{item['event_title']}' on {item['date']} "
            f"(Reason: {item['reason']}) — Event ID: {item['event_id']}"
        )
    return "\n".join(lines)
