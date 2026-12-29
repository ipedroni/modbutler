# Mod Butler

[Histórico de versões](CHANGELOG.md)

## Baixar para Windows x64

1. Abra [Releases](https://github.com/ipedroni/modbutler/releases) e baixe o arquivo com final `windows-x64.zip` em **Assets**. Os links **Source code** são para desenvolvimento.
2. Use **Extrair tudo** no Windows. Mantenha a pasta `app` ao lado de `Mod Butler.exe`.
3. Abra **Mod Butler.exe**. A interface abre no navegador. Use **Encerrar** para desligar o servidor local.

O pacote inclui o runtime e a interface compilada. Dispensa instalação de Python e Node.js. O executável não tem assinatura digital. Confira a origem e o SHA-256 publicado no lançamento. A desinstalação é experimental. Teste em uma cópia do jogo.

## Executar pelo código-fonte

Consulte a [constituição](CONSTITUTION.md). Para gerar o ZIP de distribuição no Windows x64, execute `pwsh -File ./harness/iniciar.ps1 -BuildOnly` e depois `../../../assets/shared/python/3.13/python.exe -I -B harness/portable.py`. O empacotador usa o compilador do .NET Framework 4 do Windows e grava o ZIP em `tests/results`. Para testar a inicialização sem abrir o navegador, execute `& '.\Mod Butler.exe' --check` na pasta extraída e confira o código de saída.

Este repositório contém o código do aplicativo. O inicializador depende da área de ferramentas compartilhadas em `../../../assets`, com Python 3.13, Node.js 24 e a cópia verificada da coss ui. Esses recursos não são enviados com o projeto. Consulte [a documentação da stack](docs/stack.md) antes de executar um clone em outro computador.

Para criar o atalho com ícone na Área de Trabalho do Windows, rode `pwsh -File ./harness/atalho.ps1` na pasta do projeto. O atalho aponta para `modbutler.cmd` e usa `src/frontend/public/modbutler.ico`. O ícone reproduz o símbolo Layers da biblioteca Lucide, com licença em `src/frontend/public/lucide-LICENSE.txt`.

Use o interruptor na barra superior para alternar entre os temas claro e escuro. A primeira abertura usa o tema claro. A escolha fica salva no computador, mesmo ao esquecer as pastas.

Dê dois cliques em **modbutler.cmd**. O navegador abre automaticamente. O terminal fecha automaticamente. Clique em **Encerrar** no cabeçalho para desligar o servidor. Se você fechar a aba, o servidor encerra após dez minutos sem sinal da interface. Para reconstruir após alterações, use `pwsh -File ./harness/iniciar.ps1 -Build`. A primeira compilação instala dependências do npm se necessário e importa a cópia local da coss ui pelo hash definido em harness/coss.py.

1. Escolha a pasta dos ZIPs e a raiz do jogo fictício ou cole os caminhos e clique em **Ler ZIPs**.
2. Selecione os mods. Abra os detalhes para consultar os arquivos por pasta. Confira as dependências e os avisos.
3. Clique em **Gerar ZIP**. Se faltarem dependências, inclua os pacotes compatíveis ou escolha **Gerar ZIP mesmo assim**. Os mods podem não funcionar sem elas. Para resolver conflitos, abra **Ver conflito** e desmarque um dos mods indicados. O pacote é criado junto aos ZIPs de origem. Extraia manualmente apenas no jogo fictício e preserve arquivos existentes.
4. Clique em **Verificar novamente** e consulte **Desinstalar** para conferir os arquivos encontrados.

O aplicativo procura ZIPs também nas subpastas, sem seguir links ou junções. Busque pelo nome da subpasta ou pelo caminho relativo, como `Extras/UI`. Os cartões mostram só o nome do mod. Dois ZIPs de mesmo nome em pastas diferentes aparecem separadamente. Passe o mouse sobre o nome para conferir o caminho relativo. Deixe cada manifesto JSON ao lado do respectivo ZIP. O prefixo `mod-butler-` fica reservado aos pacotes gerados.

### Verificação de dependências e destinos

Uma resposta completa do Nexus permite conferir as dependências mesmo sem manifesto local. Se o Nexus devolver uma lista incompleta, ficar indisponível ou incluir notas que exigem interpretação, o cartão informa a limitação. Isso diz respeito aos requisitos do mod. A integridade do ZIP é conferida separadamente.

O [pacote do Input Loader](https://github.com/jackhumbert/cyberpunk2077-input-loader/blob/main/CMakeLists.txt) inclui dois XMLs de cache e um INI. Esses destinos são aceitos em conjunto com o plugin RED4ext correspondente. Outros arquivos nas pastas de cache e configuração continuam sujeitos às regras de destino. A desinstalação preserva os arquivos dessas áreas mistas.

## Desinstalar e desfazer no Windows

1. Feche o jogo e mantenha os ZIPs de todos os mods na biblioteca. Escolha **Desinstalar**, marque os mods e clique em **Revisar retirada**.
2. Confira a pasta do jogo, os arquivos que saem e os que ficam. Se outro mod precisar de uma dependência selecionada, mantenha a dependência ou selecione também o mod que precisa dela. **Cancelar** fecha a prévia sem mudar o jogo.
3. Clique em **Confirmar retirada** para criar e verificar as cópias antes de retirar os arquivos. Se a operação parar, confira a contagem e use **Desfazer retirada**. A recuperação funciona também após reabrir o aplicativo e começa pela operação mais recente da mesma instalação. Ela não substitui arquivos existentes. Se houver conteúdo diferente, a restauração para e indica o caminho.

O Mod Butler compara os caminhos e o conteúdo dos ZIPs aceitos com o disco. Consulta também os proprietários verificados no histórico, inclusive quando o ZIP saiu da biblioteca. Se um caminho ainda pertence a outro pacote, o arquivo fica. Se todos os donos saírem juntos, o arquivo idêntico sai uma única vez. A prévia preserva arquivos alterados ou de origem incerta. Nenhuma pasta é apagada.

Esta primeira versão só retira arquivos reconhecidos em `archive/pc/mod/`, `r6/scripts/`, `r6/tweaks/`, `r6/input/`, `red4ext/plugins/` e `bin/x64/plugins/cyber_engine_tweaks/mods/`. Componentes em outras áreas, como os carregadores em `bin/x64/` e os arquivos de `engine/`, permanecem no disco. A retirada pode ser parcial. Mods ausentes tanto da biblioteca quanto do histórico podem compartilhar arquivos sem que o aplicativo consiga identificá-los.

Para testar o fluxo após o build, rode `../../../assets/shared/nodejs/24/node.exe tests/ui.mjs` com o Microsoft Edge instalado.

## Dados locais no Windows

Na primeira leitura válida de ZIPs pela interface, o Mod Butler cria a pasta `%LOCALAPPDATA%\Mod Butler` e o banco `nexus.sqlite3` se ainda não existirem. Para abrir a pasta no Explorador de Arquivos, pressione **Win + R**, cole `%LOCALAPPDATA%\Mod Butler` e pressione **Enter**. O Windows mantém esses dados separados por usuário.

| Tabela | Conteúdo |
|---|---|
| folders | Últimos caminhos válidos dos ZIPs e do jogo. A pasta do jogo pode ficar em branco. |
| appearance | Último tema escolhido na barra superior. |
| verified_files | Instalação, hash do pacote, ID do mod, caminhos, tamanhos e SHA-256 verificados. Os registros são independentes das preferências de pastas. |
| associations | Associações por SHA-256, dados públicos do Nexus, requisitos e horário da consulta. |
| inventory | Pacotes verificados, requisitos e estado de retirada por instalação. |
| removals | Diário de cada retirada, plano confirmado e progresso da recuperação. |

Ao confirmar uma retirada, o aplicativo cria `%LOCALAPPDATA%\Mod Butler\backups`. Reserve espaço para uma cópia dos arquivos. As cópias persistem depois da restauração. Preserve essa pasta e o banco para manter a recuperação disponível.

A cada abertura, a interface recupera os caminhos e lê os arquivos novamente. A seleção começa vazia. Nenhum ZIP é gerado automaticamente. Se uma unidade estiver desconectada, reconecte-a e clique em **Verificar novamente**. Sem acesso ao jogo, você ainda pode consultar os ZIPs.

Para trocar as pastas, escolha novos caminhos e faça a leitura. Para remover os caminhos salvos sem perder os dados do Nexus, clique em **Esquecer pastas**. A opção não altera as pastas nem os arquivos do jogo. O banco permanece no computador mesmo se você mover o projeto.

## Organização e validação

A [constituição](CONSTITUTION.md) define os itens permitidos na raiz. O código Python fica em `src/`. A entrada HTML, o código React, as configurações e os arquivos gerados pelo frontend ficam em `src/frontend/`. Use `pwsh -File ./harness/iniciar.ps1 -BuildOnly` para reconstruir sem abrir o aplicativo. Evite rodar npm diretamente na raiz.

Execute `pwsh -File ./harness/check.ps1` para conferir a estrutura e `../../../assets/shared/python/3.13/python.exe -I -B tests/test_structure.py` para simular arquivos fora do lugar. As capturas do Edge ficam em `tests/results/`. Os backups históricos ficam em `docs/history/`.

## Manutenção local

Para testar o acesso de edição no ambiente atual, use `pwsh -File ./harness/check.ps1 -CheckWrite`. O teste abre os arquivos existentes para escrita sem gravar conteúdo. Inclui AGENTS.md, constituição, regras, plano, scripts do harness, sincronizador, histórico, README e inicializador. As permissões de escrita do Git são independentes. Mantenha as fontes no projeto, fora das pastas protegidas .git e .codex.

Use PowerShell 7.2 ou superior na raiz. Edite maintenance/rules/<id>.md e cadastre o mesmo ID em maintenance/plan.json com global false e project true. Revise a prévia do primeiro comando antes de aplicar o segundo. O terceiro verifica a base.

```powershell
./maintenance/sync-rules.ps1 -Target project
./maintenance/sync-rules.ps1 -Target project -Apply
./harness/check.ps1
```

Não edite AGENTS.md diretamente. Consulte [decisões da stack](docs/stack.md) e [aceite](tests/README.md). O harness verifica a estrutura e as regras publicadas. A suíte do núcleo é executada separadamente.


## Executar no PowerShell

Na raiz do projeto, rode a suíte. Ela cria uma instalação temporária, gera ZIPs fictícios e executa o terminal.

```powershell
$python = Resolve-Path ../../../assets/shared/python/3.13/python.exe
& $python -I -B tests/test_butler.py -v
& $python -I -B src/butler.py --help
```

Para experimentar com suas próprias pastas de teste, use uma raiz fictícia com um arquivo vazio em bin/x64/Cyberpunk2077.exe e uma pasta separada de ZIPs. Substitua os caminhos abaixo. O primeiro comando lista o catálogo e os hashes. O segundo mostra a seleção. O último cria o ZIP sem extrair arquivos. A pasta de saída deve existir e aceitar links físicos.

```powershell
& $python -I -B src/butler.py .\Zips .\Jogo
& $python -I -B src/butler.py .\Zips .\Jogo --mods A B
& $python -I -B src/butler.py .\Zips .\Jogo --mods A B --saida .\mod-butler-01.zip
```

### Dependências

Para A.zip, coloque A.json ao lado dele. Este é um formato local experimental. Calcule o SHA-256 no PowerShell com `(Get-FileHash -Algorithm SHA256 -LiteralPath .\A.zip).Hash.ToLowerInvariant()` e transcreva os requisitos de uma fonte confiável. Use o nome exato do ZIP sem extensão como identificador. Neste exemplo, A exige B na versão 1.0. B.json precisa declarar essa versão. O valor "*" aceita qualquer versão.

```json
{
  "sha256": "substitua pelo hash do ZIP",
  "version": "2.0",
  "requires": {"B": "1.0"},
  "optional": {"Extra": "*"}
}
```

Use "requires": {} somente se confirmou que não há requisitos obrigatórios. Sem declaração, o terminal avisa que a verificação está incompleta e permite gerar o ZIP. Não há descoberta automática de requisitos nem autenticação do autor do manifesto. Mantenha o ZIP de uma dependência instalada no catálogo para que o programa possa conferir os arquivos.

### Conferir no Nexus Mods

Ao ler a pasta, a interface identifica ferramentas conhecidas e procura o ID do Nexus no nome de cada ZIP compatível. Para IDs extraídos do nome, o título da página deve ser compatível. Só os IDs públicos do jogo e do mod seguem para a [API oficial](https://graphql.nexusmods.com/). Não há busca remota por nome de arquivo. O serviço pode registrar o IP da conexão.

Se o cartão mostrar **Mod não identificado**, cole a página do mod de Cyberpunk 2077 e clique em **Salvar URL**. Se a página estiver errada, abra o painel Nexus do cartão e use **Trocar página do Nexus**. Cole o link correto e clique em **Salvar URL** para atualizar os requisitos associados ao ZIP. Isso não altera o conteúdo do arquivo. Confira o título na página. A versão indicada pelo Nexus pode diferir da versão do ZIP.

O banco local `%LOCALAPPDATA%\Mod Butler\nexus.sqlite3` guarda o SHA-256, os dados públicos da página, os requisitos e a hora da consulta. A associação acompanha arquivos idênticos mesmo com outro nome. Após 24 horas a próxima leitura tenta atualizar os requisitos. Se o Nexus falhar, o programa conserva o último resultado válido e sinaliza a falha. Use **Verificar novamente** para repetir a leitura. Sem resultado salvo, apenas as verificações locais continuam.

O aplicativo aplica requisitos internos sem ressalvas do modelo de requisitos legado. Itens com notas do autor, requisitos externos, DLCs e listas migradas são para revisão manual. A página do mod pode abranger várias versões ou arquivos diferentes. Confirme se os requisitos se aplicam ao seu download. O terminal de linha de comando mantém apenas a análise local.

### CET, RED4ext e redscript

Mantenha os ZIPs das ferramentas junto aos mods. A biblioteca identifica os conjuntos mínimos abaixo independentemente do nome do ZIP. Se a ferramenta já estiver instalada, o aplicativo confere todos os arquivos do ZIP no disco. Sem esse ZIP não há comprovação. Os cartões mostram a dependência detectada e permitem selecionar o pacote correspondente.

| Ferramenta | Arquivos exigidos no mesmo ZIP | Quando o núcleo exige a ferramenta |
|---|---|---|
| CET | bin/x64/global.ini, bin/x64/version.dll e bin/x64/plugins/cyber_engine_tweaks.asi | init.lua na raiz de um mod do CET |
| RED4ext | bin/x64/winmm.dll e red4ext/RED4ext.dll | DLL de plugin aceita em red4ext/plugins/ |
| redscript | engine/tools/scc.exe e engine/config/base/scripts.ini | Arquivos .reds em r6/scripts/ |

O manifesto também aceita CET, Cyber Engine Tweaks, RED4ext e redscript como identificadores. Uma versão exata precisa constar no manifesto vinculado ao ZIP da ferramenta. As regras estruturais se somam aos requisitos declarados. Outras dependências podem exigir um manifesto. O aplicativo aceita apenas caminhos auxiliares previstos e bloqueia o pacote inteiro se houver entradas incompatíveis. Verifique a procedência dos binários antes de qualquer extração.

### Atualizar um mod

Na interface, verifique a instalação com o ZIP da versão atual disponível antes de descartá-lo. Se já trocou o ZIP sem verificar a versão antiga, coloque o pacote antigo ao lado do novo e clique em **Verificar novamente**. Selecione apenas a versão desejada.

Para um arquivo diferente, a interface compara o conteúdo no disco com o histórico daquela instalação. Exige o mesmo caminho, tamanho e SHA-256 da versão verificada e um único proprietário identificado pelo mesmo ID do mod. A ferramenta não determina qual versão é mais recente. A prévia lista os arquivos que mudam e a geração não escreve no jogo. Confira as versões e faça backup antes de substituir manualmente apenas os itens listados. Arquivos antigos ausentes no novo ZIP permanecem no disco. Depois da extração, verifique novamente.

O terminal sem interface não consulta o histórico e continua bloqueando arquivos diferentes. Arquivos modificados sem comprovação, compartilhados ou de origem incerta permanecem protegidos.

### Cartões dos mods

Use a caixa de seleção ao lado do nome. Abra **Ver pendências** para escolher dependências disponíveis. **Detalhes** mostra os requisitos e os arquivos. Na aba Instalar, o painel Nexus aparece primeiro e permite informar ou corrigir a URL. Feche com **Esc** para voltar à grade.

### Como acompanhar a leitura

A primeira barra conta os ZIPs examinados, inclusive os rejeitados. A segunda conta os mods aceitos e mostra a origem da verificação. O percentual de cada etapa mede itens concluídos. Um arquivo grande pode demorar mais que os demais. A segunda etapa também inclui a análise local de mods sem ID do Nexus.

### Estrutura de plugins

Em plugins RED4ext reconhecidos, a DLL do próprio plugin permite incluir arquivos de Bundle (.archive e .xl), Scripts (.reds) e Data (.dat) no mesmo ZIP. Os scripts .reds exigem redscript. O pacote do compilador também aceita r6/config/cybercmd/scc.toml quando contém engine/tools/scc.exe e engine/config/base/scripts.ini.

### Arquivos auxiliares

O leitor identifica as pastas de mods pelo conteúdo do mesmo ZIP, antes de conferir os complementos. A ordem das entradas não importa. Dentro de uma pasta identificada, aceita documentos, licenças, configurações, traduções, presets, imagens e fontes nos formatos definidos em DATA_TYPES e LICENSE em src/butler.py. Uma pasta não autoriza complementos em outra.

Quando o arquivo principal está diretamente em `archive/pc/mod`, `r6/scripts`, `r6/tweaks` ou `r6/input`, o leitor usa o nome sem a última extensão para reconhecer dados auxiliares. Por exemplo, `archive/pc/mod/Nimbus.archive` permite `archive/pc/mod/Nimbus.json` e `archive/pc/mod/Nimbus/strings/pt.csv` no mesmo ZIP. Não permite `Outro.json`, programas nem arquivos em `r6/config`. O reconhecimento identifica uma relação estrutural, sem autenticar o autor ou o conteúdo.

| Pasta de um mod | Evidência esperada |
|---|---|
| Pasta individual em cyber_engine_tweaks/mods | init.lua na raiz do mod |
| Pasta individual em r6/scripts | Script .reds |
| Pasta individual em r6/tweaks | Arquivo .yaml, .yml ou .tweak |
| Pasta individual em red4ext/plugins | Plugin nativo já suportado |

O reconhecimento estrutural permite incluir plugins novos no ZIP. Não comprova a origem nem a segurança de uma DLL. DLLs adicionais fora do padrão, executáveis desconhecidos e destinos fora das áreas previstas continuam bloqueados. A conferência não autentica os arquivos nem substitui uma análise de segurança.

### Limites desta versão


| Pasta no ZIP | Extensões aceitas |
|---|---|
| archive/pc/mod/ | .archive e .xl, inclusive .archive.xl |
| r6/scripts/ e subpastas | .reds |
| r6/tweaks/ e subpastas | .yaml, .yml e .tweak |
| r6/input/ | .xml |
| r6/config/redsUserHints/ | .toml |
| bin/x64/plugins/cyber_engine_tweaks/mods/Nome/character-presets/ e subpastas | .acu.preset |
| red4ext/plugins/Nome/ | Nome.dll ou Nome_rs.dll diretamente na pasta do plugin, com os complementos previstos |
| bin/x64/plugins/cyber_engine_tweaks/mods/Nome/ e subpastas | .lua e .json |

Aceita pacotes mistos e remove os níveis externos comuns a todos os arquivos até encontrar uma raiz do jogo. Por exemplo, `Release/Cyberpunk 2077/r6/input/teclas.xml` vira `r6/input/teclas.xml`. O leitor não combina variantes em ramos separados. Um arquivo incompatível impede a inclusão do pacote inteiro. Não execute scripts de origem desconhecida. O programa não executa os scripts nem confirma que o jogo os carregou. A validação de caminhos não detecta todas as variantes opcionais. Confira o conteúdo antes da extração.

O limite é de 4.096 entradas, 2 GiB descompactados e expansão de até 200 vezes por arquivo. O prefixo mod-butler- é reservado para saídas. São aceitos os arquivos de licença previstos nas pastas de scripts e plugins, acu_rs.dll na pasta do ACU e scc_lib.dll no pacote do redscript. Arquivos .toml em r6/config/redsUserHints/ podem ter zero bytes. Arquivos .xl podem ser vazios e têm uma tolerância acumulada de 16 MiB acima da razão de compressão por ZIP. Arquivos isolados das três ferramentas ficam fora da seleção. O aplicativo não autentica plugins nativos. Confira a origem antes de extrair. A desinstalação é experimental. Ainda não há um inventário completo dos arquivos oficiais por versão e DLC nem garantia contra todas as alterações simultâneas. Teste em uma instalação fictícia.
