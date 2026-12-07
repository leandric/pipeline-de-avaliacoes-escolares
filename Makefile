# Atalhos para toda a estrutura: banco, SFTP, gerador de avaliações e Airflow
.PHONY: init up down rebuild

# Compose do banco, usado para esperar o healthcheck antes de gerar as provas
BANCO = docker compose -f banco/docker-compose.yaml

IMAGEM_AIRFLOW = pipeline-avaliacoes-airflow:local
PYTHON ?= python3
VENV = .venv
# Pacotes da imagem que só compilam com bibliotecas do sistema e que o projeto não usa
NAO_INSTALAR = mysqlclient|pyodbc

# Cria o ambiente virtual da raiz com as bibliotecas da imagem do Airflow e dos demais scripts
init:
	@$(PYTHON) -c "import sys; sys.exit(sys.version_info[:2] != (3, 12))" \
		|| { echo "Python 3.12 é necessário (o mesmo da imagem do Airflow); use PYTHON=<caminho>"; exit 1; }
	$(MAKE) -C airflow .env
	docker image inspect $(IMAGEM_AIRFLOW) >/dev/null 2>&1 \
		|| docker compose -f airflow/docker-compose.yaml build airflow-init
	$(PYTHON) -m venv $(VENV)
	$(VENV)/bin/pip install --quiet --upgrade pip
	docker run --rm --entrypoint python $(IMAGEM_AIRFLOW) -m pip freeze > $(VENV)/imagem-airflow-completa.txt
	grep -viE '^($(NAO_INSTALAR))==' $(VENV)/imagem-airflow-completa.txt > $(VENV)/imagem-airflow.txt
	$(VENV)/bin/pip install --quiet --no-deps -r $(VENV)/imagem-airflow.txt
	$(VENV)/bin/pip install --quiet -r requirements.txt
	@echo "Ambiente pronto. Para ativar: source $(VENV)/bin/activate"

# Sobe tudo e gera as provas no SFTP
up:
	$(MAKE) -C banco up
	$(BANCO) up -d --wait --wait-timeout 300
	$(MAKE) -C SFTP up
	$(MAKE) -C gerador_de_avaliações gerar
	$(MAKE) -C airflow up

# Para tudo e mantém os dados (as provas geradas ficam em SFTP/data)
down:
	$(MAKE) -C airflow down
	$(MAKE) -C SFTP down
	$(MAKE) -C banco down

# Reconstrói as imagens, recria tudo e gera as provas de novo
rebuild:
	$(MAKE) -C banco rebuild
	$(BANCO) up -d --wait --wait-timeout 300
	$(MAKE) -C SFTP rebuild
	$(MAKE) -C gerador_de_avaliações gerar
	$(MAKE) -C airflow rebuild
