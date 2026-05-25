# Gestão de Memória e Contexto no Claude Code

> Guia prático para times de Dev usando Claude Code
> Objetivo: manter o contexto completo de cada projeto **entre sessões** gastando o **mínimo de tokens** possível.

---

## 1. O conceito que muda tudo: são duas camadas

A maior parte do desperdício de token vem de confundir estas duas coisas:

| | **Contexto** (janela viva) | **Memória** (arquivos em disco) |
|---|---|---|
| O que é | A conversa atual carregada na "RAM" do modelo (~200K tokens) | Arquivos `.md` que sobrevivem entre sessões |
| Quanto dura | Só a sessão atual; some no `/clear` ou na compactação | Permanente, até você editar/apagar |
| Quem escreve | A conversa em si (você + Claude) | Você (`CLAUDE.md`) ou o Claude (auto-memory) |
| Custo de token | Alto e crescente a cada turno | Baixo e controlável |

**Regra de ouro:** contexto é **caro e volátil**; memória é **barata e persistente**.
O trabalho do time é empurrar o máximo de "saber do projeto" pra **memória** e manter o **contexto** enxuto.

> Definição de "projeto" aqui: cada pasta local onde guardamos o que está sendo desenvolvido.

---

## 2. Os 3 mecanismos que mantêm o contexto por projeto

### 2.1. `CLAUDE.md` na raiz da pasta — o "manual do projeto"
- Carregado **automaticamente toda sessão**.
- **Versionado no Git** → o time inteiro herda as mesmas instruções.
- É onde vão: comandos de build/test, convenções de código, estrutura de pastas, regras do projeto.

### 2.2. Auto-memory — o Claude aprende sozinho
- O Claude grava aprendizados automaticamente em `~/.claude/projects/<projeto>/memory/MEMORY.md`.
- Carrega as **primeiras 200 linhas / 25KB** por sessão; o resto fica em arquivos-tópico carregados sob demanda.
- Ligado por padrão. Inspecione/edite com `/memory`.

### 2.3. Continuidade de sessão — retomar de onde parou
- Registro de sessões + export da transcrição garantem que a próxima sessão (sua ou de outro dev) retoma sem reconstruir contexto na mão.
- No nosso ambiente já usamos `/save-session` e `/session-output` pra isso.
- **📎 Não tem essas duas ainda?** Está tudo detalhado nos anexos: **Anexo A** (o que são e como usar) e **Anexo B** (passo a passo da instalação).

---

## 3. Setup necessário (uma vez por projeto)

Faça isto **uma vez** ao começar a trabalhar numa pasta nova:

### Passo 1 — Gerar o CLAUDE.md inicial
```
/init
```
O Claude analisa o codebase e cria um `CLAUDE.md` com comandos de build, test e convenções detectadas.
Se já existir, o `/init` sugere melhorias em vez de sobrescrever.

### Passo 2 — Enxugar pra menos de 200 linhas
Arquivo grande **consome token E reduz a aderência** do modelo às instruções (recomendação oficial). Seja específico e verificável:

| ❌ Vago | ✅ Específico |
|---|---|
| "formate o código direito" | "use 2 espaços de indentação" |
| "teste suas mudanças" | "rode `npm test` antes de commitar" |
| "mantenha organizado" | "handlers de API ficam em `src/api/handlers/`" |

### Passo 3 — Versionar e separar o que é pessoal
- `CLAUDE.md` → **vai pro Git** (regras do time).
- `CLAUDE.local.md` → preferências pessoais; **adicione ao `.gitignore`**.

```gitignore
# .gitignore
CLAUDE.local.md
```

### Passo 4 (opcional) — Organizar regras grandes
Se as instruções crescerem, **não** infle o `CLAUDE.md`. Em vez disso:
- Mova workflows detalhados para **Skills** (carregam sob demanda).
- Use `.claude/rules/*.md` com escopo por caminho (carregam só quando o Claude mexe em arquivos que batem com o glob).

> **Atenção sobre imports:** a sintaxe `@arquivo.md` dentro do CLAUDE.md **organiza, mas NÃO economiza token** — o arquivo importado é carregado inteiro toda sessão. Pra economizar de verdade, use Skills.

---

## 4. Workflow durante a sessão

### 4.1. Registre aprendizados na hora — `#`
Quando algo precisar virar regra, comece a mensagem com `#`:
```
# daqui pra frente, usar pnpm em vez de npm neste projeto
```
Vai pra auto-memory automaticamente. Se for regra do time, diga "adiciona ao CLAUDE.md".

### 4.2. `/clear` ao trocar de assunto — **a economia nº 1**
Terminou a tarefa A e vai pra tarefa B sem relação? Rode:
```
/clear
```
Zera o contexto (a conversa), mas **mantém** `CLAUDE.md` + auto-memory. É o hábito que mais economiza token e quase ninguém faz.

> Dica: antes de limpar, use `/rename` pra nomear a sessão e reencontrá-la depois com `/resume`.

### 4.3. `/compact` com foco antes de estourar
Em sessões longas, em vez de deixar a compactação automática acontecer sozinha:
```
/compact foca nas mudanças de código e no output dos testes
```
O Claude resume a conversa preservando o que você indicou.

### 4.4. Diagnóstico
```
/context     → mostra o que está ocupando a janela
/usage       → mostra o consumo de tokens
/memory      → mostra/edita tudo que está carregado em memória
```

---

## 5. Economia de tokens — as 5 alavancas que mais pesam

1. **Delegue exploração a subagents.**
   "Onde está definido X?", "lê esses 10 arquivos pra entender a feature" → mande um subagent.
   Ele usa a **janela dele** e devolve só o resumo. O contexto principal fica limpo.

2. **`/clear` entre tarefas independentes.**
   Melhor que arrastar uma sessão de 150K tokens onde 90% é irrelevante.

3. **Leituras escopadas.**
   Pedido vago ("melhora o codebase") faz o Claude varrer tudo.
   Pedido específico ("adiciona validação na função `login` em `auth.ts`") lê quase nada.

4. **Workflow detalhado vai pra Skills, não pro CLAUDE.md.**
   Skills carregam sob demanda; CLAUDE.md e imports `@` carregam **sempre**.

5. **Modelo certo pro trabalho certo.**
   Sonnet pro grosso do trabalho; Opus só pra arquitetura/decisão complexa. Menos "thinking" quando a tarefa não exige.

---

## 6. Referência rápida (cola pro time)

| Comando | Quando usar |
|---|---|
| `/init` | 1x por projeto — gera o `CLAUDE.md` |
| `/memory` | Ver/editar tudo que está carregado em memória |
| `#` no início da msg | Registrar regra/aprendizado no meio da conversa |
| `/clear` | Trocar de assunto (**economia nº 1**) |
| `/compact [foco]` | Sessão longa, antes de estourar a janela |
| `/context` | Diagnosticar o que está ocupando a janela |
| `/usage` | Ver consumo de tokens |
| `/rename` + `/resume` | Nomear e retomar sessões |

---

## 7. Checklist do dev (resumo de bolso)

**Ao entrar num projeto novo:**
- [ ] Rodei `/init`
- [ ] Enxuguei o `CLAUDE.md` pra < 200 linhas, com regras específicas
- [ ] `CLAUDE.md` está no Git; `CLAUDE.local.md` está no `.gitignore`

**Durante a sessão:**
- [ ] Uso `#` pra gravar aprendizados que viram regra
- [ ] Dou `/clear` quando troco de assunto
- [ ] Uso `/compact [foco]` em sessões longas
- [ ] Delego exploração pesada a subagents

**Ao sair:**
- [ ] Salvo a sessão pra retomar o contexto depois

