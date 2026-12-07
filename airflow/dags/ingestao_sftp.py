"""Baixa os arquivos CSV do servidor SFTP para a pasta data/raw."""

from pathlib import Path

import pendulum
from airflow.sdk import dag, task

CONEXAO = "sftp_avaliacoes"
ORIGEM = "/data"
DESTINO = Path("/opt/airflow/data/raw")


@dag(
    schedule=None,
    start_date=pendulum.datetime(2026, 1, 1, tz="America/Sao_Paulo"),
    catchup=False,
    max_active_runs=1,
    tags=["ingestao", "sftp"],
)
def ingestao_sftp():
    @task
    def listar_arquivos() -> list[str]:
        from airflow.providers.sftp.hooks.sftp import SFTPHook

        itens = SFTPHook(ssh_conn_id=CONEXAO).describe_directory(ORIGEM)
        return sorted(
            nome
            for nome, info in itens.items()
            if info["type"] == "file" and nome.lower().endswith(".csv")
        )

    @task
    def baixar(nome: str) -> str:
        from airflow.providers.sftp.hooks.sftp import SFTPHook

        DESTINO.mkdir(parents=True, exist_ok=True)
        final = DESTINO / nome
        # Baixa em um arquivo temporário para não deixar CSV pela metade
        temporario = DESTINO / f"{nome}.part"
        SFTPHook(ssh_conn_id=CONEXAO).retrieve_file(f"{ORIGEM}/{nome}", str(temporario))
        temporario.replace(final)
        return str(final)

    baixar.expand(nome=listar_arquivos())


ingestao_sftp()
