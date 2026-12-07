#!/bin/bash
# Script de inicialização para o app de chat combinado + llama-server

echo "Iniciando llama-server..."
cd /app
LD_LIBRARY_PATH=/app/model/bin /app/model/bin/llama-server \
    -m /app/model/gemma-3-270m-it-Q4_0.gguf \
    --host 127.0.0.1 \
    --port 8080 &

# Aguardar o llama-server ficar pronto
echo "Aguardando o llama-server iniciar..."
for i in $(seq 1 30); do
    if curl -s http://127.0.0.1:8080/health >/dev/null; then
        echo "llama-server está pronto!"
        break
    fi
    sleep 1
done

# Iniciar o app FastHTML
echo "Iniciando o app de chat..."
exec /app/.venv/bin/python -u src/app.py --host 0.0.0.0 --port 5001