# Etapa 1: gera os dados fictícios durante a build
FROM python:3.12-slim AS gerador
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY gerar_dados.py .
RUN python gerar_dados.py > /02_dados.sql

# Etapa 2: PostgreSQL com os scripts executados na primeira inicialização
FROM postgres:16
COPY sql/01_estrutura.sql /docker-entrypoint-initdb.d/
COPY --from=gerador /02_dados.sql /docker-entrypoint-initdb.d/
