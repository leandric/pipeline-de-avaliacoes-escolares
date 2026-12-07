"""Gera o SQL com os dados fictícios do banco "escola".

Executado durante a build da imagem. As sementes fixas fazem com que
toda build produza os mesmos dados.
"""

import csv
import random
import sys
import unicodedata
from datetime import date, timedelta

from faker import Faker

SEMENTE = 42
ANO_LETIVO = 2026
CIDADE, UF = "São Paulo", "SP"

random.seed(SEMENTE)
Faker.seed(SEMENTE)
fake = Faker("pt_BR")

tabelas: dict[str, list[dict]] = {}


def inserir(tabela: str, **campos) -> int:
    linhas = tabelas.setdefault(tabela, [])
    linhas.append(campos)
    return len(linhas)


def novo(tabela: str, **campos) -> int:
    """Insere em uma tabela com id sequencial e devolve o id."""
    return inserir(tabela, id=len(tabelas.get(tabela, [])) + 1, **campos)


def data_entre(inicio: date, fim: date) -> date:
    return inicio + timedelta(days=random.randint(0, (fim - inicio).days))


def email(nome: str, numero: int, dominio: str) -> str:
    # O domínio example.com é reservado, então nenhum endereço é real
    sem_acento = unicodedata.normalize("NFKD", nome).encode("ascii", "ignore").decode()
    partes = sem_acento.lower().replace(".", "").split()
    return f"{partes[0]}.{partes[-1]}{numero}@{dominio}.example.com"


def telefone() -> str:
    return f"(11) 9{random.randint(1000, 9999)}-{random.randint(1000, 9999)}"


def primeiro_nome(sexo: str) -> str:
    return fake.first_name_female() if sexo == "F" else fake.first_name_male()


# --- Etapas, séries e turmas -------------------------------------------------

iniciais = novo("etapa_ensino", nome="Ensino Fundamental - Anos Iniciais")
finais = novo("etapa_ensino", nome="Ensino Fundamental - Anos Finais")
medio = novo("etapa_ensino", nome="Ensino Médio")

series = [(iniciais, f"{n}º ano", n + 5) for n in range(1, 6)]
series += [(finais, f"{n}º ano", n + 5) for n in range(6, 10)]
series += [(medio, f"{n}ª série", n + 14) for n in range(1, 4)]

turmas = []  # (turma_id, serie_id, etapa_id, idade)
for ordem, (etapa, nome, idade) in enumerate(series, start=1):
    serie_id = novo("serie", etapa_id=etapa, nome=nome, ordem=ordem, idade_referencia=idade)
    for letra, turno in (("A", "Manhã"), ("B", "Tarde")):
        turma_id = novo(
            "turma", serie_id=serie_id, ano_letivo=ANO_LETIVO,
            letra=letra, turno=turno, capacidade=35,
        )
        turmas.append((turma_id, serie_id, etapa, idade))

# --- Disciplinas e grade curricular ------------------------------------------

# nome: (área, aulas semanais por etapa)
DISCIPLINAS = {
    "Língua Portuguesa": ("Linguagens", {iniciais: 7, finais: 6, medio: 5}),
    "Matemática": ("Matemática", {iniciais: 7, finais: 6, medio: 5}),
    "Ciências": ("Ciências da Natureza", {iniciais: 3, finais: 4}),
    "História": ("Ciências Humanas", {iniciais: 2, finais: 3, medio: 2}),
    "Geografia": ("Ciências Humanas", {iniciais: 2, finais: 3, medio: 2}),
    "Arte": ("Linguagens", {iniciais: 2, finais: 2, medio: 1}),
    "Educação Física": ("Linguagens", {iniciais: 2, finais: 2, medio: 2}),
    "Língua Inglesa": ("Linguagens", {iniciais: 1, finais: 2, medio: 2}),
    "Biologia": ("Ciências da Natureza", {medio: 3}),
    "Física": ("Ciências da Natureza", {medio: 3}),
    "Química": ("Ciências da Natureza", {medio: 3}),
    "Filosofia": ("Ciências Humanas", {medio: 1}),
    "Sociologia": ("Ciências Humanas", {medio: 1}),
}
# Nos anos iniciais, um professor polivalente leciona estas disciplinas
POLIVALENTES = {"Língua Portuguesa", "Matemática", "Ciências", "História", "Geografia"}

