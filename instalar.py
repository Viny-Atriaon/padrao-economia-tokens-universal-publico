#!/usr/bin/env python3
"""Instalador do Padrão de Economia de Tokens num projeto. Feito para o próprio agente rodar.

Uso:
  python instalar.py --projeto CAMINHO --simular     mostra o que vai fazer, sem mudar nada
  python instalar.py --projeto CAMINHO               instala e confere
  python instalar.py --projeto CAMINHO --conferir    só confere o que já está instalado
  python instalar.py --projeto CAMINHO --remover     desfaz o que este instalador colocou no projeto

Opções:
  --ferramentas claude-code,codex,gemini-cli,cursor,grok   (padrão: as detectadas no projeto e no PATH)
  --pular rtk,serena,context7,guarda,skill,agentes,memoria
  --rtk-global   também liga o hook do rtk para Codex/Gemini/Cursor (o rtk só faz isso no escopo
                 do usuário; o Claude Code fica sempre no escopo do projeto)

O que instala (versões e hashes em ferramentas.json):
  rtk (edição oss, Apache-2.0)  compacta a saída de comandos do shell antes de chegar ao modelo
  Serena                        lê e edita por símbolo (função, classe) em vez do arquivo inteiro
  Context7                      documentação atual de bibliotecas, só o trecho pedido
  guarda de leitura (nossa)     barra Read inteiro de arquivo grande e aponta o caminho barato
  guarda de saída (nossa)       log grande fica no disco; o agente busca só o trecho
  resposta enxuta (nossa)       skill de resposta curta sem perder exatidão
  agentes por nível             os 5 agentes do gerar.py, presos ao modelo de cada nível

Escopo: tudo que é configuração fica no PROJETO (arquivos locais, fora do git quando têm caminho
da máquina). Só os binários (rtk, serena) ficam na pasta do usuário. Nenhum segredo é gravado.
Sem dependências: Python 3.9+ da biblioteca padrão.
"""
import argparse
import hashlib
import io
import json
import os
import platform
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
import urllib.request
import zipfile
from pathlib import Path

RAIZ = Path(__file__).resolve().parent
sys.path.insert(0, str(RAIZ))
import gerar  # noqa: E402

FER = json.loads((RAIZ / "ferramentas.json").read_text(encoding="utf-8"))
WINDOWS = os.name == "nt"
BIN_USUARIO = Path.home() / ".local" / "bin"
MARCA_INI, MARCA_FIM = "economia-tokens:inicio", "economia-tokens:fim"
TODAS = ["claude-code", "codex", "gemini-cli", "cursor", "grok"]

relatorio = []  # (status, item, detalhe)
SIMULAR = False


def anotar(status, item, detalhe=""):
    relatorio.append((status, item, detalhe))
    simbolo = {"ok": "✅", "feito": "🔧", "simulado": "📝", "aviso": "⚠️ ", "erro": "❌", "pulado": "⏭️ "}[status]
    print(f"{simbolo} {item}" + (f"  {detalhe}" if detalhe else ""))


def rodar(cmd, **kw):
    """Roda um comando e devolve (código, saída). Nunca levanta exceção."""
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace",
                           timeout=kw.pop("timeout", 300), **kw)
        return r.returncode, (r.stdout + r.stderr).strip()
    except (OSError, subprocess.TimeoutExpired) as e:
        return 1, str(e)


PROJ = None  # pasta do projeto; nenhum executável é aceito de dentro dela


def dentro_do_projeto(caminho):
    try:
        return PROJ is not None and Path(caminho).resolve().is_relative_to(PROJ)
    except (OSError, ValueError):
        return True


def achar(exe):
    """Caminho ABSOLUTO do executável, nunca de dentro do projeto.
    No Windows, which() e o cmd.exe procuram primeiro na pasta atual: um rtk.exe ou npx.cmd
    plantado no repositório do cliente seria executado. Por isso o instalador roda a partir
    de uma pasta neutra e recusa qualquer caminho dentro do projeto."""
    caminho = shutil.which(exe)
    if caminho and dentro_do_projeto(caminho):
        anotar("aviso", f"executável {exe} ignorado", f"{caminho} está dentro do projeto")
        caminho = None
    return str(Path(caminho).resolve()) if caminho else None


def caminho_seguro(c):
    """Caminho que vai dentro de comando de hook: recusa caracteres que o shell interpretaria."""
    if re.search(r'["$`!\n\r]', str(c)):
        sys.exit(f"caminho com caractere perigoso para comando de hook: {c!r}. Renomeie a pasta e rode de novo.")
    return Path(c).as_posix()


