# Constituição do Mod Butler

Aplicativo local para Windows em português do Brasil. Esta é a fonte das regras permanentes. Os dois arquivos CP77 da raiz são registros históricos. Preserve-os sem edição.

## Estrutura obrigatória

A lista abaixo define os caminhos obrigatórios e autoriza apenas seus primeiros segmentos na raiz, além dos metadados locais .git. A reorganização da v011 separa as ferramentas do frontend, os artefatos gerados e o material histórico dos arquivos usados para abrir e manter o aplicativo. Para mover ou retirar um deles, registre a justificativa, atualize esta lista e valide o harness na mesma mudança. Novos módulos podem crescer dentro das pastas existentes.

- `CONSTITUTION.md` mantém as decisões permanentes.
- `AGENTS.md` recebe as regras publicadas para este projeto.
- `CHANGELOG.md` mantém o histórico de versões na raiz.
- `README.md` explica a manutenção e a validação.
- `maintenance/plan.json` registra regras e skills locais.
- `maintenance/rules/` guarda as fontes editáveis das regras.
- `maintenance/sync-rules.ps1` publica as regras no projeto.
- `harness/check.ps1` valida a estrutura e a publicação.
- `docs/stack.md` registra a avaliação de compartilhamento.
- `src/` contém o código do aplicativo.
- `tests/README.md` define os cenários de aceite.
- `docs/history/CP77-HANDOFF.md` preserva o handoff original.
- `docs/history/CP77-PROMPT-INICIAL.txt` preserva o prompt inicial.

- `.gitignore` exclui dependências, resultados, cópias geradas e backups de manutenção.
- `modbutler.cmd` inicia o aplicativo com dois cliques.
- `harness/iniciar.ps1` prepara e inicia a interface.
- `harness/coss.py` importa os componentes da biblioteca compartilhada.
- `tests/ui.mjs` testa a interface e grava capturas em tests/results/.
- `tests/test_structure.py` testa o bloqueio de itens inesperados na raiz.
- `tests/test_butler.py` testa o núcleo.
- `src/frontend/index.html` é a entrada do Vite.
- `src/frontend/package.json` registra as dependências da interface.
- `src/frontend/package-lock.json` fixa as versões instaladas.
- `src/frontend/tsconfig.json` configura o TypeScript.
- `src/frontend/vite.config.js` configura o build.
- `src/frontend/src/main.tsx` inicia a interface React.
- `src/frontend/src/style.css` contém os estilos do aplicativo.

Execute npm em src/frontend/ ou use o parâmetro --prefix para essa pasta. Mantenha node_modules, dist e vendor dentro dela. O sincronizador local guarda backups em maintenance/backups/. Arquivos e pastas inesperados na raiz, inclusive ocultos ou ignorados pelo Git, devem interromper a validação com seus nomes. Preserve-os até identificar sua finalidade.

## Versionamento e nomenclatura

Mantenha as versões em ordem da mais recente para a mais antiga no `CHANGELOG.md`. Cada entrada começa com `## vXYZ — AAAA-MM-DD` e registra as mudanças e limitações conhecidas. Preserve as entradas anteriores. O primeiro título de versão determina a versão exibida no aplicativo.

O nome do aplicativo é **Mod Butler**. Identifique cada versão com um `v` minúsculo seguido de três algarismos, sem pontos nem espaços. Preserve zeros à esquerda. No padrão `vXYZ`, classifique a mudança pelo impacto em relação à última versão publicada.

| Posição | Quando incrementar | Exemplo a partir de `v123` |
|---|---|---|
| X · Major | Mudança estrutural de grande impacto, como uma alteração incompatível no histórico de instalações. | `v200` |
| Y · Medium | Nova funcionalidade ou ampliação relevante de um fluxo existente, como o suporte a uma nova família de mods. | `v130` |
| Z · Minor | Correção ou ajuste pontual, como melhorar a mensagem de uma dependência ausente. | `v124` |

Em cada publicação, incremente uma vez a posição de maior impacto e zere as posições à direita. Preserve as posições à esquerda. Se o algarismo a incrementar já for 9, revise a convenção antes da publicação para evitar que uma correção seja classificada como mudança maior por contagem automática.

Use o mesmo identificador na interface, nas notas de versão e na tag do Git. Por exemplo, exiba **Mod Butler v123**, use a tag `v123` e nomeie um pacote de distribuição `mod-butler-v123.zip`. Registre a data e as mudanças de cada publicação. Não reutilize uma versão publicada.