---

## 8. Por que isso importa (o resumo de uma linha)

> **Contexto enxuto + memória bem-cuidada = o Claude lembra do projeto inteiro gastando uma fração dos tokens.**
> Os dois hábitos que sozinhos resolvem 80%: **`CLAUDE.md` versionado por projeto** e **`/clear` disciplinado entre tarefas**.

---

## Anexo A — Entendendo o `save-session` e o `session-output` (do zero)

> Leia isto antes de instalar. É a explicação do **porquê** e do **o quê**. A instalação está no Anexo B.

### O problema: o Claude tem "amnésia" no fim do dia

Imagine um assistente genial, mas que **esquece tudo** quando você fecha a porta. No dia seguinte ele volta zerado: não lembra o que vocês fizeram, onde pararam, nem o que ficou pendente.

O Claude Code é parecido entre sessões. Cada vez que você fecha e reabre, a conversa some. Essas duas ferramentas resolvem isso — cada uma de um jeito.

### A analogia (pra fixar de uma vez)

Pensa numa **reunião de trabalho**:

- **`save-session`** é a **ata da reunião**. No fim, alguém anota: "decidimos X, ficou pendente Y, continua semana que vem". É curto, direto, e é o que você lê pra retomar rápido.
- **`session-output`** é a **gravação completa da reunião**. Tudo que foi dito, do começo ao fim, arquivado numa pasta. Você não relê todo dia, mas está lá se precisar revisar ou analisar depois.

> Uma é o **resumo pra continuar**. A outra é o **arquivo completo pra consultar**.

### O que cada uma faz, em miúdos

**`save-session` — o "fechamento do dia"**
Quando você termina e diz "fui" / "por hoje é só" — ou digita `/save-session` — ele faz 3 coisas:
1. Anota num caderninho (`claude_sessions.txt`) qual foi a sessão e em qual projeto.
2. Atualiza a **memória do projeto** com o que foi feito e o que ficou pendente.
3. Pergunta se você quer também guardar a conversa inteira (e aí chama o `session-output`).

➡️ Resultado: amanhã o Claude já "sabe" onde vocês pararam.

**`session-output` — o "arquivamento da conversa"**
Pega a conversa inteira da sessão e salva num arquivo `.md` organizado, com:
- um **resumo executivo** no topo (o que foi feito, decisões, bugs, próximos passos);
- **etiquetas (tags)** pra você achar depois;
- a **transcrição completa** embaixo.

➡️ Resultado: você acumula um "diário" de todas as sessões e consegue, por exemplo, reler 30 sessões e enxergar padrões (onde você sempre trava, que bug repete, o que funciona).

### Como fica na prática (um dia normal, do início ao fim)

1. Você trabalha normalmente com o Claude o dia inteiro.
2. No fim, você escreve uma palavra: **"fui"**.
3. O Claude dispara o `save-session` **sozinho** e pergunta: *"Quer exportar o terminal da sessão também?"*
4. Você responde **"sim"**.
5. Ele faz tudo na ordem: registra a sessão → atualiza a memória → chama o `session-output` → salva a transcrição → e te mostra um resuminho do que guardou.
6. No dia seguinte, ao reabrir o projeto, ele retoma **com contexto**.

### Perguntas que todo iniciante faz

- **"Preciso lembrar de rodar isso toda vez?"**
  Não. O `save-session` foi feito pra **disparar sozinho** quando você sinaliza que está saindo ("fui", "tchau", "encerrar"). Mas dá pra chamar na mão a qualquer momento digitando `/save-session`.

- **"Preciso das duas? Dá pra usar só uma?"**
  O `save-session` é o principal — ele sozinho já salva a memória e o registro. O `session-output` é o "extra" que guarda a conversa inteira. Mas como o `save-session` chama o `session-output`, **instale as duas** pra tudo funcionar.