# ---------- arquivos de configuração ----------

def ler_json(arq):
    if not arq.exists():
        return {}
    texto = arq.read_text(encoding="utf-8").strip()
    return json.loads(texto) if texto else {}


def gravar(arq, conteudo, item):
    antigo = arq.read_text(encoding="utf-8") if arq.exists() else None
    if antigo == conteudo:
        anotar("ok", item, "já estava em dia")
        return
    if SIMULAR:
        anotar("simulado", item, f"{'criaria' if antigo is None else 'atualizaria'} {arq}")
        return
    arq.parent.mkdir(parents=True, exist_ok=True)
    if antigo is not None:
        # cópia de segurança, uma vez, em .economia/backup/ (fora do git: esses arquivos
        # costumam ter chave de API e o .gitignore do cliente só cobre o nome original)
        backup = PROJ / ".economia" / "backup"
        backup.mkdir(parents=True, exist_ok=True)
        (backup / ".gitignore").write_text("*\n", encoding="utf-8")
        copia = backup / (arq.resolve().relative_to(PROJ).as_posix().replace("/", "__") + ".antes-economia")
        if not copia.exists():
            copia.write_text(antigo, encoding="utf-8")
    arq.write_text(conteudo, encoding="utf-8", newline="\n")
    anotar("feito", item, str(arq))


def gravar_json(arq, dados, item):
    gravar(arq, json.dumps(dados, indent=2, ensure_ascii=False) + "\n", item)


def bloco_marcado(texto, novo, comentario="<!-- {} -->", sufixo=""):
    """Troca (ou acrescenta) o trecho entre as marcas. Rodar de novo não duplica.
    Nunca mexe no que está fora das marcas: o conteúdo do dono do projeto fica intacto."""
    ini, fim = comentario.format(MARCA_INI + sufixo), comentario.format(MARCA_FIM + sufixo)
    # o \n logo após a marca de início impede que "inicio" case com "inicio-agentes"
    padrao = re.compile(re.escape(ini) + r"\n.*?" + re.escape(fim) + r"\n?", re.S)
    bloco = f"{ini}\n{novo.rstrip()}\n{fim}\n" if novo else ""
    if padrao.search(texto):
        return padrao.sub(lambda _: bloco, texto)
    if not novo:
        return texto
    return (texto.rstrip() + "\n\n" if texto.strip() else "") + bloco


RTK_PURO = re.compile(r'\brtk(\.exe)?"?\s+hook\s+claude', re.I)


def eh_nosso(cmd):
    """Só os hooks que este instalador põe (ou o do rtk que ele substitui). Hook alheio fica."""
    return "rtk-seguro.py" in cmd or "guarda-leitura.py" in cmd or bool(RTK_PURO.search(cmd))


def mesclar_hooks(settings, novos):
    """novos: lista de (evento, matcher, comando). Remove hooks antigos nossos e põe os novos."""
    hooks = settings.setdefault("hooks", {})
    for evento in list(hooks):
        grupos = []
        for g in hooks[evento]:
            g = dict(g)
            g["hooks"] = [h for h in g.get("hooks", []) if not eh_nosso(h.get("command", ""))]
            if g["hooks"]:
                grupos.append(g)
        hooks[evento] = grupos
        if not grupos:
            del hooks[evento]
    for evento, matcher, comando in novos:
        hooks.setdefault(evento, []).append({"matcher": matcher, "hooks": [{"type": "command", "command": comando}]})
    if not hooks:
        settings.pop("hooks", None)
    return settings


# ---------- rtk ----------

def plataforma():
    maq = platform.machine().lower()
    arq = "arm64" if maq in ("arm64", "aarch64") else "x86_64"
    so = "windows" if WINDOWS else ("macos" if sys.platform == "darwin" else "linux")
    return f"{so}-{arq}"


def sha256_arquivo(caminho):
    h = hashlib.sha256()
    with open(caminho, "rb") as f:
        for bloco in iter(lambda: f.read(1 << 20), b""):
            h.update(bloco)
    return h.hexdigest()


def destino_rtk():
    return BIN_USUARIO / ("rtk.exe" if WINDOWS else "rtk")


