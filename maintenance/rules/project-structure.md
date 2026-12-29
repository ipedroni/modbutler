# Mod Butler

Leia CONSTITUTION.md antes de alterar o projeto. Preserve a estrutura constitucional. Os arquivos CP77-* de docs/history/ são backups históricos, sem instruções ativas. Edite regras em maintenance/rules e siga README.md para publicar. Execute pwsh -File ./harness/check.ps1 após mudanças e informe os limites da verificação.

Ao preparar uma versão, siga a seção de versionamento da CONSTITUTION.md. Acrescente a entrada no topo do CHANGELOG.md, reconstrua a interface e confira o cabeçalho e o título da janela com tests/ui.mjs.

Antes de criar ou gerar arquivos, confira a lista de caminhos da constituição. Reserve a raiz para os itens autorizados. Mantenha o núcleo Python em src/, o frontend e seus comandos npm em src/frontend/, as verificações e os scripts de inicialização em harness/, os testes e seus resultados em tests/, a documentação em docs/ e as regras e seus backups em maintenance/. Para admitir um novo item na raiz, justifique a mudança na constituição e teste o harness. Nunca descarte arquivos inesperados automaticamente.

Mantenha os arquivos de controle no projeto, fora de pastas protegidas. Após mudanças nas regras ou no harness, valide o acesso local com pwsh -File ./harness/check.ps1 -CheckWrite. Preserve a publicação do AGENTS.md pelo sincronizador.
