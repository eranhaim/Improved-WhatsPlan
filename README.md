# WhatsApp Schedule Agent

Multi-user AI-powered calendar management that monitors WhatsApp conversations, detects event proposals, and manages schedules automatically.

## Features

- **Multi-user support** — anyone can connect by scanning a QR code
- **Web dashboard** — manage sessions, connect/disconnect WhatsApp accounts
- **Two-way event acceptance** — events are only confirmed when both parties agree
- **Cancellation detection** — asks for user confirmation before cancelling
- **Per-user, per-chat memory** — isolated conversation context (MongoDB-backed)
- **Semantic event search** — per-user FAISS vector store for natural language queries
- **Schedule queries** — ask for your schedule in any time frame via self-chat
- **Group chat filtering** — only monitors personal chats

## Prerequisites

- Python 3.10+
- MongoDB running locally or remotely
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
| `OPENAI_API_KEY` | Your OpenAI API key |
| `MONGODB_URI` | MongoDB connection string (default: `mongodb://localhost:27017`) |
| `MONGODB_DB_NAME` | Database name (default: `whatsapp_schedule`) |
| `NEONIZE_DB_PATH` | Neonize session database path (default: `neonize_sessions.db`) |
| `FAISS_INDEX_PATH` | Local path for FAISS index files (default: `faiss_index`) |
| `WEB_HOST` | Web server host (default: `0.0.0.0`) |
| `WEB_PORT` | Web server port (default: `8000`) |

4. Run the server:

```bash
python main.py
```

5. Open `http://localhost:8000` and click **Connect WhatsApp** to scan a QR code.

## How It Works

### Connecting

1. Visit the web dashboard at `http://localhost:8000`
2. Click "Connect WhatsApp" and scan the QR code with your phone
3. The agent begins monitoring your WhatsApp chats immediately

### Automatic Event Detection

The agent monitors all personal WhatsApp chats for each connected user. When a conversation contains an event proposal:

1. One party proposes: *"Want to meet on 15/03?"*
2. The other party confirms: *"Sure, sounds good!"*
3. The agent creates the event and notifies the user via self-chat.

This works both ways — the user can propose events or receive proposals.

### Schedule Queries

Send a message to yourself in WhatsApp ("Message yourself") to interact with the agent:

- *"What's my schedule for next week?"*
- *"Do I have any meetings with David?"*
- *"Am I free on March 20th?"*

### Cancellation

When either party signals cancellation (e.g. *"I can't make it"*), the agent sends a confirmation request before cancelling.

## Architecture

```
Browser (Dashboard)
  ├── GET  /              → Session list
  ├── GET  /connect       → QR code page
  ├── POST /api/connect   → Create new Neonize session
  └── WS   /ws/qr/{id}   → Stream QR codes to browser

Neonize (per-user WhatsApp client)
  └── MessageEv → message_handler → LangChain Agent (per-user)
                                      ├── MongoDB (events + memory, user-scoped)
                                      ├── FAISS (semantic search, per-user index)
                                      └── WhatsApp self-chat notifications
```

Each user's data (events, agent memory, FAISS index) is fully isolated by their WhatsApp JID. The FAISS vector store is rebuilt from MongoDB on every event change.
