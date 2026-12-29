# Auditoria dos cartões do Mod Butler · 29/12/2026

## Resumo

A lista antiga exigia ler os detalhes de cada mod para descobrir o que faltava. Na v080, o cartão resume a situação e oferece uma ação. A altura caiu de 304 para 168 px, cerca de 45%. Os dados técnicos ficam na janela de detalhes.

## Escopo e método

Revisão heurística da seleção de mods e da conferência da instalação no Edge para Windows. Consideramos primeiro uso e uso recorrente. Usamos ZIPs fictícios com nomes longos e até oito dependências. Comparamos capturas antes e depois e exercitamos os controles no navegador. Não houve teste com participantes ou leitores de tela. A retirada de mods permanece fora do escopo.

## Achados por etapa

Escala de 0 a 4, em que 4 bloqueia a tarefa. As marcações indicam as áreas que motivaram cada mudança.

| ID | Gravidade | Evidência e critério | Correção verificada |
|---|---|---|---|
| F-01 | 3 · Alta | [Instalar, Neon](assets/cards-annotated.png). Apenas as primeiras pendências aparecem, sem total. A mesma instrução se repete. Nielsen 1 e 6. | O cartão informa o total de pendências. A ação abre a lista com as pendências primeiro. |
| F-02 | 2 · Média | [Instalar, Hotkeys](assets/cards-annotated.png). Mesmo com os requisitos atendidos, aparecem caminhos internos e a origem de cada regra. Nielsen 8. | Uma linha resume as dependências. A origem fica em **Como identificamos**. |
| F-03 | 2 · Média | [Instalar, Input Loader](assets/cards-annotated.png). O formulário aberto pede a URL mesmo durante a comparação dos cartões. Nielsen 3 e 8. | **Sem link do Nexus** sinaliza a situação. O campo fica em **Detalhes**. |
| F-04 | 2 · Média | [Desinstalar, Compiler](assets/installed-annotated.png). A tela de consulta recomenda conferir a origem antes de extrair e menciona um manifesto sem explicar a consequência. Nielsen 2 e 4. | O aviso de extração fica na aba Instalar. A consulta indica **Verificação parcial** e explica o motivo nos detalhes. |

## Jornada e pontos preservados

A redução de informação evita procurar requisitos rolando cada cartão. Consultar dados técnicos exige abrir uma janela. **Esc** retorna à grade. Mantivemos a seleção indicada pela caixa marcada e pela borda (P-01, Nielsen 1) e a indicação textual de instalação (P-02, Nielsen 6).

## Evidências

- Instalar · [Antes](assets/cards.png) · [Depois](assets/after.png)
- Desinstalar · [Antes](assets/installed.png) · [Depois](assets/after-installed.png)

## Recomendações e cobertura

As quatro correções estão implementadas. Em futuras mudanças, teste primeiro a seleção com várias pendências, depois o acesso aos detalhes e a consulta no disco. O teste em tests/ui.mjs mede a grade em 390, 820 e 1200 px e verifica os limites da barra no início, meio e fim do trilho.

A revisão priorizou as [heurísticas de Nielsen](https://www.nngroup.com/articles/ten-usability-heuristics/), a consistência visual, o controle pelo teclado e as diretrizes locais de linguagem simples. Não avaliamos conformidade integral com WCAG nem a experiência de recuperação de arquivos.
