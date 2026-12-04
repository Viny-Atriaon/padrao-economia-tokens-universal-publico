"""Referência: chamada econômica à API da Anthropic num sistema em produção (TOK-API-*).

Junta num lugar só as práticas da Constituição para sistemas que chamam IA (robôs de
atendimento, classificadores, agentes de backend):

  1. prefixo fixo primeiro e marcado para cache (TOK-CACHE-01)
  2. contar tokens antes de enviar e respeitar orçamento (TOK-API-02)
  3. max_tokens do tamanho da resposta esperada (TOK-API-03)
  4. cascata: modelo barato primeiro, sobe só se o validador reprovar (TOK-API-05)
  5. limpar resultados antigos de ferramenta em conversa longa (TOK-API-01)

É modelo para copiar e adaptar, não biblioteca. Nomes de parâmetro conferidos na
documentação em 04/12/2026 (links ao lado de cada um); confira de novo antes de usar,
sobretudo os recursos marcados como beta.
Requer: pip install anthropic, e ANTHROPIC_API_KEY no ambiente (nunca no código).
"""
import anthropic

client = anthropic.Anthropic()

BARATO = "claude-haiku-5-5"   # N1: triagem, classificação, resposta de FAQ
FORTE = "claude-opus-5-5"     # N3: só quando o barato não passa no validador
ORCAMENTO_ENTRADA = 20_000    # tokens por chamada; acima disso, corte o contexto antes

# 1. Prefixo fixo: instruções e base de conhecimento que não mudam entre chamadas.
#    Vem primeiro e com cache_control; o que muda (a pergunta) vem por último.
#    https://platform.claude.com/docs/en/build-with-claude/prompt-caching
SISTEMA = [
    {"type": "text", "text": "Você é o assistente da clínica. Responda em pt-BR, em até 3 frases."},
    {"type": "text", "text": open("base_de_conhecimento.md", encoding="utf-8").read(),
     "cache_control": {"type": "ephemeral"}},
]


def contar(modelo, mensagens):
    # 2. Conta com o tokenizador do modelo que vai responder: modelos novos contam
    #    cerca de 30% mais tokens para o mesmo texto do que os antigos.
    #    https://platform.claude.com/docs/en/build-with-claude/token-counting
    r = client.messages.count_tokens(model=modelo, system=SISTEMA, messages=mensagens)
    return r.input_tokens


def responder(modelo, mensagens, max_tokens):
    return client.messages.create(
        model=modelo,
        system=SISTEMA,
        messages=mensagens,
        max_tokens=max_tokens,  # 3. tamanho da resposta esperada, com folga; não o máximo do modelo
    )


def validar(texto):
    """Validador barato e determinístico. Troque pela regra do seu caso
    (formato, campos obrigatórios, palavras proibidas, tamanho)."""
    return bool(texto.strip()) and len(texto) < 1200 and "não sei" not in texto.lower()


def atender(pergunta, historico=()):
    mensagens = [*historico, {"role": "user", "content": pergunta}]
    if contar(BARATO, mensagens) > ORCAMENTO_ENTRADA:
        mensagens = mensagens[-6:]  # corte simples; em produção, resuma o histórico antigo
    # 4. Cascata: tenta o barato; sobe para o forte só se o validador reprovar.
    #    Registre qual modelo respondeu: é isso que mostra se a cascata se paga.
    r = responder(BARATO, mensagens, max_tokens=300)
    texto = r.content[0].text
    if validar(texto):
        return texto, BARATO, r.usage
    r = responder(FORTE, mensagens, max_tokens=300)
    return r.content[0].text, FORTE, r.usage


# 5. Agente com muitas chamadas de ferramenta: limpar resultados antigos (beta).
#    Atenção: a limpeza invalida o cache do trecho limpo; compensa em conversa longa.
#    https://platform.claude.com/docs/en/build-with-claude/context-editing
def agente_longo(mensagens, ferramentas):
    return client.beta.messages.create(
        model=FORTE,
        max_tokens=2000,
        system=SISTEMA,
        tools=ferramentas,
        messages=mensagens,
        betas=["context-management-2025-06-27"],
        context_management={"edits": [{"type": "clear_tool_uses_20250919"}]},
    )
