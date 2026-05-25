#!/usr/bin/env python3
"""
Exporta a transcrição de uma sessão do Claude Code para um arquivo .md analisável.

Uso:
    python extract_session.py                                # sessão atual, modo limpo .md
    python extract_session.py --detalhes                     # modo B (com tool results)
    python extract_session.py --cru                          # modo C (dump JSONL bruto)
    python extract_session.py --txt                          # forçar saída .txt em vez de .md
    python extract_session.py --listar                       # lista últimas 10 sessões do projeto
    python extract_session.py --sessao <id>                  # sessão específica
    python extract_session.py --projeto <nome-sanitizado>    # outro projeto
    python extract_session.py --output <path>                # destino custom
    python extract_session.py --atualizar-indice             # regenera _index.md do projeto
"""

import argparse
import json
import os
import re
import shutil
import sys
from collections import Counter
from datetime import datetime
from pathlib import Path


# Forçar UTF-8 no stdout/stderr pra evitar UnicodeEncodeError no Windows console
if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except AttributeError:
        pass


PROJECTS_ROOT = Path.home() / ".claude" / "projects"
# Destino padrão das transcrições — resolve pra ~/Dev/.sessions-output do usuário atual.
# Ajuste este caminho se quiser salvar em outra pasta (ex.: dentro de um OneDrive).
OUTPUT_BASE = Path.home() / "Dev" / ".sessions-output"


def sanitize_cwd_to_project_name(cwd: Path) -> str:
    """Replica a sanitização que o Claude Code faz pro CWD.

    Cada caractere não-alfanumérico vira '-'. Múltiplos especiais consecutivos
    geram múltiplos hífens (essa é a convenção do Claude Code, não colapsa).
    """
    return re.sub(r'[^A-Za-z0-9]', '-', str(cwd))


def find_project_dir(project_name: str | None, cwd: Path) -> Path:
    """Encontra a pasta do projeto em ~/.claude/projects/."""
    if project_name:
        p = PROJECTS_ROOT / project_name
        if p.exists():
            return p
        matches = [d for d in PROJECTS_ROOT.iterdir()
                   if d.is_dir() and project_name.lower() in d.name.lower()]
        if len(matches) == 1:
            return matches[0]
        if len(matches) > 1:
            print(f"Múltiplos projetos batem com '{project_name}':", file=sys.stderr)
            for m in matches:
                print(f"  - {m.name}", file=sys.stderr)
            sys.exit(2)
        print(f"Projeto não encontrado: {project_name}", file=sys.stderr)
        print(f"Disponíveis em {PROJECTS_ROOT}:", file=sys.stderr)
        for d in sorted(PROJECTS_ROOT.iterdir()):
            if d.is_dir():
                print(f"  - {d.name}", file=sys.stderr)
        sys.exit(1)

    sanitized = sanitize_cwd_to_project_name(cwd)
    p = PROJECTS_ROOT / sanitized
    if p.exists():
        return p
    print(f"Pasta do projeto não encontrada para o CWD '{cwd}'.", file=sys.stderr)
    print(f"Tentei: {p}", file=sys.stderr)
    print(f"Use --projeto <nome> para especificar manualmente.", file=sys.stderr)
    sys.exit(1)


def list_sessions(project_dir: Path, limit: int = 10) -> list[Path]:
    sessions = sorted(
        project_dir.glob("*.jsonl"),
        key=lambda p: p.stat().st_mtime,
        reverse=True
    )
    return sessions[:limit]


def find_session(project_dir: Path, session_id: str | None) -> Path:
    if session_id:
        f = project_dir / f"{session_id}.jsonl"
        if not f.exists():
            print(f"Sessão não encontrada: {f}", file=sys.stderr)
            sys.exit(1)
        return f
    sessions = list_sessions(project_dir, limit=1)
    if not sessions:
        print(f"Nenhuma sessão encontrada em {project_dir}", file=sys.stderr)
        sys.exit(1)
    return sessions[0]


