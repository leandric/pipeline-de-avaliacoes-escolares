# Servidor SFTP local

Servidor SFTP (imagem [`atmoz/sftp`](https://github.com/atmoz/sftp)) que disponibiliza os arquivos da pasta `data/`.

> Configuração e credenciais voltadas para **desenvolvimento local**.

## Credenciais de acesso

| Campo | Valor |
|---|---|
| Host | `localhost` |
| Porta | `2222` |
| Usuário | `avaliacoes` |
| Senha | `avaliacoes123` |
| Pasta remota | `/data` |

O [Airflow do projeto](../airflow/README.md#ingestão-via-sftp) acessa este servidor pela rede Docker `pipeline-avaliacoes-net`, usando o host `sftp-avaliacoes` e a porta `22`.

## Comandos

Execute dentro da pasta `SFTP`. É preciso ter Docker, Docker Compose, `make` e `ssh-keygen`.

| Comando | O que faz |
|---|---|
| `make up` | sobe o servidor (gera as chaves na primeira vez) |
| `make down` | para e remove o contêiner; os arquivos de `data/` são mantidos |
| `make rebuild` | baixa a imagem mais recente e recria o contêiner |
| `docker compose logs -f` | acompanha os logs |

## Como acessar

Pelo terminal (a senha é pedida em seguida):

```bash
sftp -P 2222 avaliacoes@localhost
```

Dentro do `sftp`:

```text
cd data
ls
get prova_2026_turma01_disc02_modeloA.csv
put meu_arquivo.csv
exit
```

Clientes gráficos como FileZilla e WinSCP funcionam com os mesmos dados, usando o protocolo **SFTP**.

## Arquivos

Tudo o que for colocado em `SFTP/data/` aparece em `/data` no servidor, sem reiniciar. Envios feitos por SFTP também aparecem na pasta local.

As provas fictícias são geradas direto nesta pasta pelo [gerador de avaliações](../gerador_de_avaliações/README.md).

## Alterando as credenciais

Crie um arquivo `.env` nesta pasta e execute `make rebuild`:

```text
SFTP_USER=outro_usuario
SFTP_PASSWORD=outra_senha
SFTP_UID=1000
SFTP_GID=1000
```

Use em `SFTP_UID` e `SFTP_GID` os valores de `id -u` e `id -g`. A senha não pode conter `:`.

## Estrutura

```text
SFTP/
├── data/                 # arquivos disponíveis no servidor
├── keys/                 # chaves do servidor (geradas, fora do Git)
├── docker-compose.yaml
└── Makefile
```