def rtk_ok(caminho):
    """Confere o rtk pela identidade, não pelo que ele diz de si: SHA-256 do binário igual ao
    fixado em ferramentas.json. Um rtk qualquer no PATH (edição completa, build de terceiros,
    o Rust Type Kit ou um binário plantado) não passa."""
    if not caminho or not Path(caminho).is_file():
        return False, "não encontrado"
    asset = FER["rtk"]["assets"].get(plataforma())
    if not asset:
        return False, f"sem binário oficial para {plataforma()}"
    if sha256_arquivo(caminho) != asset["sha256_binario"]:
        return False, "binário diferente do oficial fixado (hash não bate)"
    cod, saida = rodar([caminho, "--version"])
    versao = re.escape(FER["rtk"]["versao"].lstrip("v"))
    if cod != 0 or not re.search(rf"(^|\s)v?{versao}(\s|$)", saida):
        return False, f"versão inesperada: {saida[:80]}"
    return True, saida.splitlines()[0]


def instalar_rtk():
    destino = destino_rtk()  # sempre a nossa cópia; o rtk do PATH não é usado
    certo, detalhe = rtk_ok(str(destino))
    if certo:
        anotar("ok", "rtk", f"{detalhe} em {destino} (hash conferido)")
        return str(destino)
    alvo = plataforma()
    asset = FER["rtk"]["assets"].get(alvo)
    if not asset:
        anotar("erro", "rtk", f"sem binário oficial para {alvo}")
        return None
    if SIMULAR:
        anotar("simulado", "rtk", f"baixaria {asset['arquivo']} ({FER['rtk']['versao']}), conferiria SHA-256 e gravaria {destino}")
        return str(destino)
    url = FER["rtk"]["url_base"] + asset["arquivo"]
    try:
        with urllib.request.urlopen(url, timeout=120) as r:
            dados = r.read()
    except OSError as e:
        anotar("erro", "rtk", f"download falhou: {e}")
        return None
    obtido = hashlib.sha256(dados).hexdigest()
    if obtido != asset["sha256"]:
        anotar("erro", "rtk", f"SHA-256 não bate (esperado {asset['sha256'][:12]}…, veio {obtido[:12]}…): instalação recusada")
        return None
    nome_bin = "rtk.exe" if WINDOWS else "rtk"
    conteudo = None
    if asset["arquivo"].endswith(".zip"):
        with zipfile.ZipFile(io.BytesIO(dados)) as z:
            for n in z.namelist():
                if Path(n).name == nome_bin:
                    conteudo = z.read(n)
    else:
        with tarfile.open(fileobj=io.BytesIO(dados), mode="r:gz") as t:
            for m in t.getmembers():
                if m.isfile() and Path(m.name).name == nome_bin:
                    conteudo = t.extractfile(m).read()
    if not conteudo or hashlib.sha256(conteudo).hexdigest() != asset["sha256_binario"]:
        anotar("erro", "rtk", "binário dentro do pacote ausente ou com hash diferente do fixado")
        return None
    BIN_USUARIO.mkdir(parents=True, exist_ok=True)
    destino.write_bytes(conteudo)
    if not WINDOWS:
        destino.chmod(0o755)
    certo, detalhe = rtk_ok(str(destino))
    if not certo:
        anotar("erro", "rtk", detalhe)
        return None
    rodar([str(destino), "telemetry", "disable"])  # já vem desligada; isto garante
    anotar("feito", "rtk", f"{detalhe} em {destino} (SHA-256 do pacote e do binário conferidos, telemetria desligada)")
    if not achar("rg"):
        anotar("aviso", "rtk", "ripgrep (rg) não está no PATH; alguns filtros do rtk precisam dele"
               + (" — winget install BurntSushi.ripgrep.MSVC" if WINDOWS else ""))
    return str(destino)


def rtk_global(rtk, ferramentas):
    anotar("aviso", "rtk global", "nesses agentes o hook do rtk vai SEM a trava de permissão e vale para TODOS os projetos "
           "da máquina: ele aprova sozinho comandos que não casarem com regra ask/deny.")
    for f, flag in (("codex", ["--codex"]), ("gemini-cli", ["--gemini"]), ("cursor", ["--agent", "cursor"])):
        if f not in ferramentas:
            continue
        if SIMULAR:
            anotar("simulado", f"rtk hook {f}", "rtk init -g --hook-only --auto-patch " + " ".join(flag))
            continue
        cod, saida = rodar([rtk, "init", "-g", "--hook-only", "--auto-patch", *flag])
        anotar("feito" if cod == 0 else "erro", f"rtk hook {f} (escopo do usuário)", saida.splitlines()[-1] if saida else "")


# ---------- Serena e Context7 ----------