- **"Onde os arquivos vão parar?"**
  A memória vai pra pasta do Claude. A transcrição vai pra pasta que **você** configura na instalação (Anexo B, Passo 2). O registro de sessões vai num `claude_sessions.txt`.

> Entendeu o conceito? Agora vá pro **Anexo B** pra instalar as duas na sua máquina.

---

## Anexo B — Instalar as skills `session-output` e `save-session`

> Já entendeu o que elas fazem (Anexo A). Agora é colocar pra funcionar. Elas trabalham juntas:
> **`save-session`** registra a sessão + salva memórias + (opcional) chama a **`session-output`**, que exporta a transcrição em `.md`. Os arquivos das duas vão junto com este doc.

### Pré-requisito
- **Python instalado.** Confira no terminal: `python --version` (precisa retornar 3.x). Se não tiver, instale do site oficial ou da Microsoft Store.

> No Windows, `~` significa `C:\Users\<seu-usuario>\`. Você também pode usar `%USERPROFILE%` no Explorer.

### São dois tipos diferentes (vão em pastas diferentes)

| Artefato | Tipo | Onde instalar |
|---|---|---|
| `session-output/` (pasta) | **Skill** | `~/.claude/skills/session-output/` |
| `save-session.md` (arquivo) | **Command** | `~/.claude/commands/save-session.md` |

### Passo a passo

**1. Instalar a skill `session-output`** (instale esta primeiro — a outra depende dela)
- Copie a pasta inteira `session-output/` para dentro de `~/.claude/skills/`.
- A estrutura final deve ficar:
  ```
  ~/.claude/skills/session-output/
  ├── SKILL.md
  └── scripts/extract_session.py
  ```

**2. ⚙️ Ajustar o caminho de saída (config obrigatória)**
- Abra `~/.claude/skills/session-output/scripts/extract_session.py`.
- Na **linha 38**, troque o caminho pelo **seu**:
  ```python
  # o que está lá (exemplo) — qualquer caminho fixo:
  OUTPUT_BASE = Path("C:/algum/caminho/Dev/.sessions-output")
  # troque pela SUA pasta, por exemplo:
  OUTPUT_BASE = Path("C:/Users/SEU_USUARIO/Dev/.sessions-output")
  ```
- É aqui que as transcrições exportadas serão gravadas. Se não ajustar, vai tentar escrever numa pasta que não existe na sua máquina.

**3. Instalar o command `save-session`**
- Copie o arquivo `save-session.md` para dentro de `~/.claude/commands/`.
- Caminho final: `~/.claude/commands/save-session.md`.

**4. (Opcional) Criar o registro de sessões**
- O `save-session` grava num arquivo `claude_sessions.txt` **um nível acima da pasta do projeto** (ex.: na sua pasta `Dev/`).
- Você pode criar um vazio antecipadamente, ou deixar que ele crie na primeira execução.

**5. Reiniciar o Claude Code**
- Skills e commands são descobertos no início da sessão. Feche e reabra pra eles aparecerem.

### Como verificar que funcionou
- Digite `/` e confira se **`/save-session`** aparece na lista.
- Peça: *"exporta essa sessão"* → a skill `session-output` deve rodar e gerar um `.md` na sua `OUTPUT_BASE`.
- Ou sinalize encerramento (*"fui"*, *"por hoje é só"*) → o `save-session` dispara sozinho e pergunta se quer arquivar a transcrição.

### Resumo de bolso da instalação
- [ ] Python OK (`python --version`)
- [ ] Pasta `session-output/` copiada pra `~/.claude/skills/`
- [ ] **Linha 38 do `extract_session.py` apontando pra MINHA pasta**
- [ ] `save-session.md` copiado pra `~/.claude/commands/`
- [ ] Reiniciei o Claude Code e `/save-session` aparece

---

*Baseado na documentação oficial do Claude Code (code.claude.com/docs) — atualizado em 2026-05.*