def project_basename(cwd: Path) -> str:
    return cwd.name or "session"


def project_name_from_dir(project_dir: Path) -> str:
    """Extrai um nome legível do projeto a partir do nome sanitizado da pasta.

    Ex: C--Users-fulano-Dev-MeuProjeto → MeuProjeto
    Pega o último segmento depois do último '-'.
    """
    name = project_dir.name
    # Pega o último segmento entre hífens
    parts = name.rstrip("-").split("-")
    return parts[-1] if parts else name


def output_dir_for_project(project_name: str) -> Path:
    """Pasta de destino: <OUTPUT_BASE>/<projeto>/"""
    d = OUTPUT_BASE / project_name
    d.mkdir(parents=True, exist_ok=True)
    return d


def default_output_path(project_name: str, mode: str, session_id: str, fmt: str) -> Path:
    """Caminho default do output.

    Padrão: <base>/<projeto>/sessao-<YYYY-MM-DD>-<HH-MM>-<id-curto>.<ext>

    O timestamp HH-MM garante que múltiplas exportações da mesma sessão (ou
    re-exportações em momentos diferentes) gerem arquivos distintos, sem
    sobrescrever nada.
    """
    now = datetime.now().strftime("%Y-%m-%d-%H-%M")
    short_id = session_id[:8]
    out_dir = output_dir_for_project(project_name)
    if mode == "C":
        return out_dir / f"sessao-{now}-{short_id}.jsonl"
    ext = "txt" if fmt == "txt" else "md"
    return out_dir / f"sessao-{now}-{short_id}.{ext}"


def clean_user_text(text: str) -> str:
    if not text:
        return ""
    text = re.sub(r'<system-reminder>.*?</system-reminder>', '', text, flags=re.DOTALL)
    text = re.sub(r'<local-command-caveat>.*?</local-command-caveat>', '', text, flags=re.DOTALL)
    text = re.sub(r'<command-name>(.*?)</command-name>', r'/\1', text, flags=re.DOTALL)
    text = re.sub(r'<command-message>.*?</command-message>', '', text, flags=re.DOTALL)
    text = re.sub(r'<command-args>.*?</command-args>', '', text, flags=re.DOTALL)
    text = re.sub(r'<local-command-stdout>(.*?)</local-command-stdout>', r'[stdout: \1]', text, flags=re.DOTALL)
    text = re.sub(r'^ARGUMENTS:.*$', '', text, flags=re.MULTILINE)
    text = re.sub(r'^Base directory for this skill:.*$', '', text, flags=re.MULTILINE)
    text = re.sub(r'\n{3,}', '\n\n', text)
    return text.strip()


def is_skill_expansion(text: str) -> bool:
    if not text:
        return False
    if len(text) > 4000 and text.lstrip().startswith(("# ", "# Skill", "# /")):
        return True
    if "## Instructions" in text and "When to use" in text and len(text) > 3000:
        return True
    return False


def summarize_tool_use(name: str, inp: dict) -> str:
    if name == "Bash":
        cmd = inp.get("command", "").strip()
        desc = inp.get("description", "")
        first_line = cmd.split("\n")[0][:120]
        return f"[Bash: {desc}] $ {first_line}" if desc else f"[Bash] $ {first_line}"
    if name == "Read":
        return f"[Read] {inp.get('file_path', '')}"
    if name == "Write":
        n = len(inp.get("content", "").splitlines())
        return f"[Write] {inp.get('file_path', '')}  ({n} linhas)"
    if name == "Edit":
        return f"[Edit] {inp.get('file_path', '')}"
    if name == "Glob":
        return f"[Glob] {inp.get('pattern', '')}"
    if name == "Grep":
        return f"[Grep] '{inp.get('pattern', '')[:60]}'"
    if name == "Skill":
        return f"[Skill] {inp.get('skill', '')}"
    if name == "Agent":
        return f"[Agent] {inp.get('description', '')}"
    if name == "ScheduleWakeup":
        return f"[ScheduleWakeup] {inp.get('reason', '')}"
    if name == "ToolSearch":
        return f"[ToolSearch] {inp.get('query', '')[:80]}"
    return f"[{name}]"


