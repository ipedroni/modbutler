# Histórico de versões do Mod Butler

## v120 — 2026-12-29

- Primeira distribuição portátil para Windows x64. Extraia o ZIP e abra Mod Butler.exe sem instalar Python ou Node.js.
- A árvore de arquivos usa setas em L para indicar cada nível.

## v110 — 2026-12-29

- O leitor identifica arquivos auxiliares pelo vínculo com a entrada principal na mesma pasta de mods, sem depender do nome do pacote.
- Pastas externas comuns a todos os arquivos são removidas do caminho de instalação. Variantes reconhecidas, destinos protegidos e executáveis não autorizados continuam bloqueados.

## v102 — 2026-12-29

- O destaque da interface e do ícone passa a ser laranja avermelhado.
- Os cartões exibem o nome do mod sem a subpasta. A busca continua aceitando caminhos.
- Uma lista completa do Nexus vale mesmo sem manifesto local. Os cartões indicam o motivo quando faltam informações.
- O Input Loader pode incluir os dois XMLs de cache e o INI junto com o plugin.
- O botão Encerrar usa os estilos de hover e foco da variante outline da coss ui nos dois temas.

## v101 — 2026-12-29

- Tema claro por padrão e seletor de tema na barra superior. A escolha fica salva neste computador.
- O botão Encerrar ganha destaque ao passar o mouse ou receber foco pelo teclado.
- A aba do navegador e o atalho do Windows usam o ícone do Mod Butler.

## v100 — 2026-12-29

- A aba Desinstalar permite revisar, confirmar e desfazer retiradas de arquivos verificados em pastas de mods. Arquivos compartilhados, alterados e protegidos ficam no disco.
- A biblioteca procura ZIPs nas subpastas e usa o caminho relativo para distinguir pacotes de mesmo nome.

## v091 — 2026-12-29

- Os botões do cartão de pastas ficam juntos à direita.
- Nos detalhes da instalação, o Nexus aparece primeiro. O hash do ZIP e os lembretes de conferência manual saíram da janela. As verificações internas continuam ativas.

## v090 — 2026-12-29

- Ao gerar o ZIP, confira quais mods precisam de dependências. Inclua os pacotes disponíveis ou confirme a criação sem eles.
- Os detalhes destacam arquivos em conflito e identificam os outros mods envolvidos. A geração continua bloqueada nesses casos.
- A grade mostra até três cartões por linha.

## v084 — 2026-12-29

- Removemos a linha acima das ações nos cartões de mods e mantivemos o espaçamento.

## v083 — 2026-12-29

- Cada pasta principal tem um cartão próprio. Setas e recuos mostram as subpastas e os arquivos sem repetir o caminho.

## v082 — 2026-12-29

- Os detalhes mostram os arquivos em cartões agrupados por pasta de destino, com a contagem de cada pasta.
- Removemos o bloco que repetia o nome do ZIP e o aviso sobre a ausência de lista local.

## v081 — 2026-12-29

- A barra de rolagem da tela inicial começa no topo e ocupa toda a altura da janela. A página usa apenas a barra personalizada.
- Removemos “Como identificamos” dos detalhes das dependências.
- O aviso de código executável aparece em uma mensagem destacada nos detalhes do mod.
- As dependências e as observações do Nexus ficam em uma única lista. O link e a opção de trocar a página ficam visíveis.
- A lista separa os arquivos por linha e abre o caminho completo ao selecionar o nome.

## v080 — 2026-12-29

- Os cartões passam de 304 para 168 px. Mostram o nome, o estado, o total de arquivos e um resumo das dependências.
- **Ver pendências** abre os requisitos em falta primeiro. **Detalhes** reúne arquivos, avisos e informações do Nexus. A rolagem fica na janela de detalhes.
- Corrige o deslocamento da barra vertical na página e nos detalhes. O indicador percorre o trilho sem ultrapassar seus limites.

## v071 — 2026-12-29

- A página e os cartões usam barras de rolagem discretas inspiradas no Pila. A biblioteca exibe cartões de tamanho uniforme em duas colunas a partir de 820 px e uma em janelas menores. Os detalhes têm rolagem própria e o nome completo do ZIP fica em Arquivos.

