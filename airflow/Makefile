# Atalhos para o Airflow local
.PHONY: up down rebuild rede

REDE = pipeline-avaliacoes-net

# Gera o .env na primeira execução
.env:
	./setup.sh

# Cria a rede compartilhada com o SFTP, se ainda não existir
rede:
	docker network inspect $(REDE) >/dev/null 2>&1 || docker network create $(REDE)

up: .env rede
	docker compose up -d

down:
	docker compose down

# Reconstrói a imagem (ex.: após alterar o requirements.txt)
rebuild: .env rede
	docker compose up -d --build