def detail_tool_use(name: str, inp: dict) -> str:
    base = summarize_tool_use(name, inp)
    if name == "Bash":
        cmd = inp.get("command", "").strip()
        if "\n" in cmd or len(cmd) > 120:
            return f"{base}\n  comando completo:\n{indent(cmd, 4)}"
    if name == "Edit":
        old = inp.get("old_string", "")[:200]
        new = inp.get("new_string", "")[:200]
        return f"{base}\n  - {old}\n  + {new}"
    return base


def indent(text: str, n: int) -> str:
    return "\n".join(" " * n + ln for ln in text.splitlines())


def truncate_block(text: str, limit: int = 2000) -> str:
    if len(text) <= limit:
        return text
    return text[:limit] + f"\n... [truncado, +{len(text) - limit} chars]"


def extract_user_visible_text(content) -> str:
    if isinstance(content, str):
        return clean_user_text(content)
    out = []
    for blk in content:
        if isinstance(blk, dict) and blk.get("type") == "text":
            t = clean_user_text(blk.get("text", ""))
            if t:
                out.append(t)
    return "\n".join(out).strip()


def extract_text_blocks(content) -> str:
    if isinstance(content, str):
        return content
    out = []
    for blk in content:
        if isinstance(blk, dict) and blk.get("type") == "text":
            t = blk.get("text", "").strip()
            if t:
                out.append(t)
    return "\n".join(out)


def extract_tool_uses(content, mode: str) -> list[tuple[str, str]]:
    """Retorna lista de (tool_name, summary)."""
    if isinstance(content, str):
        return []
    fn = detail_tool_use if mode == "B" else summarize_tool_use
    out = []
    for blk in content:
        if isinstance(blk, dict) and blk.get("type") == "tool_use":
            name = blk.get("name", "?")
            out.append((name, fn(name, blk.get("input", {}))))
    return out


def extract_tool_results(content) -> list[str]:
    if isinstance(content, str):
        return []
    out = []
    for blk in content:
        if isinstance(blk, dict) and blk.get("type") == "tool_result":
            c = blk.get("content", "")
            if isinstance(c, list):
                txts = [b.get("text", "") for b in c if isinstance(b, dict) and b.get("type") == "text"]
                c = "\n".join(txts)
            if isinstance(c, str) and c.strip():
                out.append(truncate_block(c.strip(), 2000))
    return out


def parse_session(jsonl: Path) -> dict:
    """Parse o JSONL e retorna estatísticas + lista de turnos."""
    lines = jsonl.read_text(encoding="utf-8").splitlines()
    turns = []  # cada item: dict com role, text, tools, tool_results, timestamp
    first_ts = None
    last_ts = None
    tool_counter = Counter()

    for line in lines:
        if not line.strip():
            continue
        try:
            d = json.loads(line)
        except json.JSONDecodeError:
            continue
        if d.get("type") not in ("user", "assistant"):
            continue
        ts = d.get("timestamp")
        if ts:
            if not first_ts:
                first_ts = ts
            last_ts = ts
        msg = d.get("message", {})
        role = msg.get("role")
        content = msg.get("content", "")

        if role == "user":
            text = extract_user_visible_text(content)
            tool_results = extract_tool_results(content)
            if text and is_skill_expansion(text):
                continue
            if not text and not tool_results:
                continue
            turns.append({
                "role": "user",
                "text": text,
                "tool_results": tool_results,
                "timestamp": ts,
            })
        elif role == "assistant":
            text = extract_text_blocks(content)
            tools = extract_tool_uses(content, "B")  # capturar com detalhe pro stats
            for name, _ in tools:
                tool_counter[name] += 1
            if not text and not tools:
                continue
            turns.append({
                "role": "assistant",
                "text": text,
                "tools": tools,
                "timestamp": ts,
            })

    user_turns = sum(1 for t in turns if t["role"] == "user")
    assistant_turns = sum(1 for t in turns if t["role"] == "assistant")
    total_tools = sum(tool_counter.values())

    duration_min = None
    if first_ts and last_ts:
        try:
            t0 = datetime.fromisoformat(first_ts.replace("Z", "+00:00"))
            t1 = datetime.fromisoformat(last_ts.replace("Z", "+00:00"))
            duration_min = round((t1 - t0).total_seconds() / 60, 1)
        except (ValueError, TypeError):
            pass

    return {
        "turns": turns,
        "first_ts": first_ts,
        "last_ts": last_ts,
        "duration_min": duration_min,
        "user_turns": user_turns,
        "assistant_turns": assistant_turns,
        "tool_counter": tool_counter,
        "total_tools": total_tools,
    }