## v070 — 2026-12-29

- A interface permite gerar o ZIP de uma versão diferente do mesmo mod quando os arquivos no disco correspondem a uma instalação verificada, com proprietário único.
- A prévia mostra quais arquivos mudam. A geração revalida o disco e preserva os arquivos do jogo. A extração continua manual.
- O banco local guarda as evidências por instalação a partir desta versão. Na primeira atualização, pode ser necessário disponibilizar o ZIP antigo.

## v062 — 2026-12-29

- O botão Gerar ZIP fica cinza e desativado enquanto a seleção não estiver pronta. O rodapé explica o motivo. As mensagens de conflito identificam o caminho exato.

- Corrigimos a decisão da v061. Os exemplos de instalação orientam os testes e não definem uma lista de mods privilegiados na constituição.
- O leitor reconhece a entrada de plugins RED4ext pela relação entre a pasta e a DLL principal, inclusive com nomes inéditos. O reconhecimento não certifica o código do plugin. Continuam valendo os controles de destino, dependências e conflitos.

## v061 — 2026-12-29

- Reconhece recursos, scripts e dados internos dos plugins RED4ext em Bundle, Scripts e Data. Inclui a configuração cybercmd do redscript junto com o compilador.
- Registra nove mods como base de compatibilidade e mantém a verificação de conflitos no disco.
- Agrupa caminhos bloqueados por motivo em uma lista expansível com até 50 exemplos por motivo.

## v060 — 2026-12-29

- O leitor reconhece arquivos auxiliares de novos mods pela estrutura do próprio ZIP. As regras para código nativo, caminhos protegidos e conflitos continuam restritas.
- A leitura mostra o arquivo em análise e o progresso de cada etapa. Na conferência de requisitos, indica quando consulta o Nexus ou usa dados salvos.
- A validação bloqueia colisões entre arquivo e pasta, complementos sem entrada principal e arquivos auxiliares com cabeçalho MZ.

## v051 — 2026-12-29

- Corrigimos a rejeição de licenças em pastas de scripts e plugins, arquivos TOML vazios em redsUserHints, acu_rs.dll no ACU e scc_lib.dll no pacote redscript.
- A lista de ZIPs bloqueados mostra até dez caminhos incompatíveis por pacote. Os arquivos originais permanecem intactos.
- **Trocar página do Nexus** substitui **Corrigir associação**. A ação permite trocar a página usada para consultar requisitos ou cancelar a edição.

## v050 — 2026-12-29

