# BlueBubble Chat AI with Gemma 3, LangGraph and Langfuse

<img src="https://ai.google.dev/static/gemma/images/gemma3.png" alt="Gemma 3 Logo" height="400">

A minimalist chat interface integrated with a local AI model (Gemma 3) via LangGraph, with full observability and telemetry powered by Langfuse.

## Features

- **Local AI**: Local inference using `llama-server` with the Gemma 3 270M model.
- **Telemetry**: Complete execution and workflow tracing via Langfuse.
- **Real-Time Updates**: Instant streaming responses using WebSockets and HTMX.
- **Dockerised**: Straightforward deployment using Docker Compose.

## Quick Start

To run the project locally or on a staging server:

1. Clone the repository:
   ```bash
   git clone https://github.com/io-manenti/gemma-live-chat.git
   cd gemma-live-chat
   ```
2. Build and start the services:
   ```bash
   docker compose up --build -d
   ```
   *The project ships with default development credentials preconfigured for quick local testing.*

## Deployment

Deployment is streamlined to run entirely with Docker Compose. Both source code and static assets are bundled directly into the image during the build for portability.

- **Persistence**: The SQLite database is stored in the `./database` volume.
- **Configuration**: Langfuse keys and other secrets can be customised in `.env` (based on `.env.example`), whilst functional defaults are provided for quick local testing.

## Docker Services

| Service | URL | Description |
| :--- | :--- | :--- |
| **Live Chat AI** | [http://localhost:5001](http://localhost:5001) | Main web chat interface. |
| **Llama Server** | *Internal (Port 8080)* | Gemma 3 inference server running inside the application container. |
| **Langfuse** | [http://localhost:3000](http://localhost:3000) | AI telemetry and observability dashboard. |
| **PostgreSQL** | *Internal* | Persistent database for Langfuse. |

### Default Langfuse Credentials (Local Development)

| Field | Value |
| :--- | :--- |
| **Email** | `admin@example.com` |
| **Password** | `admin123` |

## Full Documentation

For architecture details, development guidelines and verification protocols, see [GEMINI.md](./GEMINI.md).
