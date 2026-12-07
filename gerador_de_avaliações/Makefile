# Atalhos para o gerador de avaliações fictícias
.PHONY: gerar limpar

PYTHON ?= python3
VENV = .venv
# Opções repassadas ao script, ex.: make gerar ARGS="--turma 1"
ARGS ?=

$(VENV)/.instalado: requirements.txt
	$(PYTHON) -m venv $(VENV)
	$(VENV)/bin/pip install --quiet -r requirements.txt
	touch $@

# Gera os CSVs (o banco precisa estar no ar)
gerar: $(VENV)/.instalado
	$(VENV)/bin/python gerar_avaliacoes.py $(ARGS)

# Apaga as provas geradas na pasta de dados do SFTP (outros arquivos não são tocados)
limpar:
	rm -f ../SFTP/data/prova_*.csv
