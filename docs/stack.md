# Decisões de stack

Resolva os caminhos a partir da raiz do projeto. Para cada nova escolha registre o uso, o que já existe em assets e o motivo de compartilhar ou manter local.

| Item | Decisão e motivo |
|---|---|
| Git e PowerShell 7.2+ | Usar as ferramentas instaladas para versionamento e manutenção, sem distribuir binários. |
| sync-rules.ps1 | Reutilizar a fonte de ../../../maintenance. A cópia local determina o destino pelo diretório pai. A adaptação local guarda a cópia anterior em maintenance/backups/. Preserve essa diferença ao atualizar. |
| harness/check.ps1 | Local por validar o contrato deste projeto. Reavaliar o validador como asset se outros projetos adotarem o formato. |
| coss ui | Reutilizar ../../../assets/shared/design-systems/coss-ui/coss-ui-main.zip. Consultar apps/ui e packages/ui. |
| Revisão de UX e texto | Usar ~/.codex/skills/ux-audit/SKILL.md e ../../../assets/published/skills/linguagem-simples/SKILL.md. Revisão inicial em docs/ux.md. |

## Stack escolhida para Windows

- Núcleo e terminal em Python 3.13.17 de ../../../assets/shared/python/3.13. A biblioteca padrão fornece argparse, zipfile, hashlib, tempfile e unittest. Reuso imediato sem instalar outro runtime. SQLite 3.50.4 pelo módulo sqlite3 para os caminhos das pastas, as associações e os requisitos do Nexus. O banco fica nos dados locais do usuário. Histórico de instalação e diário continuam pendentes.
- Interface implementada em React, TypeScript e coss ui. Node 24.22.3 e TypeScript 5.9.3 estão em ../../../assets/shared/nodejs/24. O catálogo local inclui packages/ui/src/components/card.tsx. Fixar versões das dependências React no projeto ao iniciar a interface. Avaliar o empacotamento Windows nessa etapa. Rust e Tauri exigiriam outra cadeia de compilação, sem benefício demonstrado para esta primeira entrega.
- Não adotar Quiver.js, em espera no catálogo de candidatos. Java, Gradle e Android SDK não são necessários para o alvo Windows. Fontes e motion ficam para a revisão do design.
- Candidatos a compartilhar após validação em outro app: leitor ZIP com limites, validação de caminhos Windows e fixtures de ZIP. Separar deles as políticas específicas de destinos do Cyberpunk, dependências e catálogo, que ficam locais. Um kit de build da coss ui pode ser compartilhado se houver mais consumidores com versões compatíveis. Manter lockfiles, banco e dados de usuário por projeto.
- Interface local via servidor Python restrito a loopback, React 19, Vite 7 e Tailwind 4. Base UI, lucide-react, clsx, class-variance-authority e tailwind-merge atendem os imports dos componentes locais. npm do Node compartilhado instala dependências isoladas com lockfile. Playwright para testes no Edge instalado. Kit de importação da coss ui candidato a compartilhamento após segunda integração.
- Consulta ao Nexus por http.client e json da biblioteca padrão. O adaptador de requisitos e IDs é local por depender das regras do Cyberpunk 2077. A inicialização sem console usa o pythonw.exe do Python compartilhado.
