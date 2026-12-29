# CP77 Mods · Handoff para o Codex

**MVP para Windows · Interface em português do Brasil · 29 de dezembro de 2026**

## 1. O que queremos resolver

Quero escolher vários mods que já baixei, gerar um único ZIP pronto para extrair na pasta do Cyberpunk 2077 e, depois, retirar só os arquivos dos mods escolhidos. Hoje, quando um mod deixa resíduos, preciso abrir vários ZIPs para descobrir o que pertence a cada um. Quero conseguir fazer isso sem decorar a estrutura de pastas e sem perder um arquivo do jogo.

**Resultado esperado** — selecionar três mods, clicar em **Instalar**, extrair o ZIP manualmente, clicar em **Verificar instalação**, ver os três na aba **Desinstalar** e retirar um deles sem afetar os demais.

O caso que motivou o produto envolveu Input Loader, Quickhack Hotkeys, Quickhacks Sort by Slot, erros de REDscript e textos como `LocKey#28141`. Use esses exemplos nos testes. A ferramenta identifica o que existe no disco. Não atribua a causa de um bug a um mod nem prometa que o jogo o carregou.

## 2. Constituição do projeto

Leve esta seção para a constituição do repositório, no local definido pelo projeto. Se não houver convenção, use `CONSTITUTION.md` na raiz e referencie-o em `AGENTS.md`. Preserve instruções já existentes.

### I. A coss ui local é o design system

- Use a cópia da **coss ui** já baixada na pasta de assets compartilhados. Descubra o caminho a partir do workspace e das instruções locais. Registre como resolvê-lo sem gravar caminhos pessoais no Git.
- Use o componente coss ui sempre que ele estiver disponível. Antes de criar um componente, consulte o catálogo local. Componha os cartões de mod com os componentes existentes e os tokens de cor, tipografia, espaçamento, raio e foco da biblioteca.
- Não substitua a biblioteca por uma versão remota, CDN, outro design system ou imitação visual. Se faltar uma peça, tente composição primeiro. Documente a lacuna e a decisão. Não altere os assets compartilhados.

### II. A experiência deve ser compreensível e auditável

- Leia e aplique as skills locais **ux-audit** e **linguagem-simples**. Siga as referências e os critérios que elas indicarem. Registre os caminhos encontrados e evidências da revisão. Se faltarem, avance nas partes independentes e peça só o caminho necessário. Não declare uma auditoria que não realizou.
- Aplique as dez heurísticas de Nielsen nos dois fluxos. Revise estados vazios, carregamento, erro, conflito, sucesso e recuperação. Veja o roteiro da seção 7.
- Escreva em português do Brasil. Prefira verbos concretos. Diga o que aconteceu, o que foi preservado e o que a pessoa pode fazer agora. Deixe o detalhe técnico disponível sob demanda.

### III. Todo arquivo do jogo é protegido

- **Instalar** só cria um novo ZIP fora da pasta do jogo. Nunca extraia, substitua ou edite arquivos diretamente no jogo nesse fluxo. Preserve os ZIPs originais.
- **Desinstalar** só pode retirar um arquivo de mod comprovado. Exija, ao mesmo tempo, caminho relativo normalizado idêntico ao do item do ZIP após mapear a raiz válida do pacote, tamanho igual e conteúdo idêntico verificado por SHA-256 no ZIP e no disco. Um nome, data, tamanho isolado ou registro histórico não autoriza remoção.
- Mesmo uma cópia idêntica fica protegida se for um arquivo original do jogo, estiver em uso por outro mod mantido ou tiver origem incerta. Proteja executáveis e recursos oficiais, configurações originais, saves e arquivos gerados sem correspondência. Não remova pastas, não faça limpeza recursiva e não use curingas para excluir.
- Uma escolha do usuário nunca libera uma operação que viole essas regras. Aplique-as na camada que acessa o disco, inclusive se a interface pedir outra coisa. Testes e demonstrações usam apenas pastas temporárias e arquivos fictícios.

### IV. O estado vem do disco

- Separe **pacote gerado**, **arquivos encontrados** e **instalação confirmada**. Só marque como instalado depois de conferir todos os arquivos aplicáveis no destino. O histórico deve sobreviver a reinícios, mudanças manuais e atualizações.
- Trabalhe localmente. Nenhum pacote, caminho, log ou inventário deve sair do computador. Nunca execute conteúdo de um ZIP. Não exija execução como administrador.

