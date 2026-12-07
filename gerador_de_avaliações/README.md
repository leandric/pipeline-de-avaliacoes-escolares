# Gerador de avaliações

Script em Python que lê as avaliações cadastradas no banco `escola` e gera as respostas fictícias dos alunos em CSV: gabarito e respostas de cada aluno, com os problemas típicos de leitura de cartão.

O gerador **não inventa avaliações**: ele usa as tabelas [`avaliacao`](../banco/README.md#avaliacao) e [`avaliacao_modelo`](../banco/README.md#avaliacao_modelo) do banco. Dali vêm o ID que vai nos arquivos, os modelos de prova (A a D) e a **quantidade de questões** de cada avaliação.

## Como rodar

Pré-requisitos: Python 3.12, `make` e o [banco](../banco/README.md) no ar (`make -C ../banco up`).

```bash
make gerar
```

Os arquivos são gravados direto em [`SFTP/data/`](../SFTP/README.md), a pasta que o servidor SFTP expõe em `/data`, sem reiniciar nada. A primeira execução cria o ambiente virtual `.venv`.

Com a base atual, o resultado é de **4.384 arquivos**: 1.096 avaliações × 4 modelos, com 29.217 provas de alunos.

| Comando | O que faz |
|---|---|
| `make gerar` | gera as respostas (sobrescreve os arquivos de mesmo nome) |
| `make limpar` | apaga só os `prova_*.csv` de `SFTP/data/`, sem tocar em outros arquivos |


### Opções

Repasse pelo `ARGS`, por exemplo `make gerar ARGS="--turma 1 --semestre 2"`.

| Opção | Padrão | O que faz |
|---|---|---|
| `--ano` | `2026` | ano letivo das turmas |
| `--turma` | todas | gera só a turma informada (id) |
| `--disciplina` | todas | gera só a disciplina informada (código) |
| `--semestre` | ambos | gera só o semestre `1` ou `2` |
| `--avaliacao` | todas | gera só a avaliação informada (`avaliacao.id`) |
| `--destino` | `../SFTP/data` | pasta de saída |
| `--semente` | `42` | semente do sorteio: a mesma semente gera os mesmos arquivos |
| `--taxa-falta` | `0.03` | chance de o aluno faltar |
| `--taxa-branco` | `0.015` | chance de uma questão ficar em branco |
| `--taxa-dupla` | `0.005` | chance de uma questão ter dupla marcação |

Os filtros podem ser combinados. O acesso ao banco usa `localhost:5432` e as credenciais padrão do [banco](../banco/README.md#credenciais-de-acesso). Se as tiver alterado, defina `BANCO_HOST`, `BANCO_PORTA`, `BANCO_USER`, `BANCO_PASSWORD` e `ESCOLA_BANCO`.

## Formato dos arquivos

Um arquivo por **modelo de prova de cada avaliação**, sem cabeçalho, separado por vírgula e em UTF-8:

```text
prova_<ano>_aval<id da avaliação>_turma<id da turma>_disc<código da disciplina>_modelo<A-D>.csv
```

Exemplo: `prova_2026_aval0001_turma01_disc01_modeloA.csv`.

| Coluna | Conteúdo |
|---|---|
| 1 | RA do aluno (`aluno.ra`); na primeira linha, `GABARITO` |
| 2 | ID do modelo da avaliação (`avaliacao_modelo.id`), único para cada modelo de prova |
| 3 | código da disciplina (`disciplina.id`) |
| 4 | modelo da prova: `A`, `B`, `C` ou `D` |
| 5 em diante | respostas das questões, com alternativas de `A` a `E` |

- A quantidade de questões vem de `avaliacao.quantidade_questoes`, então **o número de colunas varia entre os arquivos** (de 10 a 50 respostas na carga inicial). Todas as linhas de um mesmo arquivo têm o mesmo tamanho.
- A **primeira linha** é o gabarito do modelo; as demais são os alunos que fizeram aquele modelo.
- Os alunos da turma são repartidos de forma equilibrada entre os 4 modelos, e cada modelo tem um gabarito próprio.
- O arquivo não traz a turma nem o ID da avaliação: eles ficam no nome. Para chegar à avaliação a partir do ID do modelo, use `avaliacao_modelo.avaliacao_id`.

### Marcações especiais

| Valor | Significado |
|---|---|
| ` ` (espaço) | questão em branco |
| `*` | dupla marcação |
| `NC` | aluno ausente (todas as questões da linha) |

Exemplo de uma avaliação de 10 questões (modelo A, com ID `1`; as duas últimas linhas são ilustrativas):

```text
GABARITO,1,1,A,C,C,C,B,A,A,E,C,A,A
202600082,1,1,A,D,C,C,B,C,A,D,C,A,E
202600191,1,1,A,C,C, ,B,A,*,E,C,A,A
202600168,1,1,A,NC,NC,NC,NC,NC,NC,NC,NC,NC,NC
```

## Como os dados são gerados

- As avaliações e os modelos vêm do banco, filtrados pelo ano letivo da turma e pelas opções informadas.
- Os alunos são os de matrícula `Ativa` na turma da avaliação.
- Cada aluno tem um desempenho próprio, com variação de uma prova para outra, então as notas não ficam todas iguais.
- Os erros caem em alternativas sorteadas, sempre diferentes da correta.
- O sorteio é determinístico por avaliação e modelo, então filtrar a execução não altera o conteúdo dos arquivos.
- Esta etapa não calcula notas: o peso (`avaliacao.peso`) e o valor máximo (`avaliacao.valor_maximo`) ficam no banco para a correção, que é a próxima etapa do pipeline.

Se as tabelas de avaliação não existirem (banco criado antes delas), o script avisa. Nesse caso, recrie o banco com `make -C ../banco reset`.

## Estrutura de pastas

```text
gerador_de_avaliações/
├── gerar_avaliacoes.py   # consulta o banco e gera os CSVs
├── requirements.txt      # driver do PostgreSQL (psycopg)
├── Makefile              # atalhos: gerar, limpar
└── README.md
```