def render_md(jsonl: Path, parsed: dict, project_name: str, mode: str) -> str:
    """Renderiza modo A ou B em markdown com frontmatter."""
    today = datetime.now().strftime("%Y-%m-%d")
    duration = parsed["duration_min"]
    duration_str = f"{duration}" if duration is not None else "null"

    # Frontmatter YAML
    tool_summary = ", ".join(f"{k}: {v}" for k, v in parsed["tool_counter"].most_common(5))

    out = []
    out.append("---")
    out.append(f"sessao_id: {jsonl.stem}")
    out.append(f"projeto: {project_name}")
    out.append(f"data: {today}")
    out.append(f"data_inicio: {parsed['first_ts'] or 'null'}")
    out.append(f"data_fim: {parsed['last_ts'] or 'null'}")
    out.append(f"duracao_min: {duration_str}")
    out.append(f"turnos_usuario: {parsed['user_turns']}")
    out.append(f"turnos_assistant: {parsed['assistant_turns']}")
    out.append(f"tool_calls_total: {parsed['total_tools']}")
    out.append(f"modo: {mode}")
    out.append(f"sumario_preenchido: false")
    out.append(f"tags: []")
    out.append("---")
    out.append("")
    out.append(f"# Sessão {project_name} — {today}")
    out.append("")
    out.append("## Sumário executivo")
    out.append("")
    out.append("_A preencher (será gerado pelo Claude logo após esta exportação)._")
    out.append("")
    out.append("### O que foi feito")
    out.append("- _todo_")
    out.append("")
    out.append("### Decisões importantes")
    out.append("- _todo_")
    out.append("")
    out.append("### Bugs / problemas e como foram resolvidos")
    out.append("- _todo_")
    out.append("")
    out.append("### Próximos passos identificados")
    out.append("- _todo_")
    out.append("")
    out.append("## Estatísticas")
    out.append("")
    out.append("| Métrica | Valor |")
    out.append("|---|---|")
    out.append(f"| Turnos do usuário | {parsed['user_turns']} |")
    out.append(f"| Turnos do assistant | {parsed['assistant_turns']} |")
    out.append(f"| Tool calls totais | {parsed['total_tools']} |")
    out.append(f"| Duração estimada | {duration_str} min |")
    if tool_summary:
        out.append(f"| Top tools | {tool_summary} |")
    out.append("")
    out.append("## Transcrição")
    out.append("")

    user_count = 0
    for turn in parsed["turns"]:
        if turn["role"] == "user":
            user_count += 1
            out.append(f"### Turno {user_count} — usuário")
            out.append("")
            if turn["text"]:
                out.append(turn["text"])
                out.append("")
            if mode == "B" and turn.get("tool_results"):
                out.append("**Tool results:**")
                out.append("")
                for tr in turn["tool_results"]:
                    out.append("```")
                    out.append(tr)
                    out.append("```")
                    out.append("")
        else:
            out.append("### assistant")
            out.append("")
            if turn["text"]:
                out.append(turn["text"])
                out.append("")
            if turn.get("tools"):
                out.append("**Tool calls:**")
                out.append("")
                out.append("```tool")
                for name, summary in turn["tools"]:
                    out.append(summary)
                out.append("```")
                out.append("")

    return "\n".join(out)