Mantenha o nome do atalho **modbutler.cmd** entre versões. A convenção do aplicativo não altera as versões dos mods, os nomes dos ZIPs de origem nem os pacotes consolidados gerados pelo usuário.

### Commit e tag de cada versão

1. Confira a branch de entrega, os arquivos modificados e as tags existentes. Use o identificador da entrada mais recente do `CHANGELOG.md` e confirme que a tag está livre.
2. Atualize a documentação, reconstrua a interface e execute o harness, os testes do núcleo e o fluxo no Edge. Corrija falhas antes de registrar a versão.
3. Selecione os arquivos da entrega com `git add`. Revise `git diff --cached`. Deixe de fora dados pessoais, segredos, dependências instaladas e saídas de build.
4. Crie um commit de versão com a mensagem `Mod Butler vXYZ — resumo da entrega`. Em seguida, crie uma tag anotada no mesmo commit com `git tag -a vXYZ HEAD -m "Mod Butler vXYZ"`. Substitua `vXYZ` pelo identificador real nos dois comandos.
5. Confirme que `git rev-parse HEAD` e `git rev-parse "vXYZ^{commit}"` retornam o mesmo hash. Confira o estado final com `git status --short`. Registre qualquer pendência sem descartar trabalho alheio.
6. Preserve as tags de versões registradas. Entregue correções em uma nova versão. Envie commits e tags a um remoto somente quando solicitado.

## Manutenção e compartilhamento

Publique regras somente no projeto, após revisar a prévia. Reutilize assets existentes. Para cada item da stack, registre finalidade, alternativa compartilhada, decisão e justificativa antes da adoção. Preserve fontes e cópias publicadas de terceiros. Para novas skills, siga o fluxo de fontes, plano, prévia e publicação do workspace.

### I. A coss ui local é o design system

- Use a cópia da **coss ui** já baixada na pasta de assets compartilhados. Descubra o caminho a partir do workspace e das instruções locais. Registre como resolvê-lo sem gravar caminhos pessoais no Git.
- Use o componente coss ui sempre que ele estiver disponível. Antes de criar um componente, consulte o catálogo local. Componha os cartões de mod com os componentes existentes e os tokens de cor, tipografia, espaçamento, raio e foco da biblioteca.
- Não substitua a biblioteca por uma versão remota, CDN, outro design system ou imitação visual. Se faltar uma peça, tente composição primeiro. Documente a lacuna e a decisão. Não altere os assets compartilhados.

### II. A experiência deve ser compreensível e auditável

- Leia e aplique as skills locais **ux-audit** e **linguagem-simples**. Siga as referências e os critérios que elas indicarem. Registre os caminhos encontrados e evidências da revisão. Se faltarem, avance nas partes independentes e peça só o caminho necessário. Não declare uma auditoria que não realizou.
- Aplique as dez heurísticas de Nielsen nos dois fluxos. Revise estados vazios, carregamento, erro, conflito, sucesso e recuperação. Veja tests/README.md.
- Escreva em português do Brasil. Prefira verbos concretos. Diga o que aconteceu, o que foi preservado e o que a pessoa pode fazer agora. Deixe o detalhe técnico disponível sob demanda.

### III. Todo arquivo do jogo é protegido

- **Instalar** só cria um novo ZIP fora da pasta do jogo. Nunca extraia, substitua ou edite arquivos diretamente no jogo nesse fluxo. Preserve os ZIPs originais.
- **Desinstalar** só pode retirar um arquivo de mod comprovado. Exija, ao mesmo tempo, caminho relativo normalizado idêntico ao do item do ZIP após mapear a raiz válida do pacote, tamanho igual e conteúdo idêntico verificado por SHA-256 no ZIP e no disco. Um nome, data, tamanho isolado ou registro histórico não autoriza remoção.
- Mesmo uma cópia idêntica fica protegida se for um arquivo original do jogo, estiver em uso por outro mod mantido ou tiver origem incerta. Proteja executáveis e recursos oficiais, configurações originais, saves e arquivos gerados sem correspondência. Não remova pastas, não faça limpeza recursiva e não use curingas para excluir.
- Uma escolha do usuário nunca libera uma operação que viole essas regras. Aplique-as na camada que acessa o disco, inclusive se a interface pedir outra coisa. Testes e demonstrações usam apenas pastas temporárias e arquivos fictícios.

### IV. O estado vem do disco

