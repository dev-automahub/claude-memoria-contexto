---
name: session-output
description: Exporta a transcrição de uma sessão do Claude Code para um arquivo .md analisável (com frontmatter YAML, sumário executivo gerado pelo Claude, tags automáticas e índice agregado por projeto). Default em markdown; suporta também .txt e dump cru .jsonl. Auto-detecta o projeto pelo CWD e a sessão mais recente. Use sempre que o usuário disser "exporta essa sessão", "salva essa conversa", "copia o terminal pra arquivo", "quero o output dessa conversa", "extrai essa sessão", "transcreve esse chat", "manda isso aqui pra um txt/md", "session-output", "salva minha sessão pra eu analisar depois", ou pedir uma versão arquivável da conversa atual ou de uma sessão passada.
---

# session-output

Exporta sessões do Claude Code para arquivos analisáveis. O caso de uso central é construir um **dataset pessoal de execuções**: cada sessão vira um `.md` com frontmatter YAML, sumário executivo, tags e estatísticas. Permite olhar 30 sessões em sequência e extrair padrões (o que funciona, onde travo, que tipo de bug aparece).

## Fluxo padrão

1. **Identificar a sessão alvo** — por padrão a mais recente do projeto no CWD. Aceita `--sessao <id>` ou `--listar`.
2. **Identificar o projeto** — por padrão derivado do CWD. Aceita `--projeto <nome-sanitizado>`.
3. **Escolher o modo** — A (default, limpo), B (`--detalhes`, com tool results), C (`--cru`, dump JSONL).
4. **Rodar o script** `scripts/extract_session.py` — gera o arquivo no caminho default ou em `--output <path>`.
5. **Preencher o sumário e as tags** — para os modos A e B em formato `.md`, o frontmatter sai com `sumario_preenchido: false` e `tags: []`. Você (Claude) lê o arquivo gerado, analisa a transcrição, edita o frontmatter pra preencher essas duas coisas.
6. **Atualizar o índice** — rodar `python extract_session.py --atualizar-indice` regenera o `_index.md` do projeto com a tabela de todas as sessões.
7. **Reportar** — caminho do arquivo, link pro índice, resumo do que foi feito.

## Pasta de destino

Padrão: `~/Dev/.sessions-output/<projeto>/` (resolve pra pasta do usuário atual via `Path.home()`). Ajuste `OUTPUT_BASE` no `scripts/extract_session.py` se quiser outro destino.

Cada projeto vira uma subpasta. O nome do projeto é extraído do último segmento da pasta sanitizada do Claude Code (ex: `C---Dados-...-Dev-AutonomIA` → `AutonomIA`).

Nome do arquivo: `sessao-<YYYY-MM-DD>-<HH-MM>-<id-curto>.md` (ordenável por data + hora, com 8 chars do session ID. O timestamp garante que múltiplas exportações da mesma sessão gerem arquivos distintos sem sobrescrever).

Índice agregado: `_index.md` na raiz da pasta do projeto.

## Modos

### A — limpo (default, formato .md)

Extrai o que apareceu na tela:
- Mensagens do usuário (prompts, comandos, respostas curtas)
- Respostas de texto do assistant
- Resumo curto de cada tool call (ex: `[Bash] $ git status`, `[Write] foo.md (12 linhas)`)

Filtra: system-reminders, blocos `<thinking>`, expansões de skills, tool results detalhados, schemas.

Tamanho típico: 100–400 KB.

### B — detalhado (`--detalhes`)

Igual ao A, mas inclui:
- Output completo dos tool results (truncados em 2 KB cada)
- Detalhes de comandos Bash multilinha
- Diffs em Edits

Tamanho típico: 300 KB–1 MB.

### C — cru (`--cru`)

Cópia direta do `.jsonl` original. Sempre `.jsonl`, ignora `--txt`. Tamanho 2–10 MB.

## Formato do arquivo .md (modos A e B)

Estrutura pensada pra análise futura (manual ou via IA):

```markdown
---
sessao_id: <uuid>
projeto: <nome>
data: <YYYY-MM-DD>
data_inicio: <iso-timestamp>
data_fim: <iso-timestamp>
duracao_min: <float>
turnos_usuario: <int>
turnos_assistant: <int>
tool_calls_total: <int>
modo: A | B
sumario_preenchido: false  ← VOCÊ atualiza pra true depois de preencher
tags: []                    ← VOCÊ preenche com 2-5 tags relevantes
---

# Sessão <projeto> — <data>

## Sumário executivo
_a preencher_

### O que foi feito
- ...

### Decisões importantes
- ...

### Bugs / problemas e como foram resolvidos
- ...

### Próximos passos identificados
- ...

## Estatísticas
| tabela com counts |

## Transcrição
### Turno N — usuário ...
### assistant ...
```