def render_txt(jsonl: Path, parsed: dict, project_name: str, mode: str) -> str:
    """Renderiza em .txt (formato legado, opcional)."""
    today = datetime.now().strftime("%d/%m/%Y %H:%M")
    out = [
        "=" * 78,
        f"SESSÃO — {project_name}",
        f"ID: {jsonl.stem}  ·  Modo {mode}  ·  Gerado em {today}",
        f"Turnos: {parsed['user_turns']} usuário / {parsed['assistant_turns']} assistant  ·  Tool calls: {parsed['total_tools']}",
        "=" * 78,
        "",
    ]
    user_count = 0
    for turn in parsed["turns"]:
        if turn["role"] == "user":
            user_count += 1
            out += ["", "─" * 78, f"USUÁRIO ({user_count})", "─" * 78]
            if turn["text"]:
                out.append(turn["text"])
            if mode == "B" and turn.get("tool_results"):
                out.append("")
                out.append("  ↳ tool result:")
                for tr in turn["tool_results"]:
                    out.append(indent(tr, 4))
        else:
            out += ["", "─" * 78, "ASSISTANT", "─" * 78]
            if turn["text"]:
                out.append(turn["text"])
            if turn.get("tools"):
                out.append("")
                for _, summary in turn["tools"]:
                    out.append(f"  ⚙ {summary}")
    out += ["", "=" * 78, "FIM", "=" * 78]
    return "\n".join(out)


def render_raw(jsonl: Path, out: Path) -> int:
    shutil.copyfile(jsonl, out)
    return out.stat().st_size


def cmd_listar(project_dir: Path, project_arg: str | None):
    sessions = list_sessions(project_dir, limit=10)
    if not sessions:
        print(f"Nenhuma sessão em {project_dir}", file=sys.stderr)
        sys.exit(1)
    print(f"Últimas sessões de {project_dir.name}:")
    for i, s in enumerate(sessions, 1):
        mtime = datetime.fromtimestamp(s.stat().st_mtime).strftime("%d/%m/%Y %H:%M")
        size_kb = s.stat().st_size / 1024
        print(f"  {i:2}. {s.stem}  ({mtime} · {size_kb:.0f} KB)")
    print()
    print("Para exportar uma específica:")
    extra = f" --projeto {project_arg}" if project_arg else ""
    print(f"  python extract_session.py --sessao <id>{extra}")


def parse_frontmatter(md_path: Path) -> dict:
    """Lê o frontmatter YAML de um .md (parser simples, sem dep de PyYAML)."""
    try:
        text = md_path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return {}
    if not text.startswith("---\n"):
        return {}
    end = text.find("\n---\n", 4)
    if end < 0:
        return {}
    fm_text = text[4:end]
    out = {}
    for line in fm_text.splitlines():
        if ":" not in line:
            continue
        k, _, v = line.partition(":")
        k = k.strip()
        v = v.strip()
        if v.startswith("[") and v.endswith("]"):
            inner = v[1:-1].strip()
            v = [x.strip().strip('"\'') for x in inner.split(",") if x.strip()] if inner else []
        out[k] = v
    return out


