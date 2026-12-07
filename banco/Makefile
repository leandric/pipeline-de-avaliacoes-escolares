# Atalhos para o PostgreSQL local
.PHONY: up down rebuild reset rede

REDE = pipeline-avaliacoes-net

# Cria a rede compartilhada com o Airflow e o SFTP, se ainda não existir
rede:
	docker network inspect $(REDE) >/dev/null 2>&1 || docker network create $(REDE)

up: rede
	docker compose up -d

down:
	docker compose down

# Reconstrói a imagem e recria o contêiner (mantém os dados já gravados)
rebuild: rede
	docker compose build --pull
	docker compose up -d --force-recreate

# APAGA os dados e recria o banco do zero com a carga inicial
reset: rede
	docker compose down -v
	docker compose up -d --build