def instalar_serena():
    versao = FER["serena"]["versao"]
    uv = achar("uv")
    atual = achar("serena")
    if atual and uv:
        cod, saida = rodar([uv, "tool", "list"])
        if f"{FER['serena']['pacote']} v{versao}" in saida:
            anotar("ok", "serena", f"{versao} em {atual}")
            return atual
    if not uv:
        anotar("erro", "serena", "precisa do uv (https://docs.astral.sh/uv/) para instalar")
        return None
    # --exclude-newer: dependências transitivas também respeitam a data de corte (quarentena)
    cmd = [uv, "tool", "install", "--force", "-p", "3.13", "--exclude-newer", FER["data_de_corte"],
           f"{FER['serena']['pacote']}=={versao}"]
    if SIMULAR:
        anotar("simulado", "serena", " ".join(cmd[1:]))
        return "serena"
    cod, saida = rodar(cmd, timeout=900)
    caminho = achar("serena")
    if cod != 0 or not caminho:
        anotar("erro", "serena", saida[-300:])
        return None
    anotar("feito", "serena", f"{versao} em {caminho} (dependências até {FER['data_de_corte']})")
    return caminho


PASTA_NODE = RAIZ / "ferramentas" / "node"


def bin_node(pacote):
    """Caminho do script de entrada de um pacote instalado pelo lock (sem npx, sem shim)."""
    pj = PASTA_NODE / "node_modules" / pacote / "package.json"
    if not pj.exists():
        return None
    dados = json.loads(pj.read_text(encoding="utf-8"))
    b = dados.get("bin")
    rel = b if isinstance(b, str) else (next(iter(b.values())) if b else None)
    return str((pj.parent / rel).resolve()) if rel else None


def instalar_node():
    """Context7 e ccusage pelo package-lock.json do padrão (npm ci): versões e dependências
    travadas e anteriores à data de corte. Fica na pasta do padrão, fora do projeto."""
    npm, node = achar("npm"), achar("node")
    if not npm or not node:
        anotar("erro", "Context7/ccusage", "precisa do Node.js (node e npm)")
        return None
    pronto = bin_node(FER["context7"]["pacote"]) and bin_node("ccusage")
    if pronto:
        anotar("ok", "Context7 e ccusage", f"instalados pelo lock em {PASTA_NODE}")
        return node
    if SIMULAR:
        anotar("simulado", "Context7 e ccusage", f"npm ci --ignore-scripts em {PASTA_NODE}")
        return node
    cod, saida = rodar([npm, "ci", "--ignore-scripts", "--no-audit", "--no-fund"], cwd=PASTA_NODE, timeout=900)
    if cod != 0 or not bin_node(FER["context7"]["pacote"]):
        anotar("erro", "Context7/ccusage", saida[-300:])
        return None
    anotar("feito", "Context7 e ccusage", f"npm ci pelo lock em {PASTA_NODE}")
    return node


def servidores_mcp(ferramenta, serena, node, usar_serena, usar_c7):
    """Devolve {nome: {command, args, env}} no formato comum de MCP por stdio.
    Sempre caminho absoluto: nome solto seria procurado primeiro na pasta do projeto."""
    s = {}
    if usar_serena and serena:
        s["serena"] = {
            "command": serena,
            "args": ["start-mcp-server", "--context", FER["serena"]["contextos"][ferramenta],
                     "--project-from-cwd", "--open-web-dashboard", "false"],
            "env": {"SERENA_USAGE_REPORTING": "false"},
        }
    entrada = bin_node(FER["context7"]["pacote"])
    if usar_c7 and node and (entrada or SIMULAR):
        s["context7"] = {"command": node, "args": [entrada or "<context7>"]}
    return s


def registrar_mcp_claude(proj, servidores):
    claude = achar("claude")
    if not claude:
        dados = ler_json(proj / ".mcp.json")
        dados.setdefault("mcpServers", {}).update(servidores)
        gravar_json(proj / ".mcp.json", dados, "MCP do Claude Code (.mcp.json)")
        return
    for nome, s in servidores.items():
        # o nome vem antes de -e: a opção -e é variádica e engoliria o nome
        cmd = [claude, "mcp", "add", nome, "--scope", "local"]
        for k, v in s.get("env", {}).items():
            cmd += ["-e", f"{k}={v}"]
        cmd += ["--", s["command"], *s["args"]]
        if SIMULAR:
            anotar("simulado", f"MCP {nome} no Claude Code", "claude mcp add --scope local " + nome)
            continue
        rodar([claude, "mcp", "remove", "--scope", "local", nome], cwd=proj)
        cod, saida = rodar(cmd, cwd=proj)
        anotar("feito" if cod == 0 else "erro", f"MCP {nome} no Claude Code (escopo local deste projeto)", "" if cod == 0 else saida[-200:])


