#!/usr/bin/env bash
# Cria o arquivo .env com o UID do usuário e chaves aleatórias.
set -euo pipefail
cd "$(dirname "$0")"

if [[ -e .env ]]; then
  echo ".env já existe, nada foi alterado."
  exit 0
fi

chave() { head -c 32 /dev/urandom | base64 | tr '+/' '-_'; }

umask 077
cat > .env <<FIM
AIRFLOW_UID=$(id -u)
FERNET_KEY=$(chave)
API_SECRET_KEY=$(chave)
JWT_SECRET=$(chave)$(chave)
AIRFLOW_ADMIN_USER=airflow
AIRFLOW_ADMIN_PASSWORD=airflow
FIM
echo ".env criado."
