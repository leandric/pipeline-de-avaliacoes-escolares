# Banco de dados

PostgreSQL 16 em Docker que já sobe com o banco `escola` modelado e populado com dados fictícios do Ensino Fundamental e do Ensino Médio.

> Configuração e credenciais voltadas para **desenvolvimento local**.
>
> Todos os dados são **fictícios**, gerados com a biblioteca [Faker](https://faker.readthedocs.io/). Qualquer coincidência com pessoas, documentos, telefones ou endereços reais é acidental.

## Credenciais de acesso

| Campo | Da sua máquina | De outros contêineres |
|---|---|---|
| Host | `localhost` | `banco-avaliacoes` |
| Porta | `5432` | `5432` |
| Usuário | `avaliacoes` | `avaliacoes` |
| Senha | `avaliacoes123` | `avaliacoes123` |

| Banco | Conteúdo |
|---|---|
| `escola` | dados cadastrais da escola, criados na primeira inicialização |

String de conexão da sua máquina:

```text
postgresql://avaliacoes:avaliacoes123@localhost:5432/escola
```

O acesso por outros contêineres é feito pela rede Docker `pipeline-avaliacoes-net`, a mesma do [Airflow](../airflow/README.md) e do [SFTP](../SFTP/README.md).

## Comandos

Execute dentro da pasta `banco`. É preciso ter Docker, Docker Compose e `make`.

| Comando | O que faz |
|---|---|
| `make up` | sobe o banco (constrói a imagem na primeira vez) |
| `make down` | para e remove o contêiner, mantendo os dados |
| `make rebuild` | reconstrói a imagem e recria o contêiner, mantendo os dados |
| `make reset` | **apaga os dados** e recria o banco com a carga inicial |
| `docker compose ps` | mostra o estado do serviço |
| `docker compose logs -f` | acompanha os logs |

## Como acessar

```bash
docker compose exec banco psql -U avaliacoes -d escola
```

Dentro do `psql`, `\dt` lista as tabelas e `\q` sai.

## Diagrama de relacionamento

```mermaid
erDiagram
    etapa_ensino ||--o{ serie : agrupa
    serie ||--o{ turma : possui
    serie ||--o{ grade_curricular : define
    disciplina ||--o{ grade_curricular : compoe
    turma ||--o{ turma_disciplina : oferta
    disciplina ||--o{ turma_disciplina : ofertada_em
    professor ||--o{ turma_disciplina : leciona
    endereco ||--o{ aluno : abriga
    aluno ||--o{ aluno_responsavel : tem
    responsavel ||--o{ aluno_responsavel : responde_por
    aluno ||--o{ matricula : faz
    turma ||--o{ matricula : recebe
    turma_disciplina ||--o{ avaliacao : tem
    avaliacao ||--|{ avaliacao_modelo : possui

    etapa_ensino {
        int id PK
        text nome UK
    }
    serie {
        int id PK
        int etapa_id FK
        text nome UK
        smallint ordem UK
        smallint idade_referencia
    }
    turma {
        int id PK
        int serie_id FK
        smallint ano_letivo
        char letra
        text turno
        smallint capacidade
    }
    disciplina {
        int id PK
        text nome UK
        text area
    }
    grade_curricular {
        int serie_id PK, FK
        int disciplina_id PK, FK
        smallint aulas_semanais
    }
    professor {
        int id PK
        text nome
        text cpf UK
        text email UK
        text telefone
        text formacao
        date data_admissao
    }
    turma_disciplina {
        int turma_id PK, FK
        int disciplina_id PK, FK
        int professor_id FK
    }
    endereco {
        int id PK
        text logradouro
        text numero
        text bairro
        text cidade
        char uf
        text cep
    }
    aluno {
        int id PK
        text ra UK
        text nome
        date data_nascimento
        char sexo
        text cpf UK
        text cor_raca
        text nacionalidade
        text naturalidade
        text email UK
        text tipo_sanguineo
        text necessidade_especial
        boolean usa_transporte_escolar
        date data_ingresso
        int endereco_id FK
    }
    responsavel {
        int id PK
        text nome
        text cpf UK
        text email UK
        text telefone
        text profissao
    }
    aluno_responsavel {
        int aluno_id PK, FK
        int responsavel_id PK, FK
        text parentesco
        boolean financeiro
    }
    matricula {
        int id PK
        int aluno_id FK
        int turma_id FK
        date data_matricula
        text situacao
    }
    avaliacao {
        int id PK
        int turma_id FK
        int disciplina_id FK
        smallint semestre
        smallint numero
        text titulo
        date data_aplicacao
        smallint quantidade_questoes
        numeric valor_maximo
        smallint peso
    }
    avaliacao_modelo {
        int id PK
        int avaliacao_id FK
        char modelo
    }
```

`avaliacao` se liga a `turma_disciplina` pela chave composta (`turma_id`, `disciplina_id`), e é assim que se chega ao professor que cadastrou a avaliação.

## Dicionário de dados

Todas as tabelas ficam no banco `escola`, schema `public`.

**Chaves:** PK = primária, FK = estrangeira, UK = valor único. Os campos `id` são gerados automaticamente.

| Tabela | Conteúdo | Registros |
|---|---|---|
| [`etapa_ensino`](#etapa_ensino) | etapas de ensino | 3 |
| [`serie`](#serie) | anos do Fundamental e séries do Médio | 12 |
| [`turma`](#turma) | turmas de cada série | 24 |
| [`disciplina`](#disciplina) | disciplinas | 13 |
| [`grade_curricular`](#grade_curricular) | disciplinas e carga semanal por série | — |
| [`professor`](#professor) | cadastro de professores | 36 |
| [`turma_disciplina`](#turma_disciplina) | professor de cada disciplina na turma | — |
| [`endereco`](#endereco) | endereços das famílias | 517 |
| [`aluno`](#aluno) | cadastro de alunos | 673 |
| [`responsavel`](#responsavel) | pais e mães | 926 |
| [`aluno_responsavel`](#aluno_responsavel) | vínculo entre aluno e responsável | — |
| [`matricula`](#matricula) | matrícula do aluno na turma | 673 |
| [`avaliacao`](#avaliacao) | avaliações cadastradas pelos professores (sem notas) | 1.096 |
| [`avaliacao_modelo`](#avaliacao_modelo) | modelos de prova (A a D) de cada avaliação | 4.384 |

### etapa_ensino

| Coluna | Tipo | Nulo | Chave | Descrição |
|---|---|---|---|---|
| `id` | int | não | PK | identificador da etapa |
| `nome` | text | não | UK | Ensino Fundamental (Anos Iniciais ou Anos Finais) ou Ensino Médio |

### serie

| Coluna | Tipo | Nulo | Chave | Descrição |
|---|---|---|---|---|
| `id` | int | não | PK | identificador da série |
| `etapa_id` | int | não | FK → `etapa_ensino.id` | etapa a que pertence |
| `nome` | text | não | UK | `1º ano` a `9º ano` e `1ª série` a `3ª série` |
| `ordem` | smallint | não | UK | posição na trajetória escolar, de 1 a 12 |
| `idade_referencia` | smallint | não | | idade esperada, com corte em 31 de março |

### turma

Única por combinação de `serie_id`, `ano_letivo` e `letra`.

| Coluna | Tipo | Nulo | Chave | Descrição |
|---|---|---|---|---|
| `id` | int | não | PK | identificador da turma |
| `serie_id` | int | não | FK → `serie.id` | série da turma |
| `ano_letivo` | smallint | não | | ano letivo (2026 na carga inicial) |
| `letra` | char(1) | não | | `A` ou `B` na carga inicial |
| `turno` | text | não | | `Manhã` ou `Tarde` |
| `capacidade` | smallint | não | | máximo de vagas, maior que zero |

### disciplina

| Coluna | Tipo | Nulo | Chave | Descrição |
|---|---|---|---|---|
| `id` | int | não | PK | identificador da disciplina |
| `nome` | text | não | UK | nome da disciplina |
| `area` | text | não | | área de conhecimento: Linguagens, Matemática, Ciências da Natureza ou Ciências Humanas |

### grade_curricular

| Coluna | Tipo | Nulo | Chave | Descrição |
|---|---|---|---|---|
| `serie_id` | int | não | PK, FK → `serie.id` | série |
| `disciplina_id` | int | não | PK, FK → `disciplina.id` | disciplina |
| `aulas_semanais` | smallint | não | | quantidade de aulas por semana, maior que zero |

### professor

| Coluna | Tipo | Nulo | Chave | Descrição |
|---|---|---|---|---|
| `id` | int | não | PK | identificador do professor |
| `nome` | text | não | | nome completo |
| `cpf` | text | não | UK | CPF fictício, no formato `000.000.000-00` |
| `email` | text | não | UK | e-mail no domínio `escola.example.com` |
| `telefone` | text | não | | celular, no formato `(11) 90000-0000` |
| `formacao` | text | não | | licenciatura do professor |
| `data_admissao` | date | não | | data de contratação |

### turma_disciplina

| Coluna | Tipo | Nulo | Chave | Descrição |
|---|---|---|---|---|
| `turma_id` | int | não | PK, FK → `turma.id` | turma |
| `disciplina_id` | int | não | PK, FK → `disciplina.id` | disciplina ofertada |
| `professor_id` | int | não | FK → `professor.id` | professor responsável |

Nos anos iniciais, um professor de Pedagogia leciona Língua Portuguesa, Matemática, Ciências, História e Geografia na turma.

### endereco

| Coluna | Tipo | Nulo | Chave | Descrição |
|---|---|---|---|---|
| `id` | int | não | PK | identificador do endereço |
| `logradouro` | text | não | | nome da rua ou avenida |
| `numero` | text | não | | número do imóvel |
| `bairro` | text | não | | bairro |
| `cidade` | text | não | | cidade (São Paulo na carga inicial) |
| `uf` | char(2) | não | | unidade federativa |
| `cep` | text | não | | CEP, no formato `00000-000` |

### aluno

| Coluna | Tipo | Nulo | Chave | Descrição |
|---|---|---|---|---|
| `id` | int | não | PK | identificador do aluno |
| `ra` | text | não | UK | registro do aluno: ano de ingresso + sequencial de 5 dígitos |
| `nome` | text | não | | nome completo |
| `data_nascimento` | date | não | | data de nascimento |
| `sexo` | char(1) | não | | `F` ou `M` |
| `cpf` | text | não | UK | CPF fictício |
| `cor_raca` | text | não | | Branca, Parda, Preta, Amarela, Indígena ou Não declarada |
| `nacionalidade` | text | não | | nacionalidade |
| `naturalidade` | text | não | | cidade e UF de nascimento, no formato `Cidade/UF` |
| `email` | text | não | UK | e-mail no domínio `aluno.example.com` |
| `tipo_sanguineo` | text | não | | grupo sanguíneo e fator Rh |
| `necessidade_especial` | text | sim | | TEA, TDAH ou deficiência (visual, auditiva ou física); vazio se não houver |
| `usa_transporte_escolar` | boolean | não | | indica uso do transporte escolar |
| `data_ingresso` | date | não | | data de entrada na escola |
| `endereco_id` | int | não | FK → `endereco.id` | endereço; irmãos compartilham o mesmo |

### responsavel

| Coluna | Tipo | Nulo | Chave | Descrição |
|---|---|---|---|---|
| `id` | int | não | PK | identificador do responsável |
| `nome` | text | não | | nome completo |
| `cpf` | text | não | UK | CPF fictício |
| `email` | text | não | UK | e-mail no domínio `familia.example.com` |
| `telefone` | text | não | | celular |
| `profissao` | text | não | | profissão |

### aluno_responsavel

| Coluna | Tipo | Nulo | Chave | Descrição |
|---|---|---|---|---|
| `aluno_id` | int | não | PK, FK → `aluno.id` | aluno |
| `responsavel_id` | int | não | PK, FK → `responsavel.id` | responsável |
| `parentesco` | text | não | | `Mãe` ou `Pai` na carga inicial |
| `financeiro` | boolean | não | | indica o responsável financeiro |

### matricula

Única por combinação de `aluno_id` e `turma_id`.

| Coluna | Tipo | Nulo | Chave | Descrição |
|---|---|---|---|---|
| `id` | int | não | PK | identificador da matrícula |
| `aluno_id` | int | não | FK → `aluno.id` | aluno matriculado |
| `turma_id` | int | não | FK → `turma.id` | turma |
| `data_matricula` | date | não | | data da matrícula |
| `situacao` | text | não | | `Ativa`, `Transferida` ou `Trancada` |

### avaliacao

Avaliação cadastrada pelo professor da turma na disciplina. Não guarda notas. Única por combinação de `turma_id`, `disciplina_id`, `semestre` e `numero`.

| Coluna | Tipo | Nulo | Chave | Descrição |
|---|---|---|---|---|
| `id` | int | não | PK | identificador da avaliação |
| `turma_id` | int | não | FK → `turma_disciplina.turma_id` | turma em que a avaliação é aplicada |
| `disciplina_id` | int | não | FK → `turma_disciplina.disciplina_id` | disciplina avaliada |
| `semestre` | smallint | não | | `1` ou `2` |
| `numero` | smallint | não | | ordem da avaliação dentro do semestre, a partir de 1 |
| `titulo` | text | não | | nome da avaliação, como `1ª avaliação do 1º semestre` |
| `data_aplicacao` | date | não | | data de aplicação |
| `quantidade_questoes` | smallint | não | | número de questões da prova (maior que zero) |
| `valor_maximo` | numeric(4,1) | não | | nota máxima da avaliação (padrão `10`) |
| `peso` | smallint | não | | peso na nota do semestre, de `1` a `100` |

Na carga inicial, cada turma e disciplina tem de 2 a 3 avaliações por semestre, com os **pesos de cada semestre somando 100**. O banco não impõe essa soma: ela é uma regra da carga de exemplo. A quantidade de questões varia entre 10, 20, 30, 40 e 50.

### avaliacao_modelo

Modelos de prova de uma avaliação: dentro da mesma turma, os alunos podem receber provas diferentes. Único por combinação de `avaliacao_id` e `modelo`. O `id` é o que aparece nos arquivos de respostas do [gerador de avaliações](../gerador_de_avaliações/README.md).

| Coluna | Tipo | Nulo | Chave | Descrição |
|---|---|---|---|---|
| `id` | int | não | PK | identificador do modelo, usado nos arquivos de respostas |
| `avaliacao_id` | int | não | FK → `avaliacao.id` | avaliação a que o modelo pertence |
| `modelo` | char(1) | não | | `A`, `B`, `C` ou `D` |

## Consulta base para avaliações

Retorna os **alunos ativos** do ano letivo de 2026 com turma, disciplinas e professores. Cada linha representa um aluno em uma disciplina.

```sql
SELECT
    m.id            AS matricula_id,
    a.id            AS aluno_id,
    a.ra,
    a.nome          AS aluno,
    a.data_nascimento,
    a.necessidade_especial,
    e.nome          AS etapa,
    s.nome          AS serie,
    t.id            AS turma_id,
    t.letra         AS turma,
    t.turno,
    t.ano_letivo,
    d.id            AS disciplina_id,
    d.nome          AS disciplina,
    d.area,
    g.aulas_semanais,
    p.id            AS professor_id,
    p.nome          AS professor
FROM matricula m
JOIN aluno a             ON a.id = m.aluno_id
JOIN turma t             ON t.id = m.turma_id
JOIN serie s             ON s.id = t.serie_id
JOIN etapa_ensino e      ON e.id = s.etapa_id
JOIN turma_disciplina td ON td.turma_id = t.id
JOIN disciplina d        ON d.id = td.disciplina_id
JOIN grade_curricular g  ON g.serie_id = s.id AND g.disciplina_id = d.id
JOIN professor p         ON p.id = td.professor_id
WHERE m.situacao = 'Ativa'
  AND t.ano_letivo = 2026
ORDER BY s.ordem, t.letra, a.nome, d.nome;
```

Com a carga inicial, o resultado tem **5.752 linhas**: 639 alunos ativos em 24 turmas.

## Consulta das avaliações cadastradas

Lista as avaliações com turma, disciplina, professor e modelos de prova:

```sql
SELECT
    av.id AS avaliacao_id,
    av.titulo,
    av.data_aplicacao,
    av.quantidade_questoes,
    av.valor_maximo,
    av.peso,
    s.nome AS serie,
    t.letra AS turma,
    d.nome AS disciplina,
    p.nome AS professor,
    string_agg(am.id::text || ' (' || am.modelo || ')', ', ' ORDER BY am.modelo) AS modelos
FROM avaliacao av
JOIN turma_disciplina td  ON td.turma_id = av.turma_id AND td.disciplina_id = av.disciplina_id
JOIN turma t              ON t.id = av.turma_id
JOIN serie s              ON s.id = t.serie_id
JOIN disciplina d         ON d.id = av.disciplina_id
JOIN professor p          ON p.id = td.professor_id
JOIN avaliacao_modelo am  ON am.avaliacao_id = av.id
GROUP BY av.id, s.id, t.id, d.id, p.id
ORDER BY av.id;
```

Com a carga inicial, o resultado tem **1.096 linhas**.

## Consulta de exemplo

Consulta de exemplo, com os alunos ativos por etapa:

```sql
SELECT e.nome AS etapa, count(*) AS alunos
FROM matricula m
JOIN turma t ON t.id = m.turma_id
JOIN serie s ON s.id = t.serie_id
JOIN etapa_ensino e ON e.id = s.etapa_id
WHERE m.situacao = 'Ativa'
GROUP BY e.id, e.nome
ORDER BY e.id;
```

## Como os dados são gerados

1. Na build, o `gerar_dados.py` cria o SQL com os dados fictícios.
2. Na primeira inicialização, o PostgreSQL executa `sql/01_estrutura.sql` e depois a carga gerada.
3. Os dados ficam em um volume Docker e são preservados entre reinícios.

A semente é fixa, então a mesma versão do código gera os mesmos dados. Para mudar a estrutura ou os dados, edite os arquivos e execute `make reset`.

Um volume criado antes da tabela `avaliacao` existir não ganha as novas tabelas com `make rebuild`: o PostgreSQL só roda a carga em volume vazio, então use `make reset` (**apaga os dados**).

## Alterando as credenciais

Crie um arquivo `.env` nesta pasta e execute `make reset` (**apaga os dados**):

```text
BANCO_USER=outro_usuario
BANCO_PASSWORD=outra_senha
BANCO_NOME=outro_banco
```

`BANCO_NOME` altera o banco de destino das cargas; o banco `escola` mantém o nome.