- A interface salva os caminhos após uma leitura válida e relê as pastas automaticamente ao abrir. A seleção de mods começa vazia.
- Se a pasta do jogo estiver indisponível, a biblioteca permite consultar os ZIPs e bloqueia a geração. Os caminhos salvos continuam disponíveis para outra tentativa.
- **Esquecer pastas** remove somente os caminhos. As associações do Nexus permanecem no [banco local do usuário](README.md#dados-locais-no-windows).

## v040 — 2026-12-29

- A leitura dos ZIPs consulta o Nexus Mods automaticamente. A identificação usa a estrutura de ferramentas conhecidas ou um ID no nome do download compatível com o título público. Só é preciso informar a URL quando a identificação falha.
- As associações e os requisitos ficam em SQLite por SHA-256. A leitura reutiliza dados por 24 horas. Depois tenta atualizar os requisitos e preserva a última consulta válida em caso de falha.
- Use **Corrigir associação** se o cartão apontar para outro mod. A correção vale para as cópias idênticas do ZIP, inclusive após reiniciar.
- A análise de arquivos e manifestos continua local. O Nexus não recebe nomes de arquivos, caminhos ou hashes.

## v030 — 2026-12-29

- O inicializador fecha o terminal após abrir o navegador. O botão Encerrar desliga o servidor. Sem sinal da interface por dez minutos, o servidor se encerra.
- A consulta opcional ao Nexus Mods sugere a URL pelo ID do download ou pela ferramenta detectada. Confira o mod antes de aplicar a lista. A associação vale para o hash do ZIP durante a sessão.
- Requisitos obrigatórios identificados complementam as verificações locais. Itens com observações, DLCs, requisitos externos e listas migradas exigem revisão manual. A consulta não comprova a versão do ZIP.

## v020 — 2026-12-29

- A biblioteca reconhece CET, RED4ext e redscript pelos arquivos do pacote, mesmo quando o nome do ZIP inclui números, datas ou versões.
- Os cartões mostram a ferramenta necessária e o arquivo que indica essa dependência. Selecione um ZIP compatível ou confira a instalação no disco.
- A geração bloqueia componentes isolados, mais de um fornecedor selecionado para a mesma ferramenta e requisitos sem versão comprovada quando há exigência explícita. Os arquivos são empacotados sem execução.
- O reconhecimento não autentica os binários nem garante compatibilidade com uma versão do jogo. Layouts diferentes dos documentados podem exigir revisão.

## v012 — 2026-12-29

- O inicializador agora se chama **modbutler.cmd**. O harness pode testar a abertura dos arquivos de manutenção para escrita com -CheckWrite.
- Corrigimos a leitura da raiz red4ext e ampliamos o suporte a presets ACU, dicas de REDscript e plugins específicos do RED4ext. Os cartões sinalizam DLLs, sem executar seu conteúdo.
- Arquivos .xl vazios ou muito compactados têm tratamento específico. A lista Fora da seleção reúne os ZIPs não aceitos e permite buscar os motivos.
- O programa continua bloqueando pacotes com caminhos sem suporte. A validação não garante a procedência dos plugins nem substitui a conferência das dependências.

## v011 — 2026-12-29

- A raiz mantém o inicializador e os documentos principais. O frontend, suas dependências e o build ficam em `src/frontend/`. O material histórico foi preservado em `docs/history/`.
- O harness verifica os caminhos autorizados e aponta itens inesperados sem removê-los. As capturas dos testes e os backups de regras ficam nas pastas de cada ferramenta.
- A abertura por dois cliques e os formatos de mods permanecem iguais. Continuam valendo as limitações da v010.

## v010 — 2026-12-29

Primeira versão de desenvolvimento para Windows. Use apenas uma instalação fictícia e ZIPs de teste.

### Biblioteca e instalação

- Abra o aplicativo com dois cliques em **Abrir Mod Butler.cmd**. A interface em português usa a coss ui e funciona no navegador com um servidor local. O terminal também continua disponível.
- Escolha as pastas dos ZIPs e do jogo. Busque por nome ou arquivo, selecione vários mods e consulte caminhos, versão declarada e SHA-256 do pacote.
- Leia ZIPs mistos com arquivos de Archive, ArchiveXL, REDscript, TweakXL, Input Loader e Cyber Engine Tweaks nos [caminhos compatíveis](README.md#limites-desta-versão). Uma pasta externa única pode ser removida do caminho.
- Confira dependências obrigatórias diretas e indiretas declaradas em manifestos JSON vinculados ao ZIP. Selecione dependências disponíveis na biblioteca. O aplicativo bloqueia a geração quando falta um requisito declarado ou a versão exigida.
- Gere um ZIP consolidado para extração manual. Arquivos idênticos no mesmo caminho entram uma vez. Conteúdos divergentes bloqueiam a geração. O aplicativo preserva os ZIPs originais e não extrai arquivos no jogo.
- Verifique novamente o disco para identificar instalações completas, parciais e arquivos alterados. A aba **Desinstalar** permite consultar os mods encontrados.

### Proteções e validação

- A leitura aplica limites de tamanho, expansão e quantidade de entradas. O núcleo rejeita caminhos inválidos, links e destinos fora dos formatos aceitos.
- O projeto inclui regras locais de manutenção, verificação da estrutura, testes do núcleo e um teste da jornada no Edge com dados fictícios.

### Limitações conhecidas

Sem manifesto, a verificação de dependências fica incompleta e a geração continua disponível. Ainda faltam histórico persistente das instalações, retirada recuperável, inventário completo de arquivos oficiais e suporte a REDmod e DLLs.
