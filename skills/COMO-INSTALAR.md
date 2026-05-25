# Como instalar: `session-output` e `save-session`

Duas ferramentas que trabalham juntas:
- **`save-session`** registra a sessão + salva a memória do projeto + (opcional) chama o **`session-output`**, que exporta a transcrição em `.md`.

> No Windows, `~` significa `C:\Users\<seu-usuario>\`. No Explorer dá pra usar `%USERPROFILE%`.

---

## Pré-requisito
- **Python instalado.** Confira: `python --version` (precisa retornar 3.x).

## São dois tipos diferentes (vão em pastas diferentes)

| Artefato | Tipo | Onde instalar |
|---|---|---|
| `session-output/` (pasta) | **Skill** | `~/.claude/skills/session-output/` |
| `save-session.md` (arquivo) | **Command** | `~/.claude/commands/save-session.md` |

---

## Passo 1 — Instalar a skill `session-output` (primeiro — a outra depende dela)
Copie a pasta inteira `session-output/` (que está aqui ao lado) para dentro de `~/.claude/skills/`. Estrutura final:
```
~/.claude/skills/session-output/
├── SKILL.md
└── scripts/extract_session.py
```

## Passo 2 — (Opcional) Ajustar o caminho de saída
Por padrão, as transcrições vão para `~/Dev/.sessions-output/` (resolve pra sua pasta de usuário automaticamente). Se quiser **outro destino**, abra `~/.claude/skills/session-output/scripts/extract_session.py` e edite a linha:
```python
OUTPUT_BASE = Path.home() / "Dev" / ".sessions-output"
# troque por, por exemplo:
OUTPUT_BASE = Path("D:/MeuDrive/.sessions-output")
```

## Passo 3 — Instalar o command `save-session`
Copie o arquivo `save-session.md` para dentro de `~/.claude/commands/`. Caminho final: `~/.claude/commands/save-session.md`.

## Passo 4 — Reiniciar o Claude Code
Skills e commands são descobertos no início da sessão. Feche e reabra pra eles aparecerem.

---

## Como verificar que funcionou
- Digite `/` e confira se **`/save-session`** aparece na lista.
- Peça: *"exporta essa sessão"* → a skill `session-output` roda e gera um `.md`.
- Ou sinalize encerramento (*"fui"*, *"por hoje é só"*) → o `save-session` dispara sozinho e pergunta se quer arquivar.

## Resumo de bolso
- [ ] Python OK (`python --version`)
- [ ] Pasta `session-output/` copiada pra `~/.claude/skills/`
- [ ] `save-session.md` copiado pra `~/.claude/commands/`
- [ ] Reiniciei o Claude Code e `/save-session` aparece