def cmd_atualizar_indice(project_name: str):
    """Regenera o _index.md no diretório do projeto."""
    out_dir = output_dir_for_project(project_name)
    md_files = sorted(out_dir.glob("sessao-*.md"), reverse=True)

    lines = [
        "---",
        f"projeto: {project_name}",
        f"atualizado_em: {datetime.now().strftime('%Y-%m-%d %H:%M')}",
        f"total_sessoes: {len(md_files)}",
        "---",
        "",
        f"# Índice de sessões — {project_name}",
        "",
        f"_{len(md_files)} sessões registradas. Atualizado em {datetime.now().strftime('%d/%m/%Y %H:%M')}._",
        "",
        "| Data | Sessão | Duração | Turnos | Tools | Tags | Sumário |",
        "|---|---|---|---|---|---|---|",
    ]

    for md in md_files:
        fm = parse_frontmatter(md)
        data = fm.get("data", "?")
        sessao_short = (fm.get("sessao_id", md.stem) or md.stem)[:8]
        duracao = fm.get("duracao_min", "?")
        turnos = fm.get("turnos_usuario", "?")
        tools = fm.get("tool_calls_total", "?")
        tags = fm.get("tags", [])
        if isinstance(tags, list):
            tags_str = ", ".join(tags) if tags else "—"
        else:
            tags_str = str(tags)
        sumario = "✓" if fm.get("sumario_preenchido", "false") in ("true", True, "True") else "—"
        link = f"[{md.name}](./{md.name})"
        lines.append(f"| {data} | {link} | {duracao}m | {turnos} | {tools} | {tags_str} | {sumario} |")

    index_file = out_dir / "_index.md"
    index_file.write_text("\n".join(lines), encoding="utf-8")
    print(f"OK -> {index_file}")
    print(f"     {len(md_files)} sessões indexadas")


def main():
    p = argparse.ArgumentParser(description="Exporta sessão do Claude Code")
    p.add_argument("--sessao", help="ID da sessão (default: a mais recente)")
    p.add_argument("--projeto", help="Nome sanitizado do projeto (default: derivado do CWD)")
    p.add_argument("--output", help="Path do arquivo de saída")
    p.add_argument("--detalhes", action="store_true", help="Modo B: incluir tool results")
    p.add_argument("--cru", action="store_true", help="Modo C: dump direto do JSONL")
    p.add_argument("--txt", action="store_true", help="Forçar formato .txt em vez de .md")
    p.add_argument("--listar", action="store_true", help="Listar últimas 10 sessões em vez de exportar")
    p.add_argument("--atualizar-indice", action="store_true", help="Regenera _index.md do projeto")
    args = p.parse_args()

    if args.detalhes and args.cru:
        print("Não use --detalhes e --cru juntos.", file=sys.stderr)
        sys.exit(2)
    if args.cru and args.txt:
        print("--cru ignora --txt (sempre é .jsonl).", file=sys.stderr)

    cwd = Path.cwd()
    project_dir = find_project_dir(args.projeto, cwd)
    # Quando o projeto vem do CWD, usar o nome real do diretório (preserva underscores
    # e case). project_name_from_dir é fallback pra quando só temos --projeto.
    project_name = cwd.name if not args.projeto else project_name_from_dir(project_dir)

    if args.atualizar_indice:
        cmd_atualizar_indice(project_name)
        return

    if args.listar:
        cmd_listar(project_dir, args.projeto)
        return

    session_file = find_session(project_dir, args.sessao)
    mode = "C" if args.cru else ("B" if args.detalhes else "A")
    fmt = "txt" if args.txt else "md"

    output = Path(args.output) if args.output else default_output_path(project_name, mode, session_file.stem, fmt)
    output.parent.mkdir(parents=True, exist_ok=True)

    if mode == "C":
        size = render_raw(session_file, output)
    else:
        parsed = parse_session(session_file)
        if fmt == "txt":
            content = render_txt(session_file, parsed, project_name, mode)
        else:
            content = render_md(session_file, parsed, project_name, mode)
        output.write_text(content, encoding="utf-8")
        size = output.stat().st_size

    size_kb = size / 1024
    print(f"OK -> {output}")
    print(f"     {size_kb:.1f} KB · sessão {session_file.stem} · modo {mode} · formato {fmt if mode != 'C' else 'jsonl'}")
    if mode != "C" and fmt == "md":
        print()
        print("Próximos passos sugeridos:")
        print("  1. Claude lê o arquivo e preenche o sumário + tags no frontmatter")
        print(f"  2. python extract_session.py --atualizar-indice  (regenera _index.md)")


if __name__ == "__main__":
    main()