## 3. Interface e comportamento

### Primeiro uso

Peça primeiro **Onde estão os ZIPs dos seus mods?** Ofereça **Escolher pasta** e campo para colar o caminho. Leia os ZIPs e mostre os cartões assim que possível. Depois, peça **Onde está o Cyberpunk 2077?** Valide a raiz pela presença de `bin/x64/Cyberpunk2077.exe`. Pode sugerir o caminho encontrado na Steam, com opção de trocar.

Lembre as duas pastas. Permita alterá-las e **Verificar novamente** sem reiniciar. Se a pasta do jogo estiver indisponível, mantenha a navegação nos downloads e explique quais operações exigem a verificação. Uma pasta inacessível não equivale a uma instalação vazia.

### Estrutura da janela

Duas abas permanentes, **Instalar** e **Desinstalar**, cada uma com seleção independente. No topo, pastas, busca pelo nome do mod ou arquivo e horário da última verificação. No corpo, grade compacta de cartões. No rodapé, resumo da seleção e uma única ação principal da aba. Ao filtrar, informe quantos selecionados ficaram ocultos. Revalide a seleção após nova leitura ou troca de pasta.

**Hierarquia do cartão** — caixa de seleção, nome do mod, versão e estado em destaque. Abaixo, nome completo do ZIP acessível e copiável, versão compatível do jogo e contagens. Em **Ver arquivos**, mostre a árvore expansível de pastas e arquivos com caminhos relativos, itens ignorados e motivo. Conte arquivos reais do ZIP, sem somar diretórios. Conte também as pastas implícitas. Diferencie o total encontrado do total que entrará no pacote.

Exemplo ilustrativo de conteúdo de um cartão, com números fictícios de teste.

| Campo | Exemplo |
|---|---|
| Mod | Quickhack Hotkeys · 2.3.3 |
| Arquivo | Quickhack Hotkeys-7238-2-3-3.zip |
| Compatibilidade | Versão do jogo não informada |
| Conteúdo | 3 arquivos em 6 pastas |
| Estado | Instalação parcial · 1 de 3 arquivos encontrado |
| Detalhe | Ver arquivos |

Use contraste, texto e ícone para distinguir os estados. Evite despejar hashes e logs na grade. Permita navegação por teclado, foco visível, seleção com Espaço e retorno de foco após fechar detalhes. Teste em janela compacta e com escala do Windows em 150%.

### Aba Instalar

1. Selecione os mods. Mostre versões duplicadas, dependências conhecidas e conflitos antes de gerar o pacote. Não selecione duas versões do mesmo mod sem resolver a escolha.
2. Mostre um resumo como “3 mods selecionados · 14 arquivos no ZIP · 2 arquivos compartilhados”. Explique que a extração será manual. **Instalar** abre o seletor de destino para um novo ZIP.
3. Gere um arquivo como `CP77-Mods-20261229-1830.zip`, com as pastas necessárias diretamente na raiz. Não crie uma pasta extra ao redor de tudo. Nunca inclua o banco do app, relatórios, o próprio pacote ou a ferramenta Mod Remover.
4. Reabra e confira o ZIP antes de concluir. Evite sobrescrever saídas anteriores. Se houver falha, descarte apenas o temporário criado nesta operação.
5. Mostre **ZIP pronto** e “Extraia o conteúdo em [pasta do jogo]. Se o Windows avisar que um arquivo já existe, escolha pular esse arquivo. Se houver uma diferença inesperada, cancele e verifique novamente.” Ações **Mostrar ZIP**, **Abrir pasta do jogo** e **Verificar instalação**. Não use “Instalação concluída” nessa etapa.
6. Depois da extração, verifique o disco. Se só parte dos itens apareceu, mostre o que falta. Permita retomar essa verificação depois de fechar o app.

### Aba Desinstalar

