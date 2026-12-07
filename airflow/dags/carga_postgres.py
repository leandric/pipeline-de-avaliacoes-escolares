"""Carrega os CSVs de data/raw no schema "raw" do PostgreSQL, uma tabela por arquivo."""

import csv
import re
from pathlib import Path

import pendulum
from airflow.sdk import dag, task

CONEXAO = "postgres_avaliacoes"
ORIGEM = Path("/opt/airflow/data/raw")
SCHEMA = "raw"


def normalizar(texto: str) -> str:
    """Transforma um texto em um nome válido de tabela ou coluna."""
    nome = re.sub(r"[^a-z0-9_]+", "_", texto.strip().lower()).strip("_")
    if not nome:
        raise ValueError(f"Nome inválido: {texto!r}")
    return f"_{nome}" if nome[0].isdigit() else nome


@dag(
    schedule=None,
    start_date=pendulum.datetime(2026, 1, 1, tz="America/Sao_Paulo"),
    catchup=False,
    max_active_runs=1,
    tags=["carga", "postgres"],
)
def carga_postgres():
    @task
    def listar_arquivos() -> list[str]:
        return sorted(str(arquivo) for arquivo in ORIGEM.glob("*.csv"))

    @task
    def carregar(caminho: str) -> int:
        from airflow.providers.postgres.hooks.postgres import PostgresHook
        from psycopg import sql

        arquivo = Path(caminho)

        with arquivo.open(encoding="utf-8-sig", newline="") as entrada:
            cabecalho = entrada.readline()
            separador = ";" if cabecalho.count(";") > cabecalho.count(",") else ","
            colunas = [normalizar(c) for c in next(csv.reader([cabecalho], delimiter=separador))]

            tabela = sql.Identifier(SCHEMA, normalizar(arquivo.stem))
            # Na camada raw tudo entra como texto; a tipagem fica para a transformação
            definicao = sql.SQL(", ").join(
                sql.SQL("{} text").format(sql.Identifier(c)) for c in colunas
            )

            conexao = PostgresHook(postgres_conn_id=CONEXAO).get_conn()
            # Uma única transação: se a carga falhar, a tabela anterior é preservada
            with conexao, conexao.cursor() as cursor:
                cursor.execute(sql.SQL("CREATE SCHEMA IF NOT EXISTS {}").format(sql.Identifier(SCHEMA)))
                cursor.execute(sql.SQL("DROP TABLE IF EXISTS {}").format(tabela))
                cursor.execute(sql.SQL("CREATE TABLE {} ({})").format(tabela, definicao))

                comando = sql.SQL("COPY {} FROM STDIN WITH (FORMAT csv, DELIMITER {})").format(
                    tabela, sql.Literal(separador)
                )
                with cursor.copy(comando) as copia:
                    while bloco := entrada.read(65536):
                        copia.write(bloco)
                linhas = cursor.rowcount

        print(f"{arquivo.name}: {linhas} linhas carregadas")
        return linhas

    carregar.expand(caminho=listar_arquivos())


carga_postgres()