- Separe **pacote gerado**, **arquivos encontrados** e **instalação confirmada**. Só marque como instalado depois de conferir todos os arquivos aplicáveis no destino. O histórico deve sobreviver a reinícios, mudanças manuais e atualizações.
- Processe os arquivos localmente. Preserve pacotes, caminhos, hashes, logs e inventários no computador. Na leitura dos ZIPs, consulte automaticamente o Nexus Mods apenas pelos IDs públicos do jogo e do mod. Use a estrutura reconhecida ou o ID do download com título compatível. Salve as associações e os requisitos localmente por SHA-256, fora do jogo e dos downloads. Reutilize as associações entre sessões e permita corrigi-las. Peça a URL somente quando não identificar o mod. Diferencie indisponibilidade da API de identificação ausente. Preserve as verificações locais mesmo se a consulta falhar. Nunca execute conteúdo de um ZIP. Não exija execução como administrador.


### V. Dependências e operações recuperáveis

Na aba Instalar, ao alterar a seleção e imediatamente antes de gerar o ZIP, verifique as dependências obrigatórias declaradas de cada mod selecionado, inclusive as dependências indiretas. Só considere um requisito atendido se a dependência estiver comprovadamente instalada no disco ou incluída no mesmo pacote, em versão compatível quando exigida. Bloqueie a geração do ZIP enquanto houver requisito obrigatório ausente, incompatível ou sem confirmação. Mostre no cartão do mod qual dependência está pendente, a versão exigida, a evidência e como resolver. Permita selecionar uma dependência disponível entre os ZIPs locais. Não bloqueie por requisitos opcionais ou suposições. Quando faltarem dados sobre os requisitos de um mod, sinalize que a checagem está incompleta. Teste esses cenários e confirme que remover uma dependência da seleção volta a bloquear o pacote se ela não estiver instalada.

Mantenha Instalar e Desinstalar em abas separadas. Bloqueie a retirada que quebre uma dependência obrigatória conhecida. Use o mesmo plano na prévia e na execução. Exija confirmação, revalide cada arquivo e seus proprietários, verifique a cópia recuperável fora do jogo antes da retirada e permita desfazer sem sobrescrever. Interrompa se algo mudar e informe resultados parciais.
### VI. Regras para o mecanismo de arquivos

### Base de compatibilidade

Considere ACU, ArchiveXL, CET, Codeware, Cyberware-EX, Equipment-EX, RED4ext, redscript e TweakXL a base de compatibilidade do projeto. Cubra os layouts conhecidos com testes de regressão em instalações fictícias. Isso não torna todos os nove obrigatórios para todo usuário. Aplique as mesmas verificações de conteúdo, destino, conflitos e dependências a todos os pacotes, independentemente do nome.

### Proteção e conflitos

- Mantenha um inventário de caminhos oficiais por versão e DLC a partir de uma referência confiável quando disponível. Proteja também os destinos oficiais conhecidos em todas as versões. Não considere uma instalação já modificada como referência limpa. Para destinos em áreas mistas, exija evidência de que o caminho pertence a um mod. Se houver dúvida, preserve o arquivo e explique. Documente a cobertura implementada.
- Use um único plano de operações tanto na prévia quanto na execução. Valide a raiz real, os segmentos e o destino antes de qualquer operação. Rejeite caminhos absolutos, travessia para fora da raiz, caminhos de rede dentro do ZIP, nomes reservados, fluxos alternativos, links, junções e equivalências ambíguas no Windows. Não siga links na árvore do jogo.
- Limite número de entradas, tamanho descompactado e expansão. Leia em fluxo e permita cancelamento. Não carregue o jogo inteiro em memória. Isole ZIPs inválidos, criptografados ou sem suporte e explique a correção.
- Comparações de caminho seguem as regras do Windows, inclusive diferenças de caixa e de separador. Não use apenas a extensão ou a presença de uma pasta para autorizar uma alteração. Para novos complementos de dados, prefira regras por estrutura, com evidência da entrada principal no mesmo pacote e na mesma pasta de mod. Mantenha regras específicas para binários nativos e áreas protegidas.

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

Armazene os dados do app fora do jogo e dos downloads. Documente no README a criação de pastas e arquivos persistentes fora do projeto, sua finalidade e como remover as preferências. Guarde os últimos caminhos válidos por usuário. Ao iniciar, releia as pastas sem restaurar seleções ou executar operações de instalação. Preserve as associações do Nexus quando a pessoa esquecer as pastas. Separe instalações por raiz. Registre pacotes, entradas, proprietários, pacotes gerados, verificações e operações de retirada ou recuperação. Grave um diário antes de alterar o disco para retomar operações interrompidas. Se o banco faltar, reconstrua o que for comprovável pelos ZIPs e pelo disco. Nunca use uma seleção antiga para agir em outra instalação.
