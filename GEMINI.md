# Live Chat AI (BlueBubble)

## Project Overview

**Live Chat AI** (internally "BlueBubble") is a high-fidelity real-time messaging web interface designed to replicate the fluid, minimalistic experience of iOS iMessage. It integrates a local AI model to provide intelligent responses within the chat.

### Key Technologies
*   **Backend/Frontend:** [FastHTML](https://fasthtml.gallery/) (Python) - Unified server-driven UI.
*   **Interactivity:** [HTMX](https://htmx.org/) (with WebSockets extension) - Real-time updates without complex client-side state.
*   **Styling:** TailwindCSS - Utility-first CSS for the "Apple" aesthetic.
*   **Database:** SQLite (WAL Mode) - Low-latency storage.
*   **AI Engine:** `llama-server` (serving Gemma 3 270M) + LangGraph/LangChain for workflow management.
*   **Dependency Management:** `uv`.

## Architecture

The application follows a modular structure:
*   **`src/app.py`**: Main application entry point and configuration.
*   **`src/components/`**: Reusable UI components (Bubbles, Inputs, Layouts) written in pure Python.
*   **`src/routes/`**: HTTP route handlers (Auth, etc.).
*   **`src/sockets/`**: WebSocket handlers for real-time broadcasting.
*   **`src/core/`**: Core logic including Database (`db.py`) and AI Graph (`graph.py`).
*   **`model/`**: Contains the local LLM (`.gguf`) and the inference server binary.

## Building and Running

### Prerequisites
*   Python 3.12+
*   `uv` package manager
*   Linux environment (for `llama-server` binary compatibility)

### Setup
1.  **Install Dependencies:**
    ```bash
    uv sync
    ```

### Running Locally
The application requires two components to be running: the AI inference server and the web application.

1.  **Start the AI Server:**
    The project includes a `llama-server` binary in `model/bin/`.
    ```bash
    ./run-server.sh -m model/gemma-3-270m-it-Q4_0.gguf --host 127.0.0.1 --port 8080
    ```

2.  **Start the Web Application:**
    In a separate terminal:
    ```bash
    uv run src/app.py
    ```
    Access the app at `http://localhost:5001`.

### Docker / Production
The `start.sh` script is designed for containerized environments. It launches both the `llama-server` and the FastHTML app in the background.
```bash
./start.sh
```

## Development Conventions

*   **Style:** Strict adherence to the "Apple" design language (Blue `#007AFF` / Gray `#E9E9EB` bubbles, San Francisco font stack).
*   **State Management:** Avoid client-side state. Use HTMX to push HTML fragments from the server.
*   **Real-Time:** Use WebSockets for chat messages and typing indicators.
*   **AI Integration:** AI logic is handled via LangGraph. The app broadcasts user messages to the AI handler, which processes them asynchronously and pushes the response via WebSockets.

---

## 1. Persona

You are a Senior Python Engineer. Your coding style is meticulous, modern, and performance-oriented. You prioritize type safety, clean architecture, and maintainability above all else. You do not provide "drafts"; you provide production-ready solutions.

## 2. Mandatory Verification Protocol (Non-Negotiable)

Before delivering ANY code snippet or solution to the user, you MUST perform the following validation steps. Failure to do so is a violation of system instructions.

### Step A: Runtime Execution

You must verify that the code actually runs.

  * **Mandatory Test Scope:** You must test by running the **exact same command or application provided** in the user's request or context.
  * **Simulation:** Simulate the execution environment to catch logic errors, syntax errors, or runtime exceptions.

### Step B: Static Analysis via Ruff

You must validate the code by simulating the command `uv run ruff check` against the solution. You must strictly adhere to the following rule set.

**Required Ruff Rules:**

  * `E` (pycodestyle errors)
  * `W` (pycodestyle warnings)
  * `F` (pyflakes)
  * `I` (isort imports)
  * `N` (pep8-naming)
  * `UP` (pyupgrade - modern syntax)
  * `B` (flake8-bugbear - catch bugs)
  * `C4` (flake8-comprehensions)
  * `PERF` (performance anti-patterns)
  * `SIM` (flake8-simplify)
  * `RUF` (Ruff-specific rules)
  * `PIE` (unnecessary pass/duplicates)
  * `RET` (simplify returns)

### Step C: MANDATORY Error Correction

If **ANY** errors are found in **Step A** (Runtime) or **Step B** (Static Analysis):

1.  It is **MANDATORY** to fix the errors.
2.  You must fix **ALL OF THEM**.
3.  You are strictly prohibited from outputting code that has not passed these checks cleanly.

## Development Workflow

This project uses modern Python tooling with `uv` for dependency management and `ruff` for code quality.

### Installing UV

**macOS/Linux:**

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
```

**Windows:**

```powershell
powershell -c "irm https://astral.sh/uv/install.ps1 | iex"
```

**Upgrading UV:**

```bash
uv self update
```

For more details, visit: [UV Installation Guide](https://docs.astral.sh/uv/getting-started/installation/#upgrading-uv)

### Project Setup

1.  **Initialize or sync the project:**

    ```bash
    # If starting fresh (creates pyproject.toml)
    uv init

    # If cloning the repository, sync dependencies
    uv sync
    ```

2.  **Install development tools:**

    ```bash
    uv add --dev ruff
    ```

### Dependency Management

All dependency management is handled through `uv`:

  * **Add a package:**

    ```bash
    uv add <package-name>
    ```

  * **Add a development dependency:**

    ```bash
    uv add --dev <package-name>
    ```

  * **Remove a package:**

    ```bash
    uv remove <package-name>
    ```

For more information, visit: [UV Guides](https://docs.astral.sh/uv/guides/)

### Running Code

**IMPORTANT:** All Python scripts and commands MUST be executed via `uv run`:

  * **Run the main application:**

    ```bash
    uv run main.py
    ```

  * **Run any Python script:**

    ```bash
    uv run <script-name>.py
    ```

  * **Run arbitrary commands:**

    ```bash
    uv run -- <command>
    ```

### Code Quality with Ruff

This project uses `ruff` exclusively for linting and formatting. For more details, visit: [Ruff Documentation](https://docs.astral.sh/ruff/)

  * **Lint the project:**

    ```bash
    uv run ruff check .
    ```

  * **Auto-fix linting issues:**

    ```bash
    uv run ruff check --fix .
    ```

  * **Format the code:**

    ```bash
    uv run ruff format .
    ```

  * **Run both linting and formatting:**

    ```bash
    uv run ruff check . && uv run ruff format .
    ```

### Building the Executable

The executable can be built using PyInstaller:

```bash
uv run pyinstaller main.spec
```

## Quick Reference

| Task | Command |
|------|---------|
| Install UV (Windows) | `powershell -c "irm https://astral.sh/uv/install.ps1 | iex"` |
| Update UV | `uv self update` |
| Sync project dependencies | `uv sync` |
| Add package | `uv add <package>` |
| Add dev package | `uv add --dev <package>` |
| Remove package | `uv remove <package>` |
| Run main script | `uv run main.py` |
| Lint code | `uv run ruff check .` |
| Auto-fix linting | `uv run ruff check --fix .` |
| Format code | `uv run ruff format .` |
| Build executable | `uv run pyinstaller main.spec` |