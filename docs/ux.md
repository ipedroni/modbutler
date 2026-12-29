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

## Desinstalação e subpastas na v100

No Edge, com instalação fictícia, a aba começa sem seleção. A prévia mostra quais arquivos ficam e impede confirmar quando outro mod precisa da dependência selecionada. Cancelar volta à seleção. Confirmar atualiza os cartões após reler o disco. Desfazer recupera os arquivos. A busca por Extras encontra o ZIP em Extras/UI. Cenários em tests/ui.mjs e tests/test_removal.py.

## Ajustes concluídos na v091

- [x] No rodapé do cartão de pastas, agrupar **Esquecer pastas** e **Verificar novamente** lado a lado, nessa ordem, no canto inferior direito.
- [x] Remover o SHA-256 do ZIP da janela de detalhes do mod. Manter a verificação interna de integridade.
- [x] Remover da janela de detalhes a mensagem “Confira no Nexus se precisa de **redscript**. requires at least version 0.5.0” sem alterar a checagem de dependências.
- [x] Exibir a seção do Nexus primeiro na janela de detalhes do mod, logo abaixo do cabeçalho.

## Validação da v090 em 29/12/2026

- A grade mantém a altura dos cartões em uma, duas e três colunas. A terceira aparece a partir de 1120 px.
- No Edge, com pacotes sintéticos, cancelar a revisão não criou arquivo. A confirmação em 390 px gerou só o arquivo escolhido. O próximo clique voltou a pedir confirmação. Incluir os dois pacotes disponíveis resolveu as pendências.
- Em caso de conflito, cada mod identificou o outro nos detalhes e a geração ficou bloqueada. Arquivos idênticos podem compartilhar o destino.
- Evidências reproduzíveis em tests/ui.mjs, tests/test_butler.py e tests/test_nexus.py. A revisão cobre esse fluxo, sem nova auditoria completa.