1. Mostre os mods identificados no disco, inclusive instalações manuais anteriores ao uso do app. Inclua instalações parciais e versões alteradas. Agrupe casos ambíguos para revisão.
2. Ao selecionar, apresente a lista exata de arquivos elegíveis e dos que serão mantidos, com motivo. Destaque dependências conhecidas dos mods que ficarão. Se a retirada quebrar uma dependência obrigatória conhecida, bloqueie e explique.
3. O botão **Desinstalar** abre uma confirmação com o impacto real. Exemplo “Retirar 4 arquivos de 2 mods? Outros 3 serão mantidos.” Ofereça **Cancelar** e **Desinstalar**. Se nenhum arquivo for elegível, explique o motivo junto à ação.
4. Imediatamente antes de retirar cada arquivo, valide novamente a origem, o destino, o conteúdo e os demais proprietários. Se algo mudou, interrompa e recalcule o plano. Se o jogo estiver aberto, peça para fechá-lo.
5. Guarde cópia recuperável dos itens elegíveis fora do jogo. Verifique essa cópia antes de retirar o original. Registre cada resultado, permita desfazer sem sobrescrever e confira o disco no fim. Se ocorrer falha, informe o que saiu, o que ficou e como recuperar. Nunca registre sucesso total por uma remoção parcial.

**Decisão proposta para arquivos compartilhados** — ao retirar A e manter B, preserve o arquivo idêntico que ambos usam. Registre que A foi desativado e não o reclassifique como instalado por causa desse arquivo. Se todos os arquivos forem compartilhados, explique que a desativação isolada não produziria efeito e impeça uma conclusão enganosa.

## 4. Como reconhecer mods e versões

| Dado | Regra |
|---|---|
| Nome e versão do mod | Priorize metadados declarados. Use o nome do ZIP como segunda opção e identifique inferências. Diferencie ID do Nexus, versão e data. Preserve o nome original. |
| Versão compatível do jogo | Só declare com evidência explícita em metadado, documentação do pacote ou catálogo local com fonte. Exiba a fonte. Use “Não informada” quando faltar. A versão instalada do jogo não comprova compatibilidade. |
| Identidade | Registre hash do ZIP, identificador do mod quando disponível, versão e manifesto de caminhos, tamanhos e hashes de cada arquivo. ZIPs iguais renomeados representam o mesmo pacote. |
| Estrutura | Preserve caminhos relativos. Remova uma pasta externa somente quando houver uma única raiz inequívoca. Variantes opcionais, instaladores e layouts ambíguos exigem revisão. Nunca mescle variantes silenciosamente. |
| Dependências | Mostre os requisitos declarados e as evidências. Não transforme suposições em bloqueios. Não baixe nem execute ferramentas auxiliares. |
| Instalação manual | Compare o disco com os manifestos. Um pacote completo e inequívoco pode ser reconhecido mesmo sem ter sido gerado pelo app. Correspondências parciais ou comuns a várias versões exigem análise por arquivo. |

**Estados sugeridos** — Disponível, ZIP pronto, Instalado, Parcial, Alterado, Em conflito e Sem verificação. Separe o estado do pacote do estado dos arquivos. Mostre quando o ZIP original está ausente. Se ele foi movido, ofereça **Localizar ZIP** e valide a identidade antes de habilitar a remoção. Um arquivo gerado pelo próprio app fica fora do catálogo de mods individuais.

## 5. Regras para o mecanismo de arquivos

### Proteção e conflitos

- Mantenha um inventário de caminhos oficiais por versão e DLC a partir de uma referência confiável quando disponível. Proteja também os destinos oficiais conhecidos em todas as versões. Não considere uma instalação já modificada como referência limpa. Para destinos em áreas mistas, exija evidência de que o caminho pertence a um mod. Se houver dúvida, preserve o arquivo e explique. Documente a cobertura implementada.
- Use um único plano de operações tanto na prévia quanto na execução. Valide a raiz real, os segmentos e o destino antes de qualquer operação. Rejeite caminhos absolutos, travessia para fora da raiz, caminhos de rede dentro do ZIP, nomes reservados, fluxos alternativos, links, junções e equivalências ambíguas no Windows. Não siga links na árvore do jogo.
- Limite número de entradas, tamanho descompactado e expansão. Leia em fluxo e permita cancelamento. Não carregue o jogo inteiro em memória. Isole ZIPs inválidos, criptografados ou sem suporte e explique a correção.
- Comparações de caminho seguem as regras do Windows, inclusive diferenças de caixa e de separador. Não use apenas a extensão ou a presença de uma pasta para autorizar uma alteração.

| Situação | Ao gerar o ZIP | Ao desinstalar |
|---|---|---|
| Mesmo caminho e conteúdo entre mods | Incluir uma vez e registrar todos os donos | Manter enquanto houver outro dono ativo |
| Mesmo caminho e conteúdo diferente | Bloquear e nomear os dois pacotes | Preservar se a propriedade for incerta |
| Arquivo já idêntico no destino e comprovadamente de mod | Incluir uma vez no ZIP completo e orientar a pular o arquivo existente na extração | Revalidar conteúdo e propriedade |
| Arquivo no destino diferente do esperado | Bloquear a sobrescrita | Preservar e mostrar “Arquivo alterado” |
| Arquivo original do jogo ou origem incerta | Bloquear o pacote afetado e explicar | Preservar sempre |
| Arquivo ausente | Incluir se o destino for permitido | Ignorar sem erro |
| ZIP de origem ausente ou alterado | Pedir pacote válido | Bloquear os itens sem prova verificável |

Gere o ZIP completo de todos os mods selecionados, mesmo que alguns já estejam instalados. Conte cada caminho idêntico uma única vez. Se todos os arquivos já estiverem presentes, avise que não é preciso extrair de novo. Uma extração manual fora do app pode mudar o disco depois da prévia. Avise sobre esse limite.

### Persistência

Armazene os dados do app fora do jogo e dos downloads. Separe instalações por raiz. Registre pacotes, entradas, proprietários, pacotes gerados, verificações e operações de retirada ou recuperação. Grave um diário antes de alterar o disco para retomar operações interrompidas. Se o banco faltar, reconstrua o que for comprovável pelos ZIPs e pelo disco. Nunca use uma seleção antiga para agir em outra instalação.

## 6. Implementação sugerida

O stack é uma proposta. Aproveite um projeto existente que atenda à constituição. Em um repositório vazio, avalie **Tauri 2, React, TypeScript, Rust e SQLite** para uma aplicação Windows local com a coss ui disponível. Prefira uma camada nativa pequena para os diálogos, a leitura, os manifestos e as operações no disco. Evite APIs genéricas que deixem a interface apagar caminhos arbitrários. A interface envia identificadores de seleção e plano. O núcleo resolve e revalida os caminhos.

1. **Descoberta e regras.** Leia instruções, localize assets e skills, materialize a constituição e defina exemplos de teste. Registre decisões e lacunas.
2. **Primeira entrega utilizável.** Seletores de pastas, leitura de ZIPs reais, cartões, detalhes, seleção, conflitos, geração de ZIP e nova verificação do disco. Teste do início ao fim com uma pasta de jogo fictícia.
3. **Desinstalação.** Reconhecimento de instalações prévias, histórico, prévia, proteção, retirada recuperável, desfazer e verificação. Teste falhas intermediárias.
4. **Revisão e entrega.** Audite as duas abas, corrija problemas, execute testes e build. Documente como abrir, testar e empacotar no Windows. Informe o que foi validado em Windows e o que foi apenas simulado.

Fora do MVP proposto ficam download automático, atualização em massa, execução de scripts, implantação automática via REDmod e integração com gerenciadores externos. Detecte pacotes que exigem passos adicionais e mostre a limitação.

## 7. Revisão de experiência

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

## 8. Testes que definem a entrega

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

## Referências

- [Catálogo da coss ui](https://coss.com/ui/docs) para consulta. A implementação usa a cópia local.
- [Dez heurísticas de Nielsen](https://www.nngroup.com/articles/ten-usability-heuristics/) para a revisão dos fluxos.
- [Estrutura de diretórios do Cyberpunk 2077](https://wiki.redmodding.org/cyberpunk-2077-modding/for-mod-users/users-modding-cyberpunk-2077/the-cyberpunk-2077-game-directory) para orientar o mapeamento de pastas.
- [Input Loader](https://github.com/jackhumbert/cyberpunk2077-input-loader) e [Quickhack Hotkeys](https://www.nexusmods.com/cyberpunk2077/mods/7238) como exemplos de mods distribuídos entre várias pastas.
