# 📝 Pipeline de Avaliações Escolares

![Apache Airflow](https://img.shields.io/badge/Apache%20Airflow-3.4.0-017CEE?logo=apacheairflow&logoColor=white)
![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-16-4169E1?logo=postgresql&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-Compose-2496ED?logo=docker&logoColor=white)
![Status](https://img.shields.io/badge/status-em%20desenvolvimento-F5A623)

> Projeto de portfólio com **dados 100% fictícios**. Ele recria, em ambiente local, um cenário inspirado em um trabalho real que desenvolvi em uma grande escola brasileira, do ensino infantil ao médio.
>
> **Como foi feito:** usei o [Claude](https://claude.com/claude-code), assistente de IA da Anthropic, para recriar uma infraestrutura parecida com a do cenário real: banco de dados, servidor SFTP, gerador de provas e Airflow em Docker. Assim, o foco do projeto fica na engenharia de dados de fato: a coleta, o tratamento e a carga dos dados.

## Sumário

- [O problema](#o-problema)
- [A solução](#-a-solução)
- [Como é o dado que chega](#como-é-o-dado-que-chega)
- [O que já está pronto](#-o-que-já-está-pronto)
- [Como rodar](#-como-rodar)
- [Estrutura do projeto](#-estrutura-do-projeto)
- [Próximos passos](#-próximos-passos)
- [Contato](#-contato)

## O problema

Em uma escola com milhares de alunos, cada prova é respondida em uma **folha óptica** (o famoso gabarito de bolinhas). Um sistema lê essas folhas e entrega, para cada aluno, apenas uma sequência de letras com as respostas marcadas.

Para a direção e os professores essa sequência não diz nada. Para virar informação útil, ela precisa ser:

- **conferida** com o gabarito correto, lembrando que a mesma prova pode ter **4 modelos diferentes (A, B, C e D)**;
- **tratada**, porque a leitura óptica traz situações reais: questão em branco, dupla marcação e aluno que faltou;
- **ligada ao cadastro** de alunos, turmas, disciplinas e professores;
- **calculada** com a regra da escola, em que cada avaliação tem um peso na nota do semestre;
- **organizada** em um banco de dados, para alimentar relatórios e painéis de BI.

Na escola em que trabalhei, fui contratado para implantar a área de BI e relatórios e fiquei responsável por toda a engenharia de dados, usando **BigQuery** e **Looker Studio**. Este projeto recria esse cenário com tecnologias abertas e dados inventados.

## 🧩 A solução

O pipeline simula, de ponta a ponta, o caminho que o dado percorre dentro de uma escola:

```mermaid
flowchart LR
    subgraph ESCOLA["🏫 Sistema da escola"]
        BANCO[("🗄️ Banco escola<br/>alunos, turmas, professores<br/>e avaliações cadastradas")]
    end

    GER["🧪 Gerador de avaliações<br/>simula a leitora óptica"]
    SFTP[/"📂 Servidor SFTP<br/>CSVs com as respostas"/]

    subgraph AIRFLOW["⚙️ Apache Airflow"]
        ING["📥 Coleta<br/>ingestao_sftp"]
        TRAT["🧹 Tratamento e carga<br/>(DAG planejada)"]
    end

    DW[("📊 Banco analítico<br/>simula o BigQuery")]

    BANCO -->|"avaliações e alunos"| GER
    GER -->|"gera os arquivos"| SFTP
    SFTP -->|"baixa os CSVs"| ING
    ING --> TRAT
    TRAT -->|"dados prontos"| DW

    classDef pronto fill:#d4f5dd,stroke:#2e8b57,color:#111;
    classDef planejado fill:#fff3cd,stroke:#d49a00,color:#111,stroke-dasharray: 5 5;
    class BANCO,GER,SFTP,ING pronto;
    class TRAT,DW planejado;
```

🟩 Verde: já funciona. 🟨 Tracejado: planejado (veja os [próximos passos](#-próximos-passos)).

Cada peça roda em um **contêiner Docker**, e todos conversam por uma rede compartilhada. Um único comando sobe tudo.

| Peça | Papel no cenário real | Documentação |
|---|---|---|
| 🗄️ **Banco `escola`** | cadastro da escola: alunos, turmas, disciplinas, professores e avaliações | [banco/](banco/README.md) |
| 🧪 **Gerador de avaliações** | substitui o sistema de leitura óptica e gera os CSVs de respostas | [gerador_de_avaliações/](gerador_de_avaliações/README.md) |
| 📂 **Servidor SFTP** | ponto de entrega dos arquivos, como era no cenário real | [SFTP/](SFTP/README.md) |
| ⚙️ **Apache Airflow** | orquestra a coleta, o tratamento e a carga | [airflow/](airflow/README.md) |

## Como é o dado que chega

Cada arquivo CSV corresponde a **um modelo de prova de uma avaliação**. Ele não tem cabeçalho: a primeira linha é o **gabarito** e as demais são as respostas dos alunos.

```text
GABARITO,1,1,A,C,C,C,B,A,A,E,C,A,A
202600082,1,1,A,D,C,C,B,C,A,D,C,A,E
202600191,1,1,A,C,C, ,B,A,*,E,C,A,A
202600168,1,1,A,NC,NC,NC,NC,NC,NC,NC,NC,NC,NC
```

As duas últimas linhas são ilustrativas, para mostrar as situações abaixo.

| Parte da linha | O que significa |
|---|---|
| `202600082` | RA, o registro do aluno (ou `GABARITO` na primeira linha) |
| `1` | identificador do modelo da prova no banco |
| `1` | código da disciplina |
| `A` | modelo da prova (A, B, C ou D) |
| `D,C,C,B...` | as respostas, da questão 1 em diante |
| espaço em branco | o aluno deixou a questão em branco |
| `*` | o aluno marcou duas alternativas |
| `NC` | o aluno faltou na prova |

O **cadastro** que dá sentido a esse vetor fica no banco `escola`:

```mermaid
erDiagram
    TURMA ||--o{ MATRICULA : recebe
    ALUNO ||--o{ MATRICULA : faz
    TURMA ||--o{ AVALIACAO : "aplica"
    DISCIPLINA ||--o{ AVALIACAO : "avalia"
    AVALIACAO ||--|{ AVALIACAO_MODELO : "tem modelos A a D"
    PROFESSOR ||--o{ AVALIACAO : "cadastra"
```

O diagrama completo e o dicionário de dados estão no [README do banco](banco/README.md).

## ✅ O que já está pronto

A base de demonstração é gerada sempre igual (com semente fixa) e já nasce populada:

| Item | Quantidade |
|---|---|
| Alunos cadastrados (Fundamental e Médio) | 673 (639 com matrícula ativa) |
| Turmas | 24 |
| Disciplinas | 13 |
| Professores | 36 |
| Avaliações cadastradas (com peso e quantidade de questões) | 1.096 |
| Modelos de prova (A a D) | 4.384 |
| Arquivos CSV gerados no SFTP | 4.384 |
| Respostas de alunos nos arquivos | 29.217 |

O que já funciona:

- ✔ banco `escola` modelado, documentado e com dados fictícios gerados pela biblioteca Faker;
- ✔ gerador de respostas com modelos A a D, questão em branco, dupla marcação e ausência;
- ✔ servidor SFTP recebendo os arquivos;
- ✔ Airflow no ar, com a DAG `ingestao_sftp` baixando os CSVs;
- ✔ um `Makefile` na raiz que sobe e derruba toda a estrutura.

## 🚀 Como rodar

**Você precisa de:** Docker com Docker Compose (no Windows, Docker Desktop com a integração WSL ativada), `make` e Python 3.12.

```bash
make up
```

O comando sobe o banco, o servidor SFTP e o Airflow, e gera os arquivos de prova. A primeira execução constrói as imagens e demora um pouco mais.

| Comando | O que faz |
|---|---|
| `make up` | sobe toda a estrutura e gera as provas no SFTP |
| `make down` | para tudo, mantendo os dados |
| `make rebuild` | reconstrói as imagens, recria tudo e gera as provas de novo |
| `make init` | cria o ambiente Python (`.venv`) com as bibliotecas do Airflow e dos scripts, para usar no editor |

Depois que subir:

- **Airflow:** http://localhost:8080
- **SFTP e banco:** acessíveis em `localhost`

Usuários, senhas e portas estão em cada README: [Airflow](airflow/README.md), [SFTP](SFTP/README.md) e [banco](banco/README.md#credenciais-de-acesso). Todos são credenciais de **desenvolvimento local**, e o ambiente não deve ser usado em produção.

## 📁 Estrutura do projeto

```text
pipeline-de-avaliacoes-escolares/
├── airflow/                 # Apache Airflow em Docker: DAGs, imagem e configuração
├── banco/                   # PostgreSQL com o banco "escola" modelado e populado
├── SFTP/                    # servidor SFTP; os CSVs de respostas chegam em SFTP/data
├── gerador_de_avaliações/   # script que simula a leitora óptica e gera os CSVs
├── notebooks/               # exploração dos dados
├── Makefile                 # sobe e derruba toda a estrutura
└── requirements.txt         # bibliotecas Python dos scripts (make init)
```

## 🗺️ Próximos passos

- [ ] Criar a **DAG de coleta e tratamento** dos CSVs do SFTP, que vai:
  - separar o gabarito das respostas dos alunos;
  - tratar questões em branco, dupla marcação e ausências;
  - ligar cada resposta ao aluno, à turma, à disciplina e à avaliação cadastrada;
  - corrigir as provas e calcular acertos e nota.
- [ ] Carregar o resultado em um **banco analítico**, que simula o papel do BigQuery (PostgreSQL ou MySQL, ainda em decisão).
- [ ] Aplicar o **peso** de cada avaliação na nota do semestre.
- [ ] Criar um tutorial de como cadastrar a conexão do Airflow com o banco `escola`.

## 📫 Contato

Feito por **Leandro** ([@leandric](https://github.com/leandric)). Sugestões e conversas sobre dados são bem-vindas pelo GitHub.
