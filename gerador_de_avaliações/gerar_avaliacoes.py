"""Gera arquivos CSV de respostas fictícias a partir das avaliações cadastradas no banco "escola".

Um arquivo por modelo de prova (A, B, C, D) de cada avaliação, sem cabeçalho:
a primeira linha é o gabarito e as demais são as respostas dos alunos da turma.
Colunas: RA, ID do modelo da avaliação, código da disciplina, modelo, questão 1 ... questão N.
A quantidade de questões vem da avaliação (tabela avaliacao).
Por padrão, grava direto em SFTP/data.
"""

import argparse
import csv
import os
import random
from collections import defaultdict
from pathlib import Path

import psycopg

ALTERNATIVAS = "ABCDE"
BRANCO = " "
DUPLA = "*"
AUSENTE = "NC"

# Modelos de prova das avaliações cadastradas
CONSULTA_MODELOS = """
SELECT am.id AS modelo_id, am.modelo, av.id AS avaliacao_id, av.turma_id,
       av.disciplina_id, av.quantidade_questoes
FROM avaliacao_modelo am
JOIN avaliacao av ON av.id = am.avaliacao_id
JOIN turma t ON t.id = av.turma_id
WHERE t.ano_letivo = %(ano)s
  AND (%(turma)s::int IS NULL OR av.turma_id = %(turma)s::int)
  AND (%(disciplina)s::int IS NULL OR av.disciplina_id = %(disciplina)s::int)
  AND (%(semestre)s::int IS NULL OR av.semestre = %(semestre)s::int)
  AND (%(avaliacao)s::int IS NULL OR av.id = %(avaliacao)s::int)
ORDER BY av.id, am.modelo
"""

# Alunos com matrícula ativa em cada turma
CONSULTA_ALUNOS = """
SELECT m.turma_id, a.ra
FROM matricula m
JOIN aluno a ON a.id = m.aluno_id
JOIN turma t ON t.id = m.turma_id
WHERE m.situacao = 'Ativa' AND t.ano_letivo = %(ano)s
ORDER BY m.turma_id, a.ra
"""


def ler_argumentos() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Gera respostas fictícias das avaliações em CSV.")
    parser.add_argument("--ano", type=int, default=2026, help="ano letivo")
    parser.add_argument("--turma", type=int, help="id da turma (padrão: todas)")
    parser.add_argument("--disciplina", type=int, help="código da disciplina (padrão: todas)")
    parser.add_argument("--semestre", type=int, choices=(1, 2), help="semestre (padrão: ambos)")
    parser.add_argument("--avaliacao", type=int, help="id da avaliação (padrão: todas)")
    # Por padrão, grava direto na pasta que o servidor SFTP expõe
    padrao = Path(__file__).resolve().parent.parent / "SFTP" / "data"
    parser.add_argument("--destino", type=Path, default=padrao, help="pasta de saída")
    parser.add_argument("--semente", type=int, default=42, help="semente do sorteio")
    parser.add_argument("--taxa-falta", type=float, default=0.03, help="chance de o aluno faltar")
    parser.add_argument("--taxa-branco", type=float, default=0.015, help="chance de questão em branco")
    parser.add_argument("--taxa-dupla", type=float, default=0.005, help="chance de dupla marcação")
    args = parser.parse_args()

    taxas = (args.taxa_falta, args.taxa_branco, args.taxa_dupla)
    if any(not 0 <= taxa <= 1 for taxa in taxas) or args.taxa_branco + args.taxa_dupla > 1:
        parser.error("as taxas devem ficar entre 0 e 1 (branco + dupla no máximo 1)")
    return args


def consultar(args: argparse.Namespace) -> tuple[list[dict], dict[int, list[str]]]:
    """Devolve os modelos de prova cadastrados e os RAs ativos de cada turma."""
    conexao = psycopg.connect(
        host=os.getenv("BANCO_HOST", "localhost"),
        port=os.getenv("BANCO_PORTA", "5432"),
        user=os.getenv("BANCO_USER", "avaliacoes"),
        password=os.getenv("BANCO_PASSWORD", "avaliacoes123"),
        dbname=os.getenv("ESCOLA_BANCO", "escola"),
        connect_timeout=5,
    )
    filtros = {
        "ano": args.ano, "turma": args.turma, "disciplina": args.disciplina,
        "semestre": args.semestre, "avaliacao": args.avaliacao,
    }
    with conexao:
        cursor = conexao.execute(CONSULTA_MODELOS, filtros)
        colunas = [coluna.name for coluna in cursor.description]
        modelos = [dict(zip(colunas, linha)) for linha in cursor.fetchall()]

        alunos = defaultdict(list)
        for turma, ra in conexao.execute(CONSULTA_ALUNOS, {"ano": args.ano}):
            alunos[turma].append(ra)
    return modelos, alunos


