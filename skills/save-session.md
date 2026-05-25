---
description: Grava o ID da sessão atual e o projeto no arquivo claude_sessions.txt, salva memórias do projeto para não perder contexto na próxima sessão, e (opcionalmente) arquiva a transcrição completa da sessão chamando /session-output. EXECUTAR AUTOMATICAMENTE quando o usuário sinalizar encerramento da sessão (ex: "fui", "até mais", "vou encerrar", "tchau", "bye", "encerrar por aqui", "vou sair", "por hoje é só").
allowed-tools: Bash, Read, Edit, Write, Agent, Skill
---

# Save Session ID

Grave o ID da sessão atual, persista o contexto do projeto na memória, e ofereça arquivar a transcrição.

## Gatilhos automáticos

Execute esta skill automaticamente (sem o usuário precisar digitar `/save-session`) sempre que o usuário disser algo que sinalize encerramento da sessão, incluindo mas não limitado a:
- "fui", "fui embora", "até mais", "até logo", "tchau", "bye"
- "vou encerrar", "encerrar por aqui", "por hoje é só", "vou sair"
- "encerrando", "saindo"

## Passos

### 1. Perguntar se quer arquivar a transcrição

Logo no início, antes de qualquer outra ação, pergunte ao usuário em uma única linha curta:

> "Quer exportar o terminal da sessão também (gera transcrição .md analisável via /session-output)? (sim/não)"

Guarde a resposta. Regras:
- Resposta clara como "sim", "yes", "s", "y" → flag `arquivar = true`
- Resposta clara como "não", "nao", "no", "n" → flag `arquivar = false`
- Qualquer outra coisa, omissão, ou resposta ambígua → **assume `arquivar = false`** (default seguro, não trava o fluxo)

Não bloqueie o resto se o usuário não responder — siga em frente.

### 2. Identificar projeto e sessão

Obtenha o nome da última pasta do diretório de trabalho atual (basename do CWD).

Descubra o ID da sessão atual listando os arquivos `.jsonl` mais recentes em `~/.claude/projects/` dentro da subpasta correspondente ao projeto atual. O ID da sessão é o nome do arquivo `.jsonl` mais recente (sem a extensão).

### 3. Atualizar claude_sessions.txt

Leia o arquivo `claude_sessions.txt` no diretório pai do projeto atual (um nível acima do CWD).

Verifique se já existe uma linha com esse ID de sessão. Se já existir, informe e não duplique.

Se não existir, adicione uma nova linha no final no formato:
`NomeProjeto | id-da-sessao`

### 4. Salvar memórias do projeto

Analise a conversa atual e atualize os arquivos de memória em `~/.claude/projects/<subpasta-do-projeto>/memory/`:

- Atualize `project_proximas_tarefas.md` com tarefas concluídas nesta sessão e pendências
- Crie ou atualize outros arquivos de memória relevantes (feedback, decisões técnicas, etc.)
- Atualize o índice `MEMORY.md` se necessário

Use o frontmatter:
```
---
name: ...
description: ...
type: project | feedback | user | reference
---
```

### 5. Arquivar a transcrição (condicional)

**Só execute este passo se a flag `arquivar` do passo 1 ficou `true`.** Se ficou `false` (ou se o usuário ignorou a pergunta), pule pro passo 6.

Quando arquivar:
- Invoque a skill `session-output` (via tool Skill) — ela vai:
  1. Rodar o script Python pra extrair a transcrição em `.md`
  2. Ler o arquivo gerado
  3. Preencher o frontmatter (sumário executivo + tags) baseado na conversa
  4. Atualizar o `_index.md` do projeto

Por que esse passo fica por último: assim a transcrição capturada já inclui o próprio `/save-session` rodando, e o sumário/tags geram refletindo a sessão inteira (incluindo o encerramento).

### 6. Confirmar ao usuário

Mostre uma confirmação curta listando o que foi feito:
- Sessão registrada em `claude_sessions.txt` (ou "já existia, não duplicada")
- Quais arquivos de memória foram criados/atualizados
- Se arquivou: caminho do `.md` da transcrição + caminho do `_index.md`
- Se NÃO arquivou: dica leve "_(transcrição não foi arquivada — rode `/session-output` quando quiser)_"
