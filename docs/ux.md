# Revisão inicial da interface no Windows

Roteiro reproduzível em tests/ui.mjs no Edge, 1200 × 900. As capturas locais tests/results/selection.png e tests/results/check.png são regeneradas pelo teste. Revisão focada nas duas telas e na redação em português. A auditoria completa e os fluxos de recuperação continuam pendentes.

| Referência | Observação | Gravidade e decisão |
|---|---|---|
| Nielsen 1 e 6 | A seleção mostra contagens e caminhos sob demanda. O cartão exibia 0 no disco antes da primeira verificação. | Média. Omitir a contagem até haver uma pasta do jogo. |
| Nielsen 2 e 4 | O rodapé usava plurais entre parênteses. | Baixa. Flexionar mod e arquivo de acordo com o total. |
| Nielsen 3 e 7 | Limpar seleção e busca estão disponíveis. Não há cancelamento durante leituras longas. | Média. Incluir cancelamento em etapa posterior. |
| Nielsen 5 e 9 | Hotkeys bloqueou a geração até selecionar Input Loader. O botão no cartão resolveu a pendência. | Preservar. Validar mais cadeias de dependências na interface. |
| Nielsen 8 e 10 | Os cartões separam arquivos e estado. A aba de consulta explica o bloqueio da retirada. | Preservar. Falta orientação em tela para criar manifestos. |

O teste preencheu os caminhos diretamente. Não validou o diálogo nativo, leitores de tela, uso real de mods ou remoção.
