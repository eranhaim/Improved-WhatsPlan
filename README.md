# WhatsApp Schedule Agent

AI-powered calendar management that monitors your WhatsApp conversations, detects event proposals, and manages your schedule automatically.

## Features

- **Two-way event acceptance** — events are only confirmed when both parties agree
- **Cancellation detection** — asks for your confirmation before cancelling
- **Per-chat memory** — each WhatsApp conversation has its own context (MongoDB-backed)
- **Semantic event search** — FAISS vector store lets you query events naturally
- **Schedule queries** — ask for your schedule in any time frame via self-chat
- **Group chat filtering** — only monitors personal chats

## Prerequisites

- Python 3.10+
- MongoDB running locally or remotely
- [GreenAPI](https://green-api.com) account with an active instance
- OpenAI API key

## Setup

1. Install dependencies:

```bash
pip install -r requirements.txt
```

2. Copy `.env.example` to `.env` and fill in your credentials:

```bash
cp .env.example .env
```

3. Configure `.env`:

| Variable | Description |
|---|---|
| `GREENAPI_ID_INSTANCE` | Your GreenAPI instance ID |
| `GREENAPI_API_TOKEN` | Your GreenAPI API token |
| `OPENAI_API_KEY` | Your OpenAI API key |
| `MONGODB_URI` | MongoDB connection string (default: `mongodb://localhost:27017`) |
| `MONGODB_DB_NAME` | Database name (default: `whatsapp_schedule`) |
| `USER_PHONE_NUMBER` | Your WhatsApp phone number without `+` (e.g. `972501234567`) |
| `FAISS_INDEX_PATH` | Local path for FAISS index files (default: `faiss_index`) |

4. In your GreenAPI instance settings, enable:
   - Receive incoming messages (`incomingWebhook`)
   - Receive outgoing messages sent from phone (`outgoingMessageWebhook`)

5. Run the agent:

```bash
python main.py
```

## How It Works

### Automatic Event Detection

The agent monitors all personal WhatsApp chats. When a conversation contains an event proposal:

1. One party proposes: *"Want to meet on 15/03?"*
2. The other party confirms: *"Sure, sounds good!"*
3. The agent creates the event and notifies you via self-chat.

This works both ways — you can propose events or receive proposals.

### Schedule Queries

Send a message to yourself in WhatsApp ("Message yourself") to interact with the agent:

- *"What's my schedule for next week?"*
- *"Do I have any meetings with David?"*
- *"Am I free on March 20th?"*

### Cancellation

When either party signals cancellation (e.g. *"I can't make it"*), the agent sends you a confirmation request before cancelling.

## Architecture

```
GreenAPI polling → message_handler (filter groups) → LangChain Agent
                                                         ├── MongoDB (events + chat memory)
                                                         ├── FAISS (semantic event search)
                                                         └── WhatsApp notifications
```

The FAISS vector store is fully rebuilt from MongoDB on every event change, keeping it in perfect sync with the source of truth.