def registrar_mcp_json(arq, servidores, item, chave="mcpServers"):
    dados = ler_json(arq)
    dados.setdefault(chave, {}).update(servidores)
    gravar_json(arq, dados, item)


def toml_str(v):
    return json.dumps(v, ensure_ascii=False)  # string JSON é string TOML válida


def registrar_mcp_codex(proj, servidores):
    arq = proj / ".codex" / "config.toml"
    linhas = ["# Gerado por instalar.py (Padrão de Economia de Tokens). Rodar de novo atualiza este bloco."]
    for nome, s in servidores.items():
        linhas += [f"[mcp_servers.{nome}]", f"command = {toml_str(s['command'])}",
                   "args = [" + ", ".join(toml_str(a) for a in s["args"]) + "]"]
        if s.get("env"):
            linhas.append("env = { " + ", ".join(f"{k} = {toml_str(v)}" for k, v in s["env"].items()) + " }")
        linhas.append("")
    texto = arq.read_text(encoding="utf-8") if arq.exists() else ""
    gravar(arq, bloco_marcado(texto, "\n".join(linhas), "# {}"), "MCP do Codex (.codex/config.toml)")


# ---------- nossas ferramentas, agentes, memória ----------

def copiar_nossas(proj):
    pasta = proj / ".economia"
    for origem in ("ferramentas/saida.py", "ferramentas/hooks/guarda-leitura.py", "ferramentas/hooks/rtk-seguro.py"):
        conteudo = (RAIZ / origem).read_text(encoding="utf-8")
        gravar(pasta / Path(origem).name, conteudo, f"ferramenta {Path(origem).name}")
    gravar(pasta / "LEIA-ME.md",
           "# .economia\n\nFerramentas do Padrão de Economia de Tokens, copiadas por instalar.py.\n"
           "Não edite aqui: edite no repositório do padrão e rode o instalador de novo.\n\n"
           "- `python .economia/saida.py rodar -- <comando>`: roda e guarda a saída; devolve só falhas e o fim.\n"
           "- `python .economia/saida.py buscar \"termo\"`: busca nas saídas guardadas.\n"
           "- `guarda-leitura.py`: hook do Claude Code que barra Read inteiro de arquivo grande.\n"
           "- `rtk-seguro.py`: trava na frente do rtk; ele sozinho aprovaria git push etc. sem perguntar.\n\n"
           "**Nunca libere \"não perguntar mais\" para `python .economia/saida.py rodar`:** o comando real fica\n"
           "escondido atrás do python e as regras de permissão deixariam de casar com ele. O instalador põe\n"
           "uma regra `ask` para esse prefixo; mantenha.\n",
           "ferramenta LEIA-ME")
    gi = proj / ".gitignore"
    texto = gi.read_text(encoding="utf-8") if gi.exists() else ""
    gravar(gi, bloco_marcado(texto, ".saida/\n.economia/backup/\n.claude/settings.local.json", "# {}"),
           ".gitignore (.saida/, backups e settings local)")


REGRA_SAIDA = "Bash(python .economia/saida.py rodar:*)"


def hooks_claude(proj, rtk, usar_rtk, usar_guarda):
    arq = proj / ".claude" / "settings.local.json"
    py = caminho_seguro(sys.executable)
    novos = []
    if usar_rtk and rtk:
        # sempre pela trava: o rtk sozinho aprova git push etc. sem perguntar (ver rtk-seguro.py)
        novos.append(("PreToolUse", "Bash",
                      f'"{py}" "{caminho_seguro(proj / ".economia" / "rtk-seguro.py")}" "{caminho_seguro(rtk)}"'))
    if usar_guarda:
        novos.append(("PreToolUse", "Read", f'"{py}" "{caminho_seguro(proj / ".economia" / "guarda-leitura.py")}"'))
    settings = mesclar_hooks(ler_json(arq), novos)
    # saida.py esconde o comando real: ele sempre pergunta (SEC-HOOK-01)
    ask = settings.setdefault("permissions", {}).setdefault("ask", [])
    if REGRA_SAIDA not in ask:
        ask.append(REGRA_SAIDA)
    gravar_json(arq, settings, "hooks e regra ask do Claude Code (.claude/settings.local.json)")