disciplinas = {nome: novo("disciplina", nome=nome, area=area) for nome, (area, _) in DISCIPLINAS.items()}

for serie_id, (etapa, _, _) in enumerate(series, start=1):
    for nome, (_, aulas) in DISCIPLINAS.items():
        if etapa in aulas:
            inserir("grade_curricular", serie_id=serie_id,
                    disciplina_id=disciplinas[nome], aulas_semanais=aulas[etapa])

# --- Professores -------------------------------------------------------------


def novo_professor(formacao: str) -> int:
    nome = f"{primeiro_nome(random.choice('FM'))} {fake.last_name()} {fake.last_name()}"
    numero = len(tabelas.get("professor", [])) + 1
    return novo(
        "professor", nome=nome, cpf=fake.unique.cpf(), email=email(nome, numero, "escola"),
        telefone=telefone(), formacao=formacao,
        data_admissao=data_entre(date(2010, 1, 1), date(ANO_LETIVO, 1, 31)),
    )


especialistas = {
    nome: [novo_professor(f"Licenciatura em {nome}") for _ in range(2)] for nome in DISCIPLINAS
}

for turma_id, _, etapa, _ in turmas:
    polivalente = novo_professor("Licenciatura em Pedagogia") if etapa == iniciais else None
    for nome, (_, aulas) in DISCIPLINAS.items():
        if etapa not in aulas:
            continue
        if polivalente and nome in POLIVALENTES:
            professor_id = polivalente
        else:
            professor_id = especialistas[nome][turma_id % 2]
        inserir("turma_disciplina", turma_id=turma_id,
                disciplina_id=disciplinas[nome], professor_id=professor_id)

# --- Famílias, alunos, responsáveis e matrículas -----------------------------

# Uma vaga por aluno, embaralhadas para os irmãos caírem em séries variadas
vagas = [(turma_id, idade) for turma_id, _, _, idade in turmas for _ in range(random.randint(24, 32))]
random.shuffle(vagas)


def novo_responsavel(nome: str) -> int:
    numero = len(tabelas.get("responsavel", [])) + 1
    return novo("responsavel", nome=nome, cpf=fake.unique.cpf(),
                email=email(nome, numero, "familia"), telefone=telefone(),
                profissao=fake.job())


while vagas:
    quantidade = min(random.choices([1, 2, 3], weights=[75, 20, 5])[0], len(vagas))
    filhos = [vagas.pop() for _ in range(quantidade)]
    sobrenome_mae, sobrenome_pai = fake.last_name(), fake.last_name()
    endereco_id = novo(
        "endereco", logradouro=fake.street_name(), numero=str(random.randint(1, 2500)),
        bairro=fake.bairro(), cidade=CIDADE, uf=UF,
        cep=f"0{random.randint(1000, 5999)}-{random.randint(0, 999):03d}",
    )

    responsaveis = [(novo_responsavel(f"{fake.first_name_female()} {sobrenome_mae}"), "Mãe")]
    if random.random() < 0.8:
        responsaveis.append((novo_responsavel(f"{fake.first_name_male()} {sobrenome_pai}"), "Pai"))

    for turma_id, idade in filhos:
        sexo = random.choice("FM")
        nome = f"{primeiro_nome(sexo)} {sobrenome_mae} {sobrenome_pai}"
        # Data de corte de 31 de março para a idade de referência da série
        nascimento = data_entre(date(ANO_LETIVO - idade - 1, 4, 1), date(ANO_LETIVO - idade, 3, 31))
        ano_ingresso = random.randint(ANO_LETIVO - min(idade - 6, 8), ANO_LETIVO)
        ingresso = data_entre(date(ano_ingresso, 1, 5), date(ano_ingresso, 1, 30))
        numero = len(tabelas.get("aluno", [])) + 1

        aluno_id = novo(
            "aluno", ra=f"{ano_ingresso}{numero:05d}", nome=nome, data_nascimento=nascimento,
            sexo=sexo, cpf=fake.unique.cpf(),
            cor_raca=random.choices(
                ["Branca", "Parda", "Preta", "Amarela", "Indígena", "Não declarada"],
                weights=[43, 40, 10, 2, 1, 4])[0],
            nacionalidade="Brasileira", naturalidade=f"{fake.city()}/{fake.estado_sigla()}",
            email=email(nome, numero, "aluno"),
            tipo_sanguineo=random.choice(["A+", "A-", "B+", "B-", "AB+", "AB-", "O+", "O-"]),
            necessidade_especial=random.choice(
                ["TEA", "TDAH", "Deficiência visual", "Deficiência auditiva", "Deficiência física"]
            ) if random.random() < 0.06 else None,
            usa_transporte_escolar=random.random() < 0.3,
            data_ingresso=ingresso, endereco_id=endereco_id,
        )

        for posicao, (responsavel_id, parentesco) in enumerate(responsaveis):
            inserir("aluno_responsavel", aluno_id=aluno_id, responsavel_id=responsavel_id,
                    parentesco=parentesco, financeiro=posicao == 0)

        novo(
            "matricula", aluno_id=aluno_id, turma_id=turma_id,
            data_matricula=data_entre(date(ANO_LETIVO, 1, 5), date(ANO_LETIVO, 1, 30)),
            situacao=random.choices(["Ativa", "Transferida", "Trancada"], weights=[95, 4, 1])[0],
        )

