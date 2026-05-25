# Gestão de Memória e Contexto no Claude Code

Guia prático **+ duas ferramentas** para manter o contexto de cada projeto entre sessões do Claude Code, gastando o **mínimo de tokens**.

Feito para times de dev e para quem está aprendendo a usar o Claude Code com método.

---

## 📦 O que tem aqui

| Arquivo | O que é |
|---|---|
| **`claude-memoria-contexto.html`** | O guia, em página visual (abre no navegador). **Comece por aqui.** |
| `claude-memoria-contexto.md` | O mesmo guia, em markdown. |
| `skills/` | Duas ferramentas prontas pra instalar (ver abaixo). |

### As duas ferramentas (pasta `skills/`)
- **`session-output/`** — skill que exporta a transcrição da sessão em um `.md` analisável (com sumário, tags e índice).
- **`save-session.md`** — command que registra a sessão, salva a memória do projeto e (opcional) chama o `session-output`.
- **`COMO-INSTALAR.md`** — passo a passo da instalação das duas.

---

## ▶️ Por onde começar

1. Abra o **`claude-memoria-contexto.html`** (duplo-clique) e leia. São ~10 min.
2. Quando quiser instalar as duas ferramentas, siga **`skills/COMO-INSTALAR.md`** (é o mesmo conteúdo do Anexo B do guia).

---

## ✅ Requisitos
- **Claude Code** instalado.
- **Python 3.x** — só necessário para a skill `session-output`. Confira com `python --version`.

---

## ℹ️ Sobre
Material livre para uso e adaptação. Construído a partir da **documentação oficial do Claude Code** (https://code.claude.com/docs).

As duas ferramentas usam caminhos **portáteis** (`~/Dev/.sessions-output`) — cada pessoa ajusta para a própria pasta na instalação. Nenhum dado pessoal ou de empresa vai embutido.