def distribuir_modelos(alunos: list[str], modelos: list[str], sorteio: random.Random) -> dict[str, list[str]]:
    """Reparte os alunos da turma entre os modelos da avaliação, de forma equilibrada."""
    embaralhados = sorteio.sample(alunos, len(alunos))
    return {modelo: sorted(embaralhados[i :: len(modelos)]) for i, modelo in enumerate(modelos)}


def responder(gabarito: list[str], ra: str, args: argparse.Namespace, sorteio: random.Random) -> list[str]:
    if sorteio.random() < args.taxa_falta:
        return [AUSENTE] * len(gabarito)

    # O desempenho tem uma parte fixa do aluno e uma variação por prova
    base = random.Random(f"{args.semente}-{ra}").gauss(0.62, 0.13)
    chance_acerto = min(max(base + sorteio.gauss(0, 0.07), 0.15), 0.98)

    respostas = []
    for correta in gabarito:
        evento = sorteio.random()
        if evento < args.taxa_branco:
            respostas.append(BRANCO)
        elif evento < args.taxa_branco + args.taxa_dupla:
            respostas.append(DUPLA)
        elif sorteio.random() < chance_acerto:
            respostas.append(correta)
        else:
            respostas.append(sorteio.choice(ALTERNATIVAS.replace(correta, "")))
    return respostas


def gravar_prova(caminho: Path, linhas: list[list]) -> None:
    # Grava em arquivo temporário para ninguém ler um CSV pela metade
    temporario = caminho.with_suffix(".part")
    with temporario.open("w", newline="", encoding="utf-8") as arquivo:
        csv.writer(arquivo, lineterminator="\n").writerows(linhas)
    temporario.replace(caminho)


def main() -> None:
    args = ler_argumentos()
    try:
        modelos, alunos_por_turma = consultar(args)
    except psycopg.errors.UndefinedTable:
        raise SystemExit("Tabelas de avaliação não encontradas: recrie o banco com `make -C ../banco reset`.")
    except psycopg.OperationalError as erro:
        raise SystemExit(f"Não foi possível conectar ao banco (ele está no ar?): {erro}")
    if not modelos:
        raise SystemExit("Nenhuma avaliação cadastrada para os filtros informados.")

    # Agrupa os modelos de cada avaliação
    avaliacoes = defaultdict(list)
    for modelo in modelos:
        avaliacoes[modelo["avaliacao_id"]].append(modelo)

    args.destino.mkdir(parents=True, exist_ok=True)
    arquivos = provas = 0
    for avaliacao_id, cadastrados in avaliacoes.items():
        turma = cadastrados[0]["turma_id"]
        alunos = alunos_por_turma.get(turma, [])
        if not alunos:
            continue
        # Semente por avaliação e modelo: filtrar a execução não muda o conteúdo dos arquivos
        letras = [m["modelo"] for m in cadastrados]
        por_modelo = distribuir_modelos(
            alunos, letras, random.Random(f"{args.semente}-distribuicao-{avaliacao_id}")
        )

        for cadastrado in cadastrados:
            letra, modelo_id = cadastrado["modelo"], cadastrado["modelo_id"]
            if not por_modelo[letra]:
                continue
            sorteio = random.Random(f"{args.semente}-modelo-{modelo_id}")
            gabarito = sorteio.choices(ALTERNATIVAS, k=cadastrado["quantidade_questoes"])
            disciplina = cadastrado["disciplina_id"]
            linhas = [["GABARITO", modelo_id, disciplina, letra, *gabarito]]
            linhas += [
                [ra, modelo_id, disciplina, letra, *responder(gabarito, ra, args, sorteio)]
                for ra in por_modelo[letra]
            ]
            nome = (
                f"prova_{args.ano}_aval{avaliacao_id:04d}_turma{turma:02d}"
                f"_disc{disciplina:02d}_modelo{letra}.csv"
            )
            gravar_prova(args.destino / nome, linhas)
            arquivos += 1
            provas += len(por_modelo[letra])

    print(f"{arquivos} arquivos gerados em {args.destino} ({provas} provas de alunos).")


if __name__ == "__main__":
    main()
