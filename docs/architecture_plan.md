# Project Architecture & Design Plan: BlueBubble

## 1. Executive Summary
**BlueBubble** is a high-fidelity real-time messaging web interface designed to replicate the fluid, minimalistic, and responsive experience of iOS iMessage. Built on a modern Python stack, it prioritizes "perceived performance" through optimistic UI updates and low-latency WebSocket communication. The goal is to bridge the gap between native app fluidity and browser accessibility.

## 2. Technical Stack & Real-Time Strategy

### Core Technologies
- **Language:** Python 3.14 (leveraging modern type hinting and async features)
- **Package Manager:** `uv` (for fast, reliable dependency resolution and workspace management)
- **Web Framework:** **FastHTML**
    - Chosen for its ability to unify backend logic with frontend interactivity using pure Python.
- **Frontend Interactivity:** **HTMX** (with WebSockets extension)
    - **Strategy:** We will avoid complex client-side state management (like React/Vue) in favor of Server-Driven UI.
    - **Real-Time:** Persistent WebSocket connections will push HTML fragments to clients for incoming messages, reading indicators, and typing status.
- **Styling:** **TailwindCSS** (via CDN or standalone CLI for build)
    - Utility-first approach for rapid replication of Apple's precise design tokens.
- **Database:** **SQLite** (WAL Mode)
    - **Rationale:** Single-file simplicity, extremely low latency for read-heavy chat logs, and native support in Python. WAL (Write-Ahead Logging) mode enables sufficient concurrency for a chat app.

### Real-Time Strategy
1.  **Connection:** usage of `hx-ws="connect:/ws/chat/{room_id}"` to establish per-conversation channels.
2.  **Messaging:**
    - **Send:** Standard HTML form submission (POST) via HTMX. The server validates and saves to DB.
    - **Broadcast:** The server pushes an HTML fragment (the new message bubble) to all subscribers of the room.
    - **Optimistic UI:** (Optional advanced phase) Use `hx-on:htmx:before-request` to immediately append a "sending..." bubble before server confirmation.
3.  **Typing Indicators:** Throttle `keyup` events sent via WebSocket to broadcast "User X is typing..." states.

## 3. Visual Design System (The 'Apple' Aesthetic)

### Color Palette
- **Primary (BlueBubble):** `#007AFF` (Self-sent messages, active states)
    - Text: `#FFFFFF`
- **Secondary (GrayBubble):** `#E9E9EB` (Incoming messages, search bars)
    - Text: `#000000`
- **Tertiary (Canvas):** `#FFFFFF` (Backgrounds)
- **System Gray:** `#8E8E93` (Timestamps, subtle borders)

### "Feel" & Physics
- **Bubble Geometry:**
    - Standard radius: `18px`
    - "Tail" logic: CSS clip-paths or pseudo-elements to render the message tail on the last message in a burst.
    - Grouping: Consecutive messages from the same user have reduced vertical spacing and hidden tails/avatars until the last message.
- **Scroll Behavior:**
    - **Elasticity:** CSS `overscroll-behavior-y: contain` to mimic native scroll bounce.
    - **Sticky Bottom:** New messages must seamlessly trigger a smooth scroll to the bottom.
- **Typography:**
    - San Francisco (Apple system font) clone or fallbacks: `-apple-system, BlinkMacSystemFont, "Inter", sans-serif`.

## 4. File Directory Structure

We will use a `uv` compatible workspace layout, keeping concerns separated but accessible.

```text
bluebubble/
├── .venv/                  # Managed by uv
├── assets/                 # Static files (images, compiled CSS)
│   ├── css/
│   │   └── output.css      # Tailwind output
│   └── js/
│       └── observer.js     # Small intersection observers for scroll/read receipts
├── database/
│   └── db.sqlite3          # SQLite database (WAL enabled)
├── docs/
│   └── architecture_plan.md
├── src/
│   ├── __init__.py
│   ├── app.py              # Application entry point & configuration
│   ├── core/
│   │   ├── config.py       # Global settings
│   │   └── db.py           # Database connection & querying utils
│   ├── models/
│   │   ├── __init__.py
│   │   ├── users.py        # User dataclasses/tables
│   │   └── messages.py     # Message & Conversation dataclasses
│   ├── routes/
│   │   ├── __init__.py
│   │   ├── auth.py         # Login/Signup/Session
│   │   └── chat.py         # Main view logic (renders the shell)
│   ├── sockets/
│   │   ├── __init__.py
│   │   └── chat_ws.py      # WebSocket handlers (connections, broadcasting)
│   └── components/         # Reusable FastHTML components (pure Python functions)
│       ├── bubbles.py      # Message bubble renderers
│       ├── inputs.py       # Chat input bar
│       └── layouts.py      # Main shell layout
├── pyproject.toml          # uv dependency definition
└── tailwind.config.js      # Tailwind configuration
```

## 5. Data Models (Schema)

We will use Python 3.14 Dataclasses, likely mapped to SQLite via a lightweight ORM (like `sqlite-minutils` or raw `apsw` wrapper provided by FastHTML's `fast_app`).

### User
```python
@dataclass
class User:
    id: int
    username: str
    avatar_url: str | None
    created_at: datetime
    # status: str (online/offline) - handled in-memory/Redis later
```

### Conversation
```python
@dataclass
class Conversation:
    id: int
    name: str | None # For group chats, else derived from participants
    is_group: bool
    last_message_at: datetime
```

### Participant
```python
@dataclass
class Participant:
    conversation_id: int
    user_id: int
    joined_at: datetime
```

### Message
```python
@dataclass
class Message:
    id: int
    conversation_id: int
    sender_id: int
    content: str
    attachment_url: str | None
    attachment_type: str | None # 'image', 'video', 'file' or None
    created_at: datetime
    read_at: datetime | None # Null if unread
```

## 6. Implementation Roadmap

### Phase 1: Environment & Foundation
- Initialize `uv` project.
- specific FastHTML setup with `fast_app`.
- Configure SQLite connection + Table creation.
- Set up TailwindCSS watcher.
- **Deliverable:** A "Hello World" FastHTML page serving styled HTML.

### Phase 2: Core UI & Layout (Static)
- Build the "Shell": Sidebar (contacts) and Main Canvas (chat).
- Implement `MessageBubble` component with conditional styling (Me vs. Them).
- Implement grouping logic (same sender = grouped visual).
- **Deliverable:** A static page looking exactly like iMessage with mock data.

### Phase 3: Real-Time & Interactivity
- Implement simple Authentication (Session based).
- Hook up WebSockets for basic "Echo" chat.
- Persist messages to SQLite.
- Implement "Live Append" via HTMX WS extension.
- **Deliverable:** Functional chat where two browser windows can exchange messages.

### Phase 4: Polish & "The Feels"
- Scroll-to-bottom logic on new message.
- "Typing..." indicators (transient WS events).
- Elastic scroll and refined animations.
- Sound effects (pop!).
- **Deliverable:** The final BlueBubble Experience.