# --- Avaliações cadastradas pelos professores --------------------------------
# Fica por último para não alterar os sorteios dos dados acima

SEMESTRES = {
    1: (date(ANO_LETIVO, 2, 9), date(ANO_LETIVO, 6, 26)),
    2: (date(ANO_LETIVO, 8, 3), date(ANO_LETIVO, 12, 11)),
}
# Os pesos de cada semestre somam 100
PESOS = {
    2: [(40, 60), (50, 50), (30, 70)],
    3: [(30, 30, 40), (20, 30, 50), (25, 25, 50)],
}
QUESTOES = [10, 20, 30, 40, 50]
MODELOS = "ABCD"


def dia_util(dia: date) -> date:
    while dia.weekday() >= 5:
        dia -= timedelta(days=1)
    return dia


for vinculo in tabelas["turma_disciplina"]:
    for semestre, (inicio, fim) in SEMESTRES.items():
        pesos = random.choice(PESOS[random.choice([2, 3])])
        fatia = (fim - inicio) / len(pesos)
        for numero, peso in enumerate(pesos, start=1):
            # Cada avaliação cai em uma fatia do semestre, na ordem
            data = dia_util(data_entre(inicio + fatia * (numero - 1), inicio + fatia * numero))
            avaliacao_id = novo(
                "avaliacao", turma_id=vinculo["turma_id"], disciplina_id=vinculo["disciplina_id"],
                semestre=semestre, numero=numero, titulo=f"{numero}ª avaliação do {semestre}º semestre",
                data_aplicacao=data, quantidade_questoes=random.choice(QUESTOES),
                valor_maximo=10, peso=peso,
            )
            for modelo in MODELOS:
                novo("avaliacao_modelo", avaliacao_id=avaliacao_id, modelo=modelo)

# --- Saída em SQL ------------------------------------------------------------

# A ordem respeita as chaves estrangeiras
ORDEM = [
    "etapa_ensino", "serie", "turma", "disciplina", "grade_curricular", "professor",
    "turma_disciplina", "endereco", "aluno", "responsavel", "aluno_responsavel", "matricula",
    "avaliacao", "avaliacao_modelo",
]

saida = sys.stdout
saida.write("\\connect escola\nBEGIN;\n")
escritor = csv.writer(saida, lineterminator="\n")
for tabela in ORDEM:
    colunas = list(tabelas[tabela][0])
    saida.write(f"COPY {tabela} ({', '.join(colunas)}) FROM STDIN WITH (FORMAT csv);\n")
    # None vira campo vazio, que o COPY interpreta como NULL
    escritor.writerows([linha[c] for c in colunas] for linha in tabelas[tabela])
    saida.write("\\.\n")
    if "id" in colunas:
        saida.write(
            f"SELECT setval(pg_get_serial_sequence('{tabela}', 'id'), {len(tabelas[tabela])});\n"
        )
saida.write("COMMIT;\nANALYZE;\n")
