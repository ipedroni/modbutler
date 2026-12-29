# Aceite do Mod Butler
## Revisão de experiência

| Heurística de Nielsen | Evidência esperada |
|---|---|
| Visibilidade do estado | Progresso de leitura, última verificação e resultado da operação visíveis |
| Correspondência com o mundo real | Mesmos nomes de pastas e arquivos do Explorador do Windows |
| Controle e liberdade | Cancelar a prévia, limpar seleção e desfazer retirada |
| Consistência e padrões | Mesmos componentes e comandos nas duas abas |
| Prevenção de erros | Conflitos e arquivos protegidos identificados antes da confirmação |
| Reconhecimento | Árvore de arquivos, origem e motivo de preservação disponíveis sem memorizar caminhos |
| Flexibilidade e eficiência | Busca, teclado e seleção em lote com escopo explícito |
| Design minimalista | Cartões compactos, detalhes técnicos sob demanda |
| Recuperação de erros | Explicar o problema, o que ficou intacto e como continuar |
| Ajuda e documentação | Orientação curta para extrair o ZIP, verificar e recuperar arquivos |

Registre o resultado de cada revisão, a evidência, a gravidade e a correção. Verifique os textos com a skill de linguagem simples, especialmente confirmações e estados parciais.

## Testes que definem a entrega

Crie os ZIPs e a raiz fictícia durante os testes. Não dependa dos downloads pessoais.

1. **Caminho feliz.** Leia três pacotes válidos, selecione dois e confira a árvore e a contagem. Gere o ZIP. A pasta do jogo deve continuar idêntica. Simule a extração, confira a instalação, reinicie e confirme a persistência.
2. **Sobras.** Um ZIP contém três arquivos em `r6/scripts`, `r6/input` e `archive/pc/mod`. Apenas um continua no disco. Identifique o arquivo exato, sem atribuir ao mod itens parecidos.
3. **Compartilhamento.** A e B fornecem um arquivo idêntico. Gere uma cópia, remova A e preserve B. Remova B e retire o arquivo elegível uma única vez. Repita com conteúdo diferente e exija bloqueio.
4. **Proteção.** Inclua no ZIP uma cópia idêntica do executável fictício e um XML original de `r6/config`. Ambos devem permanecer intocados. Preserve um arquivo modificado com o mesmo tamanho do original e outro gerado após a instalação.
5. **Mudança no meio da operação.** Troque um arquivo após a prévia e antes da confirmação. Interrompa a retirada afetada. Simule arquivo bloqueado, falha de backup e reinício durante a operação. Confira o diário e a recuperação.
6. **Entrada problemática.** Cubra caminhos com acentos, espaços, versões duplicadas, nome com ID e data, ZIP corrompido, variantes opcionais, travessia de diretório, colisão por caixa, links e pasta de downloads ausente.
7. **Estado incerto.** Um ZIP desaparece, um pacote muda sem trocar de nome e outro não informa compatibilidade. Não autorize remoção sem prova e não invente uma versão do jogo.
8. **Histórico e interface.** Troque a pasta do jogo, volte à anterior, teste os filtros e seleções independentes, recupere uma retirada e confirme que nenhum arquivo posterior será sobrescrito.

**Pronto para uso** exige que essas verificações passem, que a auditoria de UX esteja registrada e que a entrega inclua instruções de execução e limitações. Se algo não puder ser verificado, diga exatamente o que falta.


## Dependências

Simule A exigindo B e B exigindo C. Exija confirmação na interface se C faltar ou tiver versão incompatível ou não comprovada. Mantenha o bloqueio no terminal. Libere com C compatível selecionado ou verificado no disco. Retire C da seleção e repita. Altere o disco antes da geração e exija nova validação. Cubra ciclos sem recursão infinita, opcionais ausentes e metadados incompletos. Impeça retirar B se A continuar instalado e depender dele.