## Como preencher o sumário e as tags

Depois que o script roda, leia o arquivo `.md` gerado. Analise a transcrição (especialmente as primeiras e últimas mensagens, e os pontos onde o usuário deu feedback negativo ou correção). Em seguida edite o frontmatter:

1. **Mude `sumario_preenchido: false` para `sumario_preenchido: true`**
2. **Preencha `tags: []`** com 2-5 tags curtas e específicas. Exemplos de tags úteis: `skill-creation`, `eval-loop`, `bug-fix`, `windows-encoding`, `mcp-config`, `whatsapp-export`, `debug`, `feature-design`, `refactor`, `cleanup`, `exploration`, `planning`, `review`. Use snake_case ou kebab-case sempre.
3. **Substitua os 4 blocos `_todo_` em "Sumário executivo"** por bullets concretos:
   - **O que foi feito** — 3-7 bullets do que foi entregue
   - **Decisões importantes** — escolhas que afetariam o futuro (ex: "default = .md", "não usar n8n")
   - **Bugs / problemas e como foram resolvidos** — incidentes técnicos com root cause e fix
   - **Próximos passos identificados** — backlog explícito ou implícito que sobrou

Princípio: o sumário deve permitir que alguém entenda 90% do valor da sessão sem ler a transcrição inteira.

## Atualizar o índice

Sempre rode `python scripts/extract_session.py --atualizar-indice` depois de gerar uma sessão. Isso regenera o `_index.md` do projeto com a tabela atualizada de todas as sessões.

## Filtros opcionais

| Flag | Quando usar |
|---|---|
| `--sessao <id>` | Exportar uma sessão específica (não a atual) |
| `--listar` | Mostrar últimas 10 sessões do projeto e perguntar qual exportar |
| `--projeto <nome-sanitizado>` | Trabalhar com sessões de outro projeto |
| `--output <path>` | Salvar em path/nome específico (override do default) |
| `--detalhes` | Modo B |
| `--cru` | Modo C |
| `--txt` | Formato .txt em vez de .md (legado, evite) |
| `--atualizar-indice` | Regenera só o `_index.md` do projeto, sem exportar |

## Detectando intenção do usuário

| Pergunta do usuário | Modo / formato |
|---|---|
| "salva essa conversa", "exporta a sessão" | A + .md |
| "quero a versão completa, com tool results" | B + .md |
| "preciso só do txt", "manda em texto puro" | A + `--txt` |
| "dump cru", "preciso reprocessar com outra ferramenta" | C |
| "exporta a sessão de ontem", "lista as sessões" | `--listar` |
| "atualiza o índice", "regenera o índice" | `--atualizar-indice` |

## Exemplos

### Exemplo 1: caso comum

Input do usuário: "exporta essa sessão pra eu analisar depois"

Ação:
1. `python scripts/extract_session.py` — gera o `.md` em `<base>/<projeto>/sessao-<data>-<id>.md`
2. Ler o arquivo gerado
3. Analisar a transcrição e preencher sumário + tags via Edit do frontmatter
4. `python scripts/extract_session.py --atualizar-indice` — regenera o índice
5. Reportar: caminho do arquivo + caminho do índice + resumo curto do que vai no sumário

### Exemplo 2: sessão antiga, outro projeto

Input: "lista as sessões do Indicadores_v2"

Ação:
1. `python scripts/extract_session.py --listar --projeto Indicadores_v2`
2. Mostrar a lista. Esperar usuário escolher.
3. (depois) `python scripts/extract_session.py --sessao <id> --projeto Indicadores_v2 --detalhes`
4. Preencher sumário + tags
5. Atualizar índice

### Exemplo 3: dump cru

Input: "me dá o jsonl cru dessa sessão"

Ação:
1. `python scripts/extract_session.py --cru`
2. Reportar caminho. Não tem sumário/tags pra preencher (modo C é cópia bruta).
3. Ainda assim rode `--atualizar-indice` (mas o cru não vai aparecer na tabela porque não é .md).

## Observações

- A sessão atual ainda está sendo escrita enquanto a skill roda. O export captura tudo até o momento da exportação, **incluindo** a própria mensagem do usuário pedindo a exportação.
- Pra economizar tokens, preencha o sumário **direto via Edit** no frontmatter — não rode o script de novo.
- O `_index.md` é regenerado do zero a cada `--atualizar-indice` lendo todos os `sessao-*.md`. Isso garante que renomeações/deleções refletem corretamente.
