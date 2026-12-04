## Modelo pela tarefa (Constituição de Economia de Tokens)

<!-- Gerado por gerar.py a partir de niveis.json — não edite à mão (MOD-TIER-02). -->

Cada tarefa vai para o modelo mais barato que dá conta dela. Na dúvida, começa pelo mais barato e sobe se o resultado vier fraco. Todo agente diz qual modelo usa.

| Nível | Modelo | Para quê |
|---|---|---|
| N1 · econômico | `gemini-3.1-flash-lite` | pesquisa na web, leitura de página e documentação, busca no código, resumos, conferências simples, triagem |
| N2 · mecânico | `gemini-3-flash-preview` | trabalho bem especificado: tela a partir de padrão pronto, testes, traduções, documentação, consertos pequenos, revisão de padrão e de fase |
| N3 · construtor | `gemini-3-pro-preview` | construção de fase ou módulo novo, consertos com várias partes, refatoração que cruza arquivos |
| N4 · máximo | `gemini-3-pro-preview` | desenho de dados, isolamento entre clientes, autenticação, permissão, pagamento, dado sensível, auditoria e correção de segurança |

- Piso: dados, isolamento entre clientes, auth, permissão, pagamento, dado sensível e segurança rodam sempre em N4.
- Duas falhas na verificação: sobe um nível e registra o motivo.
- Agentes prontos: `pesquisa-web` (N1), `levantamento` (N1), `mecanico` (N2), `construtor` (N3), `seguranca` (N4).
- Uma sessão por tarefa; buscar antes de ler; editar por trecho; saída de teste filtrada.
- Registrar tarefas relevantes em `docs/USO-DE-MODELOS.md`.