def instalar_agentes(proj, ferramentas):
    arquivos = gerar.montar(gerar.carregar())
    for rel, conteudo in arquivos.items():
        ferramenta, _, resto = rel.partition("/")
        if ferramenta in ferramentas and not resto.startswith("TRECHO"):
            if resto == ".codex/config.toml":  # arquivo do dono: entra como bloco marcado
                arq = proj / resto
                texto = arq.read_text(encoding="utf-8") if arq.exists() else ""
                gravar(arq, bloco_marcado(texto, conteudo, "# {}", "-agentes"), "agentes do Codex (.codex/config.toml)")
            else:
                gravar(proj / resto, conteudo, f"agente {resto}")
    reg = proj / "docs" / "USO-DE-MODELOS.md"
    if not reg.exists():
        gravar(reg, "# Uso de modelos (MED-LOG-01)\n\n| Data | Tarefa | Nível | Modelo | Subiu? | Retrabalho? |\n|---|---|---|---|---|---|\n",
               "registro docs/USO-DE-MODELOS.md")


def trecho_ferramentas(usar):
    linhas = ["", "### Ferramentas de economia instaladas", ""]
    if usar["serena"]:
        linhas.append("- **Serena (MCP):** para entender ou mudar código, use `get_symbols_overview` e `find_symbol` antes de ler arquivo; edite com `replace_symbol_body`. Leia arquivo inteiro só se o símbolo não bastar.")
    if usar["context7"]:
        linhas.append("- **Context7 (MCP):** dúvida de API de biblioteca → `resolve-library-id` e `query-docs` com pergunta específica, em vez de colar documentação.")
    if usar["rtk"]:
        linhas.append("- **rtk:** compacta sozinho a saída de git, testes e ls (hook). `rtk gain` mostra a economia.")
    linhas.append("- **Saída grande:** `python .economia/saida.py rodar -- <comando>`; depois `buscar \"termo\"` ou `ver ID INI FIM`. Nunca colar log inteiro.")
    if usar["guarda"]:
        linhas.append("- **Read de arquivo grande** é barrado pelo hook: ache o trecho com Grep ou Serena e leia com offset/limit.")
    if usar["skill"]:
        linhas.append("- **Resposta enxuta:** skill `resposta-enxuta` — resposta primeiro, sem rodeio, exatidão preservada.")
    linhas.append("- **Medir:** `python <padrão>/ferramentas/medir.py` uma vez por mês (MED-REVIEW-01).")
    return "\n".join(linhas)


def memoria(proj, ferramenta, usar):
    alvo = {"claude-code": "CLAUDE.md", "codex": "AGENTS.md", "gemini-cli": "GEMINI.md",
            "grok": "AGENTS.md", "cursor": ".cursor/rules/economia-tokens.mdc"}[ferramenta]
    nomes_trecho = {"claude-code": "claude-code/TRECHO-CLAUDE.md", "codex": "codex/TRECHO-AGENTS.md",
                    "gemini-cli": "gemini-cli/TRECHO-GEMINI.md", "grok": "grok/TRECHO-AGENTS.md",
                    "cursor": "cursor/TRECHO-REGRAS.md"}
    trecho = gerar.montar(gerar.carregar())[nomes_trecho[ferramenta]] + trecho_ferramentas(usar)
    arq = proj / alvo
    texto = arq.read_text(encoding="utf-8") if arq.exists() else ""
    if ferramenta == "cursor" and not texto:
        texto = "---\ndescription: Economia de tokens e modelo pela tarefa\nalwaysApply: true\n---\n"
    novo = bloco_marcado(texto, trecho)
    if len(novo.splitlines()) > 200:
        anotar("aviso", f"memória {alvo}", f"passaria de 200 linhas ({len(novo.splitlines())}): TOK-CTX-02 vai reprovar; enxugue o arquivo")
    gravar(arq, novo, f"memória {alvo}")


def instalar_skill(proj):
    origem = RAIZ / "ferramentas" / "skills" / "resposta-enxuta" / "SKILL.md"
    gravar(proj / ".claude" / "skills" / "resposta-enxuta" / "SKILL.md", origem.read_text(encoding="utf-8"), "skill resposta-enxuta")


# ---------- detecção, conferência, remoção ----------

def detectar(proj):
    achadas = ["claude-code"] if (achar("claude") or (proj / ".claude").exists() or (proj / "CLAUDE.md").exists()) else []
    if achar("codex") or (proj / ".codex").exists():
        achadas.append("codex")
    if achar("gemini") or (proj / ".gemini").exists() or (proj / "GEMINI.md").exists():
        achadas.append("gemini-cli")
    if (proj / ".cursor").exists():
        achadas.append("cursor")
    if (proj / ".grok").exists():
        achadas.append("grok")
    return achadas or ["claude-code"]


