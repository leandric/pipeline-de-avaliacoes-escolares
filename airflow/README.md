# Airflow



O ambiente usa o **LocalExecutor**: as tasks rodam como processos do próprio scheduler, sem precisar de Redis ou workers separados.

![Apache Airflow](https://img.shields.io/badge/Apache%20Airflow-3.4.0-017CEE?logo=apacheairflow&logoColor=white)
![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-16-4169E1?logo=postgresql&logoColor=white)
![Docker Compose](https://img.shields.io/badge/Docker%20Compose-2496ED?logo=docker&logoColor=white)

> Configuração voltada para **desenvolvimento local**

## Sumário


- [Pré-requisitos](#pré-requisitos)
- [Como rodar](#como-rodar)
- [Comandos](#comandos)
- [Carga no PostgreSQL](#carga-no-postgresql)
- [Desenvolvendo DAGs](#desenvolvendo-dags)
- [Dependências Python](#dependências-python)
- [Configuração](#configuração)
- [Estrutura de pastas](#estrutura-de-pastas)

## Pré-requisitos

- Docker com o plugin Docker Compose (no Windows, Docker Desktop com a integração WSL ativada)
- `make`
- Porta `8080` livre
- Pelo menos 4 GB de memória disponível para o Docker

## Como rodar

Todos os comandos são executados dentro da pasta `airflow`.

1. Construa a imagem e suba o ambiente. Na primeira vez, o `.env` é gerado automaticamente.

   ```bash
   make rebuild
   ```

2. Acesse http://localhost:8080 com usuário `airflow` e senha `airflow`.

## Comandos

| Comando | O que faz |
|---|---|
| `make up` | sobe o ambiente |
| `make down` | para e remove os contêineres, mantendo o banco |
| `make rebuild` | reconstrói a imagem e sobe o ambiente |
| `docker compose ps` | mostra o estado dos serviços |
| `docker compose logs -f airflow-scheduler` | acompanha os logs de um serviço |
| `docker compose exec airflow-scheduler airflow dags list` | lista as DAGs |
| `docker compose exec airflow-scheduler airflow dags list-import-errors` | mostra erros de importação |
| `docker compose exec airflow-scheduler bash` | abre um terminal no contêiner |
| `docker compose down -v` | para tudo e **apaga o banco** (histórico, usuários, conexões e variáveis) |

### Conexão

A conexão `sftp_avaliacoes` é definida no `docker-compose.yaml` pela variável `AIRFLOW_CONN_SFTP_AVALIACOES`. Por vir de variável de ambiente, ela **não aparece** na lista de Connections da interface.

| Campo | Valor (dentro do Docker) |
|---|---|
| Host | `sftp-avaliacoes` |
| Porta | `22` |
| Usuário | `avaliacoes` |
| Senha | `avaliacoes123` |
| Pasta remota | `/data` |

Para acessar o servidor da sua máquina, use `localhost:2222`.

Se mudar as credenciais no `.env` do SFTP, defina os mesmos `SFTP_USER` e `SFTP_PASSWORD` no `.env` do Airflow e execute `make up` nas duas pastas.

## Desenvolvendo DAGs

Crie os arquivos `.py` em `dags/`. A pasta é montada nos contêineres, então **não é preciso rebuild**: o Airflow detecta as mudanças sozinho, o que pode levar alguns minutos para arquivos novos.

```python
import pendulum
from airflow.sdk import dag, task

@dag(
    schedule="@daily",
    start_date=pendulum.datetime(2026, 1, 1, tz="America/Sao_Paulo"),
    catchup=False,
)
def minha_dag():
    @task
    def extrair() -> list[int]:
        return [1, 2, 3]

    @task
    def somar(valores: list[int]) -> int:
        return sum(valores)

    somar(extrair())

minha_dag()
```

## Dependências Python

Os pacotes usados pelas DAGs ficam no `requirements.txt` e são instalados na build da imagem.

1. Adicione o pacote com a versão fixada:

   ```text
   pandas==3.1.0
   ```

2. Reconstrua:

   ```bash
   make rebuild
   ```

O `Dockerfile` fixa a versão do Airflow durante a instalação: se um pacote exigir outra versão, a build falha em vez de trocá-la silenciosamente.

Para consultar as versões testadas com esta release, veja o [arquivo de constraints](https://raw.githubusercontent.com/apache/airflow/constraints-3.4.0/constraints-3.12.txt).

### Ambiente Python na sua máquina

Para o editor reconhecer o `airflow` e os pacotes das DAGs (autocompletar e imports), rode na **raiz do projeto**:

```bash
make init
```

O comando cria o `.venv` com as mesmas bibliotecas da imagem (copiadas dela com `pip freeze`, então inclui o `requirements.txt` desta pasta) e com as dos demais scripts do projeto. Exige Python 3.12, o mesmo da imagem. Se você mudar o `requirements.txt` e reconstruir a imagem, rode `make init` de novo. O `mysqlclient` e o `pyodbc` ficam de fora porque precisam de bibliotecas do sistema para compilar e o projeto não os usa.

## Configuração

O arquivo `.env` é criado pelo `setup.sh`.

| Variável | Descrição |
|---|---|
| `AIRFLOW_UID` | UID do seu usuário, para os arquivos gerados não ficarem como `root` |
| `FERNET_KEY` | criptografa credenciais salvas no banco |
| `API_SECRET_KEY` | chave secreta do api-server |
| `JWT_SECRET` | assina os tokens usados entre os componentes |
| `AIRFLOW_ADMIN_USER` | usuário administrador |
| `AIRFLOW_ADMIN_PASSWORD` | senha do administrador |

- Defina usuário e senha antes da primeira subida. Para isso, rode `./setup.sh`, edite o `.env` e depois execute `make rebuild`.
- Se trocar a `FERNET_KEY` com o banco já em uso, as credenciais salvas não poderão mais ser lidas.
- Outras opções do Airflow podem ser definidas no `docker-compose.yaml` no formato `AIRFLOW__SECAO__CHAVE`.

## Estrutura de pastas

```text
airflow/
├── dags/                 # DAGs (montada nos contêineres)
├── data/                 # arquivos ingeridos
├── plugins/              # plugins do Airflow
├── config/               # configurações adicionais
├── logs/                 # logs de execução
├── Dockerfile            # imagem com as dependências do projeto
├── docker-compose.yaml   # definição dos serviços
├── requirements.txt      # pacotes Python das DAGs
├── setup.sh              # gera o .env
└── Makefile              # atalhos: up, down, rebuild
```