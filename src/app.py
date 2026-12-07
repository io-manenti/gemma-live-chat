import asyncio
import os

import httpx
from fasthtml.common import *
from fasthtml.common import (
    H1,
    A,
    Div,
    FileResponse,
    I,
    Link,
    RedirectResponse,
    Script,
    Span,
    Style,
    Title,
    fast_app,
    serve,
    to_xml,
)
from langchain_core.messages import HumanMessage

from components.bubbles import ChatCanvas, MessageBubble
from components.inputs import ChatInput
from components.layouts import ChatHeader, MainLayout, Sidebar
from core.db import db, init_db
from core.graph import app as chat_graph
from core.telemetry import create_trace_handler, langfuse_client, log_error
from routes.auth import setup_auth
from sockets.chat_ws import broadcast_message, setup_websockets

# Endpoint do llama-server local (ambos os serviços rodam no mesmo container)
LLAMA_SERVER_URL = "http://127.0.0.1:8080/v1/chat/completions"

# Inicializar banco de dados
init_db()

# Configuração do app FastHTML com suporte a Tailwind e FontAwesome
hdrs = (
    Link(rel="stylesheet", href="https://cdn.jsdelivr.net/npm/tailwindcss@2.2.19/dist/tailwind.min.css"),
    Link(rel="stylesheet", href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.0.0/css/all.min.css"),
    # Extensão WebSockets do HTMX
    Script(src="https://unpkg.com/htmx-ext-ws@2.0.1/ws.js"),
    Script(src="https://unpkg.com/picmo@latest/dist/umd/index.js"),
    Script(src="/assets/js/chat.js?v=2"),
    Style("""
        :root {
            --apple-blue: #007AFF;
            --apple-gray: #E9E9EB;
            --apple-gradient-start: #007AFF;
            --apple-gradient-end: #0062CC;
            --apple-system-font: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
        }
        body { font-family: var(--apple-system-font); background-color: #ffffff; }

        .bubble-me {
            background: linear-gradient(180deg, var(--apple-gradient-start) 0%, var(--apple-gradient-end) 100%);
            color: white;
            position: relative;
            box-shadow: 0 1px 2px rgba(0,0,0,0.1);
        }
        .bubble-them {
            background-color: var(--apple-gray);
            color: black;
            position: relative;
        }

        /* Caudas das mensagens */
        .rounded-br-sm::after {
            content: ""; position: absolute; bottom: 0; right: -4px;
            width: 10px; height: 10px;
            background: var(--apple-gradient-end);
            clip-path: polygon(0 0, 100% 100%, 0 100%);
        }
        .rounded-bl-sm::after {
            content: ""; position: absolute; bottom: 0; left: -4px;
            width: 10px; height: 10px;
            background: var(--apple-gray);
            clip-path: polygon(0 100%, 100% 100%, 100% 0);
        }

        /* Sobrescritas de estilo de entrada */
        input:focus { box-shadow: none !important; }

        /* Barra de rolagem personalizada */
        ::-webkit-scrollbar { width: 6px; }
        ::-webkit-scrollbar-track { background: transparent; }
        ::-webkit-scrollbar-thumb { background: rgba(0,0,0,0.2); border-radius: 10px; }
        ::-webkit-scrollbar-thumb:hover { background: rgba(0,0,0,0.3); }

        @keyframes send-bounce {
            0% { transform: scale(1); }
            50% { transform: scale(1.2); }
            100% { transform: scale(1); }
        }
        .animate-bounce-pop {
            animation: send-bounce 0.3s ease-out;
        }

        @keyframes bounce-in {
            0% { transform: scale(0.5); opacity: 0; }
            70% { transform: scale(1.05); }
            100% { transform: scale(1); opacity: 1; }
        }
        .animate-bounce-in {
            animation: bounce-in 0.4s cubic-bezier(0.175, 0.885, 0.32, 1.275) forwards;
            transform-origin: bottom;
        }
    """)
)

# Inicialização do App com suporte a sessão
app, rt = fast_app(hdrs=hdrs, ws_hdr=True, pico=False)
setup_auth(app)
setup_websockets(app)

# Servir arquivos estáticos do diretório assets
@app.get("/assets/{path:path}")
async def serve_assets(path: str):
    return FileResponse(f"assets/{path}")

@rt("/")
def get(session):
    if "user_id" not in session:
        return RedirectResponse("/login")

    user_id = session["user_id"]
    session["username"]

    # Seleção simples de sala (padrão 1)
    room_id = 1

    contacts = [
        {"name": "Chat Geral", "last_msg": "Bem-vindo ao BlueBubble!", "time": "9:41 AM", "is_active": True},
    ]

    # Buscar mensagens reais do BD
    db_msgs = list(db.t.messages.rows_where("conversation_id = ?", [room_id], order_by="created_at"))
    messages = []
    prev_sender = None

    for i, m in enumerate(db_msgs):
        sender_id = m["sender_id"]
        is_me = sender_id == user_id

        # Determinar agrupamento
        is_first = (sender_id != prev_sender)
        is_last = (i == len(db_msgs) - 1 or db_msgs[i+1]["sender_id"] != sender_id)

        messages.append({
            "content": m["content"],
            "sender_name": "Usuário",
            "is_me": is_me,
            "is_first_in_group": is_first,
            "is_last_in_group": is_last
        })
        prev_sender = sender_id

    sidebar = Sidebar(contacts)

    # Criar o cabeçalho do chat
    header = ChatHeader("Chat Geral", subtitle="2 participantes")

    # Envolver canvas na conexão WS
    canvas = Div(hx_ext="ws", ws_connect=f"/ws/chat/{room_id}", cls="flex-1 flex flex-col min-h-0 min-w-0")(
        Div(id="typing-indicator", cls="text-xs text-gray-400 h-4 ml-4 mb-2"),
        ChatCanvas(messages)
    )
    footer = ChatInput(room_id)

    return Title("BlueBubble"), MainLayout(sidebar, header, canvas, footer)

async def handle_ai_response(msg, room_id, username):
    print(f"IA: Mensagem de entrada: {msg}")

    # Criar manipulador de rastreamento com metadados
    langfuse_handler = create_trace_handler(
        user_id=username,
        room_id=room_id,
        input_message=msg
    )

    ai_response = None
    try:
        # Invocar o workflow LangGraph
        inputs = {
            "messages": [HumanMessage(content=msg)],
            "user_id": username,
            "username": username,
            "intent": "desconhecida"
        }

        print("IA: Invocando LangGraph com Telemetria...")
        result = await chat_graph.ainvoke(
            inputs,
            config={"callbacks": [langfuse_handler]}
        )

        # Extrair resposta da última mensagem no estado
        messages = result["messages"]
        if messages:
            last_msg = messages[-1]
            ai_response = last_msg.content
            print(f"IA: Resposta recebida: {ai_response[:50]}...")
        else:
            ai_response = "[Erro da IA: Nenhuma resposta gerada]"

    except Exception as e:
        print(f"IA: Exceção: {e}")
        ai_response = f"[Erro da IA: {e!s}]"
        # Registrar erro no Langfuse
        log_error(langfuse_handler, e, {"room_id": room_id, "input": msg})
    finally:
        langfuse_client.flush()

    # Transmitir resposta da IA para TODOS via WebSocket
    if ai_response:
        print("BROADCAST: Transmitindo resposta da IA")
        await broadcast_message(ai_response, 0, "Assistente IA", room_id)

@rt("/send/{room_id}")
async def post(room_id: int, msg: str, session):
    if "user_id" not in session:
        return "Não autorizado", 401

    user_id = session["user_id"]
    username = session["username"]

    # 1. Transmitir mensagem do usuário para OUTROS via WebSocket
    # Excluir o remetente para evitar duplicação
    print(f"BROADCAST: Preparando para transmitir mensagem do usuário: {msg}")
    await broadcast_message(msg, user_id, username, room_id, exclude_user_id=user_id)

    # 2. Disparar resposta da IA em segundo plano para retornar rapidamente
    asyncio.create_task(handle_ai_response(msg, room_id, username))  # noqa: RUF006

    # 3. Retornar bolha local do usuário (alvo HTMX)
    return MessageBubble(content=msg, sender_name=username, is_me=True, is_first_in_group=True, is_last_in_group=True)

@rt("/typing/{room_id}")
async def typing(room_id: int, session):
    if "user_id" not in session:
        return None
    # Transmitir "Usuário está digitando..."
    from sockets.chat_ws import subscribers
    username = session["username"]
    indicator = Div(f"{username} está digitando...", id="typing-indicator", hx_swap_oob="true")
    for send in list(subscribers):
        await send({"type": "websocket.send", "text": to_xml(indicator)})
    return ""


@rt("/health")
async def health_page():
    """Endpoint de verificação de saúde mostrando o status de todos os serviços."""
    services = []
    overall_status = "saudável"

    # Verificar App de Chat (self)
    services.append({
        "name": "App de Chat",
        "url": "http://localhost:5001",
        "status": "saudável",
        "icon": "fa-comments",
        "color": "#10B981"
    })

    # Verificar Langfuse
    # URL interna para verificação de saúde (dentro da rede Docker)
    langfuse_internal = os.getenv("LANGFUSE_HOST", "http://localhost:3000")
    # URL externa para exibição (o que os usuários acessam)
    langfuse_external = "http://localhost:3000"

    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            resp = await client.get(f"{langfuse_internal}/api/public/health")
            if resp.status_code == 200:
                data = resp.json()
                services.append({
                    "name": "Langfuse",
                    "url": langfuse_external,
                    "status": "saudável",
                    "version": data.get("version", "desconhecida"),
                    "icon": "fa-chart-line",
                    "color": "#10B981"
                })
            else:
                services.append({
                    "name": "Langfuse",
                    "url": langfuse_external,
                    "status": "instável",
                    "icon": "fa-chart-line",
                    "color": "#EF4444"
                })
                overall_status = "degradado"
    except Exception as e:
        services.append({
            "name": "Langfuse",
            "url": langfuse_external,
            "status": "inacessível",
            "error": str(e),
            "icon": "fa-chart-line",
            "color": "#EF4444"
        })
        overall_status = "degradado"

    # Verificar Servidor LLM
    llm_url = "http://127.0.0.1:8080"
    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            resp = await client.get(f"{llm_url}/health")
            if resp.status_code == 200:
                services.append({
                    "name": "Servidor LLM",
                    "url": llm_url,
                    "status": "saudável",
                    "icon": "fa-robot",
                    "color": "#10B981"
                })
            else:
                services.append({
                    "name": "Servidor LLM",
                    "url": llm_url,
                    "status": "instável",
                    "icon": "fa-robot",
                    "color": "#EF4444"
                })
                overall_status = "degradado"
    except Exception as e:
        services.append({
            "name": "Servidor LLM",
            "url": llm_url,
            "status": "inacessível",
            "error": str(e),
            "icon": "fa-robot",
            "color": "#EF4444"
        })
        overall_status = "degradado"

    # Construir cartões de serviço
    cards = []
    for svc in services:
        status_badge = Span(
            svc["status"].upper(),
            cls="px-3 py-1 rounded-full text-xs font-bold text-white",
            style=f"background-color: {svc['color']}"
        )

        card_content = [
            Div(cls="flex items-center justify-between mb-4")(
                Div(cls="flex items-center gap-3")(
                    I(cls=f"fas {svc['icon']} text-2xl", style=f"color: {svc['color']}"),
                    Span(svc["name"], cls="text-lg font-semibold text-gray-800")
                ),
                status_badge
            ),
            Div(cls="text-sm text-gray-500")(
                Span(svc["url"])
            )
        ]

        if "version" in svc:
            card_content.append(Div(cls="text-xs text-gray-400 mt-2")(f"Versão: {svc['version']}"))
        if "error" in svc:
            card_content.append(Div(cls="text-xs text-red-400 mt-2")(f"Erro: {svc['error'][:50]}..."))

        cards.append(
            Div(cls="bg-white rounded-xl shadow-lg p-6 hover:shadow-xl transition-shadow")(
                *card_content
            )
        )

    # Cor do status geral
    status_color = "#10B981" if overall_status == "saudável" else "#F59E0B"

    page_content = Div(cls="min-h-screen bg-gradient-to-br from-gray-50 to-gray-100 p-8")(
        Div(cls="max-w-4xl mx-auto")(
            # Cabeçalho
            Div(cls="text-center mb-12")(
                H1("Saúde do Sistema", cls="text-4xl font-bold text-gray-800 mb-4"),
                Div(
                    cls="inline-flex items-center gap-2 px-4 py-2 rounded-full",
                    style=f"background-color: {status_color}20",
                )(
                    Div(cls="w-3 h-3 rounded-full animate-pulse", style=f"background-color: {status_color}"),
                    Span(overall_status.upper(), cls="font-semibold", style=f"color: {status_color}")
                )
            ),
            # Grade de serviços
            Div(cls="grid md:grid-cols-3 gap-6")(
                *cards
            ),
            # Rodapé
            Div(cls="text-center mt-8 text-sm text-gray-400")(
                "BlueBubble Live Chat AI • ",
                A("Voltar ao Chat", href="/", cls="text-blue-500 hover:underline")
            )
        )
    )

    return Title("Verificação de Saúde"), page_content

if __name__ == "__main__":
    serve()