def conferir(proj, ferramentas):
    print("\n— Conferência —")
    certo, det = rtk_ok(str(destino_rtk()))
    anotar("ok" if certo else "aviso", "rtk oficial (hash do binário conferido)", det)
    if "claude-code" in ferramentas:
        locais = {
            "projeto local": proj / ".claude" / "settings.local.json",
            "projeto": proj / ".claude" / "settings.json",
            "usuário": Path.home() / ".claude" / "settings.json",
        }
        todos = {}
        for nome, arq in locais.items():
            try:
                s = ler_json(arq)
            except json.JSONDecodeError:
                anotar("erro", f"settings do {nome}", f"{arq} não é JSON válido")
                continue
            todos[nome] = [h.get("command", "") for gs in s.get("hooks", {}).values() for g in gs for h in g.get("hooks", [])]
            if "ANTHROPIC_BASE_URL" in json.dumps(s.get("env", {})):
                anotar("aviso", f"ANTHROPIC_BASE_URL no settings do {nome}", "pode ser o proxy do rtk (BUSL): conferir e remover")
        for nome, cmds in todos.items():
            if any(RTK_PURO.search(c) and "rtk-seguro" not in c for c in cmds):
                anotar("erro", f"hook do rtk SEM trava no settings do {nome}",
                       "ele aprova git push etc. sem perguntar e vale junto com o nosso; remova (rtk init -g --uninstall, se foi global)")
        cmds = todos.get("projeto local", [])
        anotar("ok" if any("rtk-seguro" in c for c in cmds) else "aviso", "hook rtk (com trava de permissão) no Claude Code")
        anotar("ok" if any("guarda-leitura" in c for c in cmds) else "aviso", "hook guarda-leitura no Claude Code")
        # hook apontando para arquivo que sumiu faz o python sair com código 2, que o Claude Code
        # trata como bloqueio: todo Bash/Read pararia. Conferir que cada caminho existe.
        for c in cmds:
            for caminho in re.findall(r'"([^"]+)"', c):
                if not Path(caminho).exists():
                    anotar("erro", "hook aponta para caminho que não existe", f"{caminho} — rode o instalador de novo")
        claude = achar("claude")
        if claude:
            cod, saida = rodar([claude, "mcp", "list"], cwd=proj, timeout=180)
            for nome in ("serena", "context7"):
                linha = next((l for l in saida.splitlines() if l.lower().startswith(nome)), "")
                anotar("ok" if "✓" in linha or "✔" in linha or "connected" in linha.lower() else "aviso", f"MCP {nome}", linha.strip()[:120] or "não registrado")
    r = subprocess.run([sys.executable, str(RAIZ / "audit.py"), str(proj)], capture_output=True, text=True, encoding="utf-8")
    anotar("ok" if r.returncode == 0 else "erro", "audit.py do projeto", r.stdout.strip().splitlines()[-1] if r.stdout else r.stderr[-200:])


def remover(proj):
    arq = proj / ".claude" / "settings.local.json"
    if arq.exists():
        gravar_json(arq, mesclar_hooks(ler_json(arq), []), "hooks removidos do Claude Code")
    if arq.exists():
        s = ler_json(arq)
        ask = s.get("permissions", {}).get("ask", [])
        if REGRA_SAIDA in ask:
            ask.remove(REGRA_SAIDA)
            if not ask:
                s["permissions"].pop("ask")
            if not s.get("permissions"):
                s.pop("permissions", None)
            gravar_json(arq, s, "regra ask do saida.py removida")
    claude = achar("claude")
    if claude:
        for nome in ("serena", "context7"):
            if not SIMULAR:
                rodar([claude, "mcp", "remove", "--scope", "local", nome], cwd=proj)
            anotar("simulado" if SIMULAR else "feito", f"MCP {nome} removido do Claude Code")
    for rel, chave in ((".mcp.json", "mcpServers"), (".gemini/settings.json", "mcpServers"), (".cursor/mcp.json", "mcpServers")):
        a = proj / rel
        if a.exists():
            d = ler_json(a)
            for nome in ("serena", "context7"):
                d.get(chave, {}).pop(nome, None)
            gravar_json(a, d, f"MCP removidos de {rel}")
    for rel, com in (("CLAUDE.md", "<!-- {} -->"), ("AGENTS.md", "<!-- {} -->"), ("GEMINI.md", "<!-- {} -->"),
                     (".cursor/rules/economia-tokens.mdc", "<!-- {} -->"), (".codex/config.toml", "# {}"), (".gitignore", "# {}")):
        a = proj / rel
        if a.exists():
            texto = bloco_marcado(a.read_text(encoding="utf-8"), "", com)
            gravar(a, bloco_marcado(texto, "", com, "-agentes"), f"bloco removido de {rel}")
    print("Binários (rtk em ~/.local/bin, serena via 'uv tool uninstall serena-agent') e a pasta .economia/ ficam; apague se quiser.")


