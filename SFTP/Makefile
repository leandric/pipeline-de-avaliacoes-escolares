# Atalhos para o servidor SFTP local
.PHONY: up down rebuild rede

REDE = pipeline-avaliacoes-net
CHAVES = keys/ssh_host_ed25519_key keys/ssh_host_rsa_key

# Gera as chaves do servidor na primeira execução
keys/ssh_host_ed25519_key:
	mkdir -p keys
	ssh-keygen -q -t ed25519 -N '' -f $@

keys/ssh_host_rsa_key:
	mkdir -p keys
	ssh-keygen -q -t rsa -b 4096 -N '' -f $@

# Cria a rede compartilhada com o Airflow, se ainda não existir
rede:
	docker network inspect $(REDE) >/dev/null 2>&1 || docker network create $(REDE)

up: $(CHAVES) rede
	docker compose up -d

down:
	docker compose down

# Baixa a imagem mais recente e recria o contêiner
rebuild: $(CHAVES) rede
	docker compose up -d --pull always --force-recreate