def main():
    global SIMULAR
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--projeto", required=True)
    p.add_argument("--ferramentas")
    p.add_argument("--pular", default="")
    p.add_argument("--simular", action="store_true")
    p.add_argument("--conferir", action="store_true")
    p.add_argument("--remover", action="store_true")
    p.add_argument("--rtk-global", action="store_true")
    p.add_argument("--aceito-rtk-sem-trava", action="store_true",
                   help="obrigatória junto com --rtk-global: confirma que o rtk vai aprovar comandos sozinho nesses agentes")
    a = p.parse_args()
    global PROJ
    SIMULAR = a.simular
    proj = Path(a.projeto).resolve()
    if not proj.is_dir():
        sys.exit(f"pasta do projeto não existe: {proj}")
    PROJ = proj
    if a.rtk_global and not a.aceito_rtk_sem_trava:
        sys.exit("--rtk-global liga o rtk SEM a trava de permissão, para todos os projetos da máquina.\n"
                 "Só use com regras ask para git push/reset/checkout/branch -D nesses agentes, e confirme com --aceito-rtk-sem-trava.")
    if a.rtk_global and not sys.stdin.isatty():
        sys.exit("--rtk-global só roda em terminal interativo, nunca por agente.")
    # pasta neutra: no Windows, nome solto de executável é procurado primeiro na pasta atual
    os.chdir(tempfile.gettempdir())
    ferramentas = a.ferramentas.split(",") if a.ferramentas else detectar(proj)
    invalidas = [f for f in ferramentas if f not in TODAS]
    if invalidas:
        sys.exit(f"ferramenta desconhecida: {', '.join(invalidas)} (válidas: {', '.join(TODAS)})")
    pular = set(filter(None, a.pular.split(",")))
    usar = {k: k not in pular for k in ("rtk", "serena", "context7", "guarda", "skill", "agentes", "memoria")}
    print(f"Projeto: {proj}\nFerramentas: {', '.join(ferramentas)}{'  (simulação)' if SIMULAR else ''}\n")

    if a.remover:
        remover(proj)
        return
    if a.conferir:
        conferir(proj, ferramentas)
        return

    rtk = instalar_rtk() if usar["rtk"] else None
    serena = instalar_serena() if usar["serena"] else None
    node = instalar_node() if usar["context7"] else None
    copiar_nossas(proj)
    if usar["agentes"]:
        instalar_agentes(proj, ferramentas)
    for f in ferramentas:
        servidores = servidores_mcp(f, serena, node, usar["serena"], usar["context7"])
        if f == "claude-code":
            hooks_claude(proj, rtk, usar["rtk"], usar["guarda"])
            if usar["skill"]:
                instalar_skill(proj)
            if servidores:
                registrar_mcp_claude(proj, servidores)
        elif f == "codex" and servidores:
            registrar_mcp_codex(proj, servidores)
        elif f == "gemini-cli" and servidores:
            registrar_mcp_json(proj / ".gemini" / "settings.json", servidores, "MCP do Gemini CLI (.gemini/settings.json)")
        elif f == "cursor" and servidores:
            registrar_mcp_json(proj / ".cursor" / "mcp.json", servidores, "MCP do Cursor (.cursor/mcp.json)")
        elif f == "grok" and servidores:
            anotar("pulado", "MCP no Grok", "formato de configuração não confirmado na documentação; registrar à mão")
        if usar["memoria"]:
            memoria(proj, f, usar)
    if a.rtk_global and rtk:
        rtk_global(rtk, ferramentas)
    if not SIMULAR:
        conferir(proj, ferramentas)
    erros = [r for r in relatorio if r[0] == "erro"]
    print(f"\n{'Simulação concluída' if SIMULAR else 'Concluído'}: {len(erros)} erro(s).")
    sys.exit(1 if erros else 0)


if __name__ == "__main__":
    main()
