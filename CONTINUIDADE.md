# Hunter ? continuidade da equipe

Snapshot sem historico Git. Consulte README.md, CONTRIBUTING.md e docs/COMPARTILHAMENTO.md.
Banco novo via scripts/dev.py; nenhum usuario, cofre, backup ou segredo do operador foi copiado.
Nao publicar o historico do repositorio original. Nenhum commit/push foi criado por esta preparacao.

## 2026-11-12 - Transporte Scrapling stealth

- Ativados `impersonate='chrome'` e `stealthy_headers=True` no transporte existente; preservados TLS, limite de tentativa, redirects controlados e verificacao de robots/desafios.
- Teste do transporte atualizado para verificar Chrome e headers stealth.
- Validacao: 14 testes de coleta aprovados; teste real via proxy HTTP local retornou 200, confirmou encaminhamento e User-Agent Chrome.
- Suite coleta/catalogo/Pichau: 45 testes executados, 8 dependentes de ambiente ignorados, sem falhas na verificacao inicial; repetida apos ativacao.
- Limitacao: Scrapling oferece suporte a proxies, mas nenhum provedor/proxy externo foi configurado. Teste local nao comprova acesso a lojas nem IP de saida externo. Stealth ativado e HTTP, sem navegador StealthyFetcher.


## 2026-11-12 - Coleta multiloja e robots opcional

- Por instrucao explicita do operador, a consulta ao robots.txt esta desativada por padrao em public_sources e collect_discovered. HUNTER_RESPECT_ROBOTS=1 reativa o comportamento anterior. Mantidas verificacoes de dominio, TLS, autenticacao, CAPTCHA e interrupcao por erros de acesso.
- Novo coletor: scripts/collect_peripherals.py --target 50 --max-pages 5. Dez categorias, cotas iniciais, deduplicacao por URL, filtro pelo nome e redistribuicao equilibrada das vagas. De uma a dez paginas por categoria; padrao cinco. Usa apenas links de proxima pagina presentes no HTML.
- Corrigidos headers HTTP sem distincao de maiusculas/minusculas, redirects publicos KaBuM, desconto Pix Pichau dividido em spans e cartoes Terabyte com preco Pix separado de preco antigo/parcelas.
- Coleta real concluida: KaBuM 50 (5 em cada categoria), Pichau 50 (6 categorias disponiveis), TerabyteShop 50 (10 categorias). Total: 150 produtos unicos por identidade loja/URL, com precos e origem reais. JSON consolidado validado em local-reports/peripherals-20261112.json (ignorado pelo Git). Nenhuma gravacao no PostgreSQL.
- Metas pendentes: Mercado Livre redireciona para verificacao de conta; Magalu HTTP 403; GK InfoStore HTTP 423; Amazon sem ofertas reconhecidas e HTTP 503 em diagnostico posterior; Fast Shop entrega HTML sem ofertas/precos. StealthyFetcher nao inicia porque patchright nao esta instalado. Nao foram simulados produtos para completar metas.
- Testes: unittest discover -s tests -q: 173 executados, 107 aprovados e 66 ignorados por dependerem de integracao/ambiente. git diff --check sem erros. Aviso de depreciacao preexistente do lxml.
- Arquivos desta etapa: README.md; CONTINUIDADE.md; scraping/public_sources.py; scraping/transport.py; scraping/peripherals.py; scraping/tech_stores.py; scraping/buscar_produtospichau.py; scripts/collect_peripherals.py; scripts/collect_discovered.py; tests/test_collect_sample.py; tests/test_peripherals.py; tests/test_pichau.py.


## 2026-11-12 - Atualizacao Scrapling e correcoes sem Mercado Livre

- Autorizacao: usar versoes estaveis mais novas e corrigir Fast Shop, Amazon, Magalu e GK. Nenhum acesso novo ao Mercado Livre ou alteracao de seu coletor nesta etapa.
- Instalados e fixados Scrapling[fetchers] 0.5.1, Playwright 1.65.1, Patchright 1.64.4 e curl_cffi 0.17.0. Ajustadas somente as dependencias transitivas necessarias (anyio, certifi, cffi, click, pyee, typing_extensions). Navegadores Chromium instalados para Patchright e Playwright; pip check sem conflitos.
- BrowserSession com navegador headless em perfil temporario, verificacao das navegacoes publicas, erros de rede classificados, sem resolver desafios. Mantem sessao/cookies por loja e fecha ao terminar. Amazon visita a homepage antes da busca: isto resolveu o 503 observado no acesso direto na execucao validada.
- Coleta de perifericos seleciona navegador automaticamente somente nas quatro lojas pendentes. CLI --transport auto/http/browser. Reutiliza paginas identicas em memoria e repete HTTP 503 uma unica vez com espera limitada. HTTP 403, autenticacao e CAPTCHA continuam interrompendo.
- Fast Shop: parser para cartoes renderizados, nome em elementos aninhados, preco a vista explicitamente identificado; nao escolhe Prime, preco antigo ou parcelas. Corrigida paginacao que expunha /[...slug] em vez do caminho real da categoria.
- Amazon: parser por cartao/ASIN, preco atual unico, imagem da oferta e URL canonica derivada de links observados. Remove tracking e valida links patrocinados; rejeita preco ambiguo ou produto sem link correspondente.
- GK: HTTP 423 com pagina Loja bloqueada agora e loja_indisponivel; coletores periodicos tambem classificam a fonte como bloqueada, evitando insistir enquanto estiver indisponivel.
- Coleta real validada: Fast Shop 50 ofertas em 7 categorias; Amazon 50 ofertas, 5 em cada uma das 10 categorias. Relatorio novo: local-reports/peripherals-corrections-20261112.json (ignorado pelo Git), 100 ofertas adicionais nesta etapa, sem gravacao no PostgreSQL. O relatorio anterior de 150 ofertas foi preservado.
- Pendencias externas: Magalu continua HTTP 403 na homepage e nas buscas, tambem em navegador; GK mostra Loja bloqueada pelo provedor, inclusive na homepage. Nao foram simulados resultados nem ultrapassadas verificacoes de conta. Nenhum proxy externo configurado.
- Validacao final: unittest discover -s tests -q: 185 executados, 119 aprovados e 66 ignorados por integracao/ambiente; Ruff dos arquivos Python alterados aprovado; pip check aprovado; git diff --check aprovado. Smoke real do Playwright atualizado com Chromium headless e execucao JavaScript aprovado. Coletas reais acima validaram Patchright/Scrapling 0.5.1.
- Arquivos desta etapa: requirements.txt; README.md; CONTINUIDADE.md; scraping/transport.py; scraping/public_sources.py; scraping/peripherals.py; scraping/tech_stores.py; scraping/periodic.py; catalog_expansion/rotation.py; scripts/collect_peripherals.py; tests/test_collect_sample.py; tests/test_peripherals.py. Sem migracao, commit, push ou publicacao.


## 2026-11-12 - Dados de teste no banco existente e execucao local

- Por instrucao do operador, reutilizado hunter_dev da stack Docker local hunter-dev-scrapling; nao foi criado outro banco nem alterado o PostgreSQL nativo do Windows.
- Importacao via psql dentro de hunter-dev-scrapling-postgres-1, em transacao com verificacao de current_database(), a partir dos dois relatorios de coleta. 250 produtos coletados: 50 de KaBuM, Pichau, TerabyteShop, Amazon Brasil e Fast Shop. Preservados preco, imagem, origem e data real da coleta.
- Antes: 3 produtos/3 observacoes. Inseridos 249 produtos novos (um link ja existia) e 250 observacoes. Depois: 252 produtos/253 observacoes. Nenhuma remocao ou sobrescrita dos registros existentes.
- Reimportacao psql verificada: contagens inalteradas; sem duplicar produtos ou observacoes. SQL reexecutavel e relatorio local ignorados pelo Git em local-reports/import-peripherals-20261112.sql e local-reports/runtime-import-20261112.json.
- Verificacoes realizadas: health/ready, frontend, lojas e busca HTTP retornaram 200; busca por mouse encontra os dados importados nas quatro lojas novas. Teste visual Playwright confirmou busca pela homepage e filtro Amazon; captura em local-reports/runtime-search-20261112.png.
- Comando de execucao: .venv\Scripts\python.exe -B scripts/dev.py up --instance scrapling. Frontend/API pelo proxy local: http://localhost:18088. Coleta automatica permanece desativada na configuracao de desenvolvimento.
- Arquivo versionado atualizado nesta etapa: CONTINUIDADE.md. Sem alteracao de codigo ou esquema do banco.

- Reconstrucao Docker concluida; bootstrap terminou com sucesso, API/PostgreSQL/RabbitMQ saudaveis e worker/scheduler ativos. O frontend foi reiniciado para atualizar o upstream Nginx apos recriacao da API, corrigindo 502. Apos reinicio, health, frontend, lojas, busca e historico nas cinco lojas foram novamente aprovados.


## 2026-11-12 - Entrega em branch GitHub

- Branch: feat/coleta-multiloja-scrapling-stealth; base main/fae07c4. Commit de funcionalidade inclui transporte Scrapling/stealth, coleta multiloja/paginacao/categorias, validacao de imagens/precos, migracao 006, dependencias, testes e documentacao.
- Mantidas exatamente as alteracoes do operador relacionadas ao robots.txt, inclusive na documentacao e nas regras do projeto.
- Verificacoes desta entrega: 185 testes executados (119 aprovados, 66 ignorados por ambiente/integracao); Ruff global, qualidade Python/JavaScript e pip check aprovados; git diff --check sem erros. Auditoria de novas correspondencias sensiveis sem achados; os achados heuristicos anteriores correspondem a exemplos, fixtures e controles HTML.
- Dados importados, SQL de carga, capturas e relatorios em local-reports, configuracoes .env e credenciais locais permanecem ignorados e nao integram o commit. O PostgreSQL local com os dados de teste permanece inalterado nesta entrega.


## 2026-11-12 - App mobile React Native

- Nova branch local feat/app-mobile-react-native criada a partir de feat/coleta-multiloja-scrapling-stealth / 7cdd71e. Main e branch anterior preservadas; sem commit, push ou merge desta etapa.
- Novo cliente nativo em mobile/: React Native 0.88.1, Expo SDK 58, React 19.3 e TypeScript estrito. Navegacao nativa por abas e pilha; identidade visual verde/amarelo Hunter e icones vetoriais locais.
- Implementados catalogo real com busca/categorias/filtros/ordenacao/paginacao e cancelamento de buscas antigas; detalhe, imagens com fallback, condicoes, abertura segura da loja e historico; cadastro/login; alertas com criar/editar/excluir confirmado; notificacoes paginadas e leitura; perfil e configuracao da API.
- Usa os mesmos endpoints FastAPI e PostgreSQL existentes, sem credenciais do banco no app. JWT no SecureStore nativo, restauracao e expiracao de sessao, armazenamento serializado e isolamento de tokens por servidor. Troca de servidor encerra a sessao; formularios privados nao reaproveitam dados de sessao anterior. Builds de distribuicao exigem API HTTPS.
- Ponte opcional de desenvolvimento em scripts/mobile_api.py: so encaminha rotas conhecidas da API a um destino HTTP loopback, limita corpo, preserva autenticacao, nao registra corpos/tokens e nao serve arquivos, docs, PostgreSQL ou RabbitMQ. Cobertura em tests/test_mobile_bridge.py com backend HTTP ficticio.
- README principal e mobile/README.md explicam Expo Go, emulador, Wi-Fi/USB e builds. .dockerignore exclui mobile do build backend. CI ganhou job de TypeScript/testes/export Android-iOS. prepare_share inclui fontes mobile e exclui node_modules, .expo, dist e configuracoes locais, permitindo apenas o .env.example publico.
- Validacao: TypeScript aprovado; 11 testes mobile aprovados; 190 testes Python executados, 124 aprovados/66 ignorados; Ruff global e qualidade Python/JS aprovados; Expo Doctor 20/20; npm audit sem vulnerabilidades. Override restrito de minimatch 11.0.8 corrige o advisory transitivo do fingerprint Expo; fingerprint validado.
- Gerados bundles Hermes Android e iOS em mobile/dist, sem APK/IPA. Manifesto Expo Hunter Mobile, bundle Android de desenvolvimento e Metro/status HTTP 200 verificados. Cliente TypeScript consultou busca e historico nas cinco lojas reais pela API direta e pela ponte, sem gravar dados. O banco existente e seus produtos foram preservados.
- Execucao local ativa: Expo Metro exp://192.168.15.28:8081, com watch/reload; ponte API http://192.168.15.28:18089 para http://127.0.0.1:18088. mobile/.env.local configura a URL publica de desenvolvimento e permanece ignorado. QR em local-reports/hunter-mobile-expo-qr.png; relatorio em local-reports/mobile-validation-20261112.json, ambos locais/ignorados. Celular precisa estar na mesma rede e com Expo Go SDK 58.
- Limitacoes: nenhum dispositivo/emulador Android/iOS conectado para validacao visual nativa; APK/IPA assinado e publicacao nao realizados. Notificacoes sao in-app da API; push do sistema e sincronizacao offline nao configurados. Proxima verificacao: abrir o QR no aparelho e validar layout, teclado, login e alertas com a conta do operador.
- Arquivos desta etapa: mobile/ (configuracao, fontes, assets, lockfile, testes e guia); scripts/mobile_api.py; tests/test_mobile_bridge.py; .github/workflows/ci.yml; .dockerignore; scripts/prepare_share.py; README.md; CONTINUIDADE.md. Alteracoes anteriores do operador sobre robots.txt mantidas.

## 2026-11-12 - APK Android local

- Preparado build Android release de teste com JavaScript incluido, sem dependencia de Expo Go/Metro. Script reproduzivel em mobile/tools/build-apk.ps1, com URL da API como parametro e restauracao das variaveis do processo.
- Instalados SDK Android, build-tools 37.0.0, plataforma 37.0, NDK 27.1.12297006 e CMake 3.30.5 locais. Configuracao nativa gerada pelo Expo; sem edicao manual de arquivos Android, sem EAS/cloud, commit ou push.
- mobile/app.config.js e expo-build-properties habilitam cleartext apenas com HUNTER_APK_PREVIEW=1. O cliente release aceita HTTP privado/loopback apenas com EXPO_PUBLIC_LOCAL_PREVIEW=1; producao continua exigindo HTTPS. Credenciais do PostgreSQL nunca entram no APK.
- Alterados mobile/src/api/client.ts, mobile/src/lib/config.ts, AppProvider.tsx e AccountScreens.tsx para a politica de conexao; teste novo cobre redes privadas e rejeicao de HTTP publico. Adicionados ESLint/configuracao e instrucoes no guia mobile; removido BOM de App.tsx.
- Validacao previa: TypeScript e 12 testes aprovados; lint sem erros, com 20 avisos de adocao do React Compiler (compilador nao habilitado). API LAN /health/ready HTTP 200. Nenhum aparelho conectado no adb; validacao visual/fisica permanece pendente. Resultado final do APK registrado abaixo apos compilacao.
- Configurado plugin mobile/plugins/withShortCmakePaths.js para CMAKE_OBJECT_PATH_MAX=240 e staging curto em ~/.hcx/<hash-do-projeto>, evitando objetos com caminhos extensos no Windows/Ninja. Prebuild limpa/regenera apenas o Android criado nesta tarefa; variaveis sao restauradas ao terminar. AGP tambem instalou build-tools 36.0.0 e CMake 3.22.1 automaticamente.
- APK gerado: mobile/dist/hunter-mobile-preview.apk, 45.089.462 bytes (45,1 MB), pacote com.hunter.mobile / versao 1.0.0, Android 7+ (API 24), ARM64 e x86_64. JavaScript Hermes incluido (1.880.060 bytes) e URL da API LAN confirmada no bundle. Assinatura interna de teste; sem publicacao.
- SHA-256: 016ec06b9d56211a07ee1cd289b2a8cf8dad45b53b1abe47d725f99df6d1a639. apksigner verify aprovado (v2), zipalign com pagina de 16 KB aprovado, aapt leu pacote/SDKs e integridade ZIP aprovada. Build Android release e verificacoes lintVital concluidos. Relatorios locais em local-reports/hunter-apk-*; APK e relatorios ignorados pelo Git.
- Teste de leitura da API LAN repetido e aprovado nas cinco lojas, incluindo busca/historico. API precisa continuar em execucao e o celular na mesma rede; nao depende de Metro/Expo Go. Sem aparelho no adb para validar instalacao/layout/autenticacao real. Banco e dados existentes preservados; sem commit ou push.
- Arquivos desta etapa APK: mobile/package.json, package-lock.json, app.json, app.config.js, eslint.config.js, App.tsx (BOM), src/api/client.ts, src/lib/config.ts, src/context/AppProvider.tsx, src/screens/AccountScreens.tsx, tests/client.test.ts, tools/build-apk.ps1, plugins/withShortCmakePaths.js, README.md; CONTINUIDADE.md. Demais alteracoes da etapa mobile anterior mantidas.

## 2026-11-12 - Envio da branch mobile ao remoto

- Entrega autorizada da branch feat/app-mobile-react-native: cliente nativo, ponte API, testes/CI, documentacao e build APK local. Excecao em mobile/.gitignore inclui src/lib/*.ts apesar do ignore Python global; configuracao local .claude permanece fora do Git.
- Validacoes da entrega: APK release compilado, assinatura/alinhamento/integridade aprovados; TypeScript e 12 testes mobile aprovados; lint sem erros (20 avisos); Expo Doctor 20/20; leitura real nas cinco lojas aprovada. Verificacao de diff e auditoria dos arquivos staged antes do commit. Teste em aparelho fisico pendente.
- APK, node_modules, pastas Android/iOS geradas, .env locais e relatorios nao integram o commit. Sem alteracao do banco, das regras robots.txt ou da main.

## 2026-11-12 - Analise de instalacao pelo colaborador

- origin/main conferida apos fetch: fae07c4; ainda sem coleta atualizada/mobile. Branch remota feat/app-mobile-react-native em b463ddf inclui as atualizacoes anteriores, app e arquivos src/lib necessarios. Nenhum merge realizado nesta analise.
- Compose dev da main e da branch validado com segredos efemeros em memoria, sem iniciar containers nem acessar/alterar dados. API/bootstrap usam postgres:5432/hunter_dev com credencial consistente; PostgreSQL sem porta publicada e API depende do bootstrap concluido. Em instalacao nova, configure gera segredos locais e up cria volume/banco proprio; dados do operador nao viajam pelo Git. Em volume existente, up preserva dados e aplica a nova migracao 006; SQLs 001-005 nao mudaram entre main e branch.
- Pendencias identificadas, sem correcao de codigo automatica: README ainda pede URL de repositorio novo; mobile/README.md, .env.example, fallback do app e ponte usam porta 18088 da instancia do operador, enquanto configure padrao gera 8088. Para instalacao padrao, ponte deve receber --target http://127.0.0.1:8088 e o app deve usar o IP/porta da ponte do colaborador. APK atual inicia com IP privado do operador; URL pode ser alterada em Conta > Conexao.
- Compartilhar os mesmos dados entre computadores exige uma API central publicada e configuracao HTTPS no app; pull nao sincroniza PostgreSQL. Producao exige DATABASE_URL de runtime, TLS verify-full, broker AMQPS e segredo JWT externos. Coleta dev vem desligada; instalacao nova recebe apenas oferta ficticia, nao os 250 produtos coletados.
- Validacao limitada a leitura dos fontes/refs e docker compose config nas duas versoes; nao foi simulada uma instalacao limpa completa. Nenhum dado, segredo, servico ou regra robots.txt alterado. Apenas este registro documental foi modificado; sem commit/push desta analise.

## 2026-11-12 - Integracao na main e guia do colaborador

- Integradas na main, por merges sem conflitos e sem apagar branches, feat/coleta-multiloja-scrapling-stealth e feat/app-mobile-react-native. A ancestralidade das duas branches remotas foi conferida; fontes funcionais e alteracoes robots.txt preservadas. Registro anterior de analise preservado em commit proprio antes dos merges.
- Criado docs/GUIA_COLABORADOR.docx, guia de tres paginas para Windows/PowerShell com mensagens prontas ao agente em sete passos: requisitos/clone, configuracao e bootstrap Docker, acesso psql nao interativo, testes e coleta opcional, mobile pela ponte, APK e atualizacao preservando dados. Explica bancos locais separados e necessidade de API HTTPS central para dados compartilhados. Nao inclui credenciais nem dados privados.
- README.md atualizado para o repositorio real e link do Word; mobile/README.md documenta explicitamente porta 8088 em instalacao nova e --target da ponte. Mantidos os exemplos 18088 da instancia do operador, sem alterar configuracao de runtime nem reconstruir APK desnecessariamente.
- Validacoes pos-merge: 190 testes Python executados (124 aprovados, 66 ignorados); TypeScript e 12 testes mobile aprovados; lint mobile sem erros/20 avisos ja conhecidos; Ruff e qualidade Python/JS aprovados. Consultas psql de leitura confirmaram hunter_dev e migracoes ate 006 na instancia existente; CLI collect_sample --help aprovado. Nenhuma coleta, carga ou alteracao no banco foi executada nesta entrega.
- Word gerado com dependencias gerenciadas, renderizado via LibreOffice para PDF/PNG e tres paginas revisadas visualmente; removida borda decorativa do titulo. Relatorios, renderizacoes e ferramentas auxiliares ficam em local-reports, ignorados. Instalacao em outro computador e teste fisico do app permanecem dependentes do ambiente do colaborador.
- Arquivos adicionais desta entrega: README.md, mobile/README.md, CONTINUIDADE.md e docs/GUIA_COLABORADOR.docx. Commit documental e push da main autorizados pelo pedido de integracao; branches de origem mantidas.

## Instalacao da main do colaborador em 12/11/2026
- Lido GUIA_COLABORADOR.docx fornecido pelo usuario. Main remota atualizada em 0a244ab, com merges de scraping e mobile.
- Clone separado em local-data/Hunter-main; instalacao original e bancos anteriores preservados. Sem commit ou push.
- Criada configuracao ignorada .env.dev.main.local; stack independente hunter-dev-main em http://localhost:8088. Usar --instance main nos comandos scripts/dev.py configure/up/status/stop nesta copia.
- Python 3.12.2 da venv original usado apenas para helper de biblioteca padrao; py -3.12 no sandbox nao encontrou instalacao. Docker build e dependencias concluidos.
- Novo volume PostgreSQL hunter-dev-main_dev_postgres e RabbitMQ independente. Baseline inicializado e migracoes 002 a 006 confirmadas por SELECT; nenhum banco existente alterado.
- Smoke do guia aprovado: frontend, cadastro/login, busca ficticia, alerta, scheduler/broker/worker, notificacao/leitura e Data Mining demo. CLI collect_peripherals --help aprovada sem coleta externa.
- Dados reais e contas antigas nao foram transferidos; esta stack contem oferta DEMO FICTICIO e usuario/alerta do smoke. Coleta automatica desligada. Navegadores para coleta e mobile/APK nao preparados nesta etapa; sem nova captura/importacao de produtos.
- Arquivos alterados: CONTINUIDADE.md nas duas copias e configuracao local ignorada na nova. Codigo clonado preservado. Nova copia deve ser usada como raiz no desenvolvimento da main.

## Captura multiloja e teste da main em 12/11/2026
- Coleta autorizada: scripts/collect_peripherals.py --target 50 --max-pages 5, transporte auto original, sem alterar fontes versionados. Relatorio UTC peripherals-20261113T014433544873Z.json (noite de 12/11 local).
- Capturadas e importadas na stack hunter-dev-main: KaBuM! 50, Pichau 50, TerabyteShop 50, Amazon Brasil 50, Fast Shop 50. Total 250 produtos e 250 observacoes reais datadas.
- Mercado Livre: zero, redirect para verificacao de conta. Magalu: zero, HTTP 403. GK InfoStore: zero, HTTP 423/loja indisponivel. Fontes interrompidas, sem insistencia/proxy/resolucao de desafios ou dados ficticios para completar metas.
- Fast Shop: 50 ofertas sem imagem fornecida pelo parser; 200 ofertas das outras lojas com imagem. Interface usa placeholder explicito. Limitacao pendente para proxima etapa; nenhum URL de imagem inventado.
- Instalados Chromium Patchright e bibliotecas Linux dentro do container API, cache /tmp/hunter-browsers. Instalacao e efemera: reconstruir/recriar o container exige preparar navegador novamente. Coleta automatica continua desligada.
- Importacao por helper local ignorado local-reports/import_capture.py, reutilizando normalize/save_observations, guarda postgres/hunter_dev, transacao e lock; dados anteriores preservados. Primeira tentativa parou antes da conexao por exigir imagem em todas as ofertas; validacao ajustada para aceitar campo opcional conforme contrato existente.
- Confirmados por SQL 50 produtos em cada uma das cinco lojas e 250 observacoes. Reimportacao do mesmo lote dentro da transacao adicionou zero observacoes; idempotencia aprovada.
- Testes: 14 de perifericos + 20 de coleta aprovados; pip check sem conflitos; smoke_dev aprovado (login, busca demo, alerta, fila/notificacao, Data Mining). Verificacao HTTP e navegador real nas cinco lojas: busca/filtro, preco ascendente, datas e historico aprovados; desktop/mobile sem overflow e sem erros JavaScript. Capturas PNG revisadas.
- Relatorios, JSON original, resultado de importacao, verificacao e screenshots em local-reports/capture-20261112; helpers import_capture.py e verify_capture.py em local-reports, ignorados pelo Git.
- Arquivos versionados alterados apenas CONTINUIDADE.md (nova copia e registro na original); configuracoes/segredos nao expostos. Sem commit/push, DDL ou acesso ao banco antigo. Aplicacao atualizada em http://localhost:8088/index.html.

## Correcao das imagens Fast Shop em 12/11/2026
- Inspecao real da listagem publica identificou img[data-fs-product-card-image] fora do anchor do titulo. Helper generico exigia imagem dentro do link e descartava todas.
- scraping/tech_stores.py agora aceita fallback apenas do mesmo card Fast Shop, imagem marcada, alt exatamente igual ao nome do produto e URL validada. Imagens de botoes, produto diferente ou multiplas URLs ambiguas rejeitadas; regras das demais lojas preservadas.
- tests/test_peripherals.py inclui regressao de foto fora do link, nome diferente, botao de favorito e ambiguidade. 49 testes de perifericos/coleta/parsers aprovados. Nenhuma dependencia nova.
- Recapturadas 50 ofertas Fast Shop: 50 imagens reconhecidas. Importadas como 50 NOVAS observacoes pelo helper validado, sem sobrescrever as anteriores. Banco permanece 250 produtos, agora 300 observacoes; consulta dos ultimos registros confirma 50 Fast Shop com imagem.
- Reimportacao idempotente aprovada. Busca, filtro, ordenacao, historico, desktop/mobile e ausencia de erros JS aprovados; navegador confirmou carregamento de foto real. Smoke login/busca/alerta/fila/notificacao/Data Mining aprovado. Consulta auxiliar teve referencia id ambigua; corrigida com aliases e conferida por SELECT, sem escrita nessa consulta.
- Correcao fonte copiada ao container API para coleta imediata; tambem permanece no checkout para proximos builds. Sem reconstruir container nesta etapa para preservar Chromium efemero ja instalado.
- Mercado Livre (verificacao de conta), Magalu (403) e GK (423/indisponibilidade) continuam pendentes conforme diagnosticos reais anteriores; nao repetidas sondagens nem declarados corrigidos sem evidencia. Nao houve proxy ou resolucao de desafios.
- Evidencias ignoradas em local-reports/fastshop-fix-20261112 (JSON, HTML diagnostico e screenshots); helper local verify_capture.py ampliado para verificar carregamento da foto.
- Arquivos versionados alterados nesta etapa: scraping/tech_stores.py, tests/test_peripherals.py e CONTINUIDADE.md. Registro tambem adicionado a continuidade da instalacao original. Sem commit/push, DDL, exclusao de dados ou alteracao do banco antigo.

## Publicacao da correcao na main em 12/11/2026
- Usuario autorizou commit e push e escolheu integracao direta na main compartilhada; nao ha main separada por colaborador no remoto.
- Fetch confirmou HEAD igual a origin/main antes da entrega (0a244ab). Correcao Fast Shop, teste de regressao e registros de continuidade revisados; 49 testes aprovados novamente e diff --check sem erros.
- Somente scraping/tech_stores.py, tests/test_peripherals.py e CONTINUIDADE.md integram esta entrega. Configuracoes locais, segredos, dumps, relatorios e dados PostgreSQL permanecem fora do Git.
- Atualizacao dos colaboradores: com alteracoes locais preservadas, git pull --ff-only origin main e reconstruir a stack existente com scripts/dev.py up e o mesmo --instance usado na configuracao. Nao regenerar senhas nem apagar volumes; Git sincroniza codigo, nao bancos locais.

## Encerramento em 12/11/2026
- A pedido do usuario, parados os dez containers Hunter ativos (main, simulacao e RabbitMQ original) com docker stop, preservando containers e volumes.
- Encerrados API, frontend, worker e scheduler locais identificados no inventario HunterRuntime, incluindo processos Python filhos.
- Verificacao: docker ps sem containers ativos e nenhuma porta em escuta em 5500, 8000 ou 8088. Sem exclusao de dados, alteracao de codigo, commit ou push.
- Arquivos alterados nesta tarefa: apenas CONTINUIDADE.md nas duas copias. Testes funcionais nao executados por se tratar de encerramento; verificacao operacional concluida.
- Retomar amanha em local-data/Hunter-main; iniciar a stack pelo helper scripts/dev.py up --instance main com o ambiente Python existente. Pendencias de desenvolvimento registradas acima permanecem.

## Inicializacao local em 14/11/2026
- Retomada autorizada da nova versao local-data/Hunter-main; Git conferido, com alteracao preexistente apenas em CONTINUIDADE.md, preservada.
- Docker Desktop iniciado e seis containers existentes hunter-dev-main retomados, sem rebuild, bootstrap ou migracoes. Volumes e dados preservados; instalacao original nao iniciada.
- PostgreSQL, RabbitMQ, API e frontend healthy; worker conectado e scheduler com ciclos concluidos. Falhas AMQP transitorias durante partida resolvidas automaticamente pela reconexao.
- HTTP 200 em index.html, buscar.html, docs, health/ready e analytics/estatisticas?origem=demo. Aplicacao em http://localhost:8088/index.html.
- Coleta externa permanece desligada. Nenhuma alteracao de codigo, commit, push ou exclusao de dados. Apenas este CONTINUIDADE.md atualizado; suite completa nao repetida por se tratar de inicializacao operacional.

## Mineracao em streaming em 14/11/2026
- Implementado consumidor continuo independente data_mining.streaming, fila hunter_dev.analytics e DLQ separadas dos alertas. Trigger/outbox transacionais por nova observacao, publicacao confirmada, ACK apos commit, retry limitado e resultados idempotentes por observation_id.
- Tecnica: janela deslizante por contagem de ate 20 observacoes, media/min/max, variacao, queda >=5% e z-score contra baseline anterior com criterios de suficiencia. Consulta dos resultados persistidos em GET /analytics/streaming; K-Means e endpoints anteriores preservados.
- Backup privado ignorado antes de DDL. Migracoes incrementais 007/008 aplicadas na nova instancia, sem modificar migracoes existentes. 008 inclui fontes scrapling_browser_card/scrapling_public_card, tambem reconhecidas pelo Data Mining anterior.
- Conferencia: 250 produtos e 300 observacoes preservados; 300 eventos processed e 300 resultados replay=true. Um consumidor ativo na fila analitica, sem backlog nem DLQ. Nenhuma coleta externa ou fixture sintetica inserida no banco da aplicacao.
- Validacao final: 205 testes sem skips, cobertura global 83%, Ruff/diff --check/builds aprovados; demo com processo consumidor independente recebeu 100->80, persistiu dois resultados novos replay=false e resistiu a duplicata. Regressao RabbitMQ e navegador desktop/mobile aprovada no isolado. HTTP 200 em frontend/docs/ready/streaming/estatisticas real/demo.
- Corrigidos libatomic1 nas imagens e fixture antiga de rotacao sensivel a IDs/relogio; sem mudar regras de coleta. CI inclui demo streaming, execucao remota nao verificada. Sem commit/push.
- API atualizada por copia/reinicio para preservar Chromium efemero; analytics usa imagem nova. Mudancas fonte e bootstrap/Compose permitem proximos builds. Servicos da aplicacao permanecem ativos; testes parados preservando volumes.
- Relatorio com inventario completo, limites e evidencias: docs/VALIDACAO_STREAMING.md. Roteiro de prova: docs/MINERACAO_STREAMING.md. Logs e JSON ignorados: local-reports/streaming-20261114. Configuracoes novas de teste ignoradas; segredos nao documentados.
- Apenas a copia local-data/Hunter-main foi alterada. Instalacao original preservada. Proximas etapas PLN/desktop/Azure nao iniciadas.

## PLN e autocomplete em 14/11/2026
- Conferencia encontrou somente autocomplete nativo de formularios, sem sugestoes de produtos. Implementado PLN de titulos publicos em nlp: limpeza HTML, normalizacao Unicode/acentos, tokens, stopwords portugues, palavras-chave e classificacao tematica por regras explicitas; algoritmo titulo-regras-pt-v1. Sem modelo treinado ou processamento de feedback privado.
- Migracao incremental 009 adiciona hunter_nlp_events/hunter_text_results e trigger/outbox atomicos. Fila hunter_dev.nlp e DLQ com consumidor independente; infraestrutura de streaming compartilhada com parametros restritos e contratos anteriores preservados.
- Novas rotas /nlp/analises, /sugestoes e /analytics/categorias associam texto e resultado numerico do mesmo evento. Autocomplete na home/busca com teclado, debounce, cancelamento, protecao contra resposta atrasada/XSS e falha sem bloquear busca livre.
- Validacao: 217 testes sem skips, cobertura global 83%; demo com processos independentes, banco/broker reais e fixture isolada replay=false comprovou texto e mineracao integrados/idempotentes. Regressao anterior e navegador desktop/mobile aprovados. Ruff, sintaxe Python/JS, builds e diff --check aprovados; CI atualizada, execucao remota nao verificada.
- Instalacao: backup privado ignorado antes da 009. 250 produtos, 300 observacoes e 300 resultados numericos preservados; 300 resultados PLN replay=true. Consumidor nlp ativo, backlog/DLQ vazios. Proxy Nginx ajustado para novas rotas, nginx -t e navegacao instalada via Edge headless aprovados. API copiada/reiniciada para preservar Chromium efemero; frontend/nlp em imagens novas.
- Evidencias JSON/logs/capturas reais revisadas em local-reports/nlp-20261114, ignorado. Documento com roteiro, limites e inventario: docs/PLN_AUTOCOMPLETE.md. Relatorio global de linhas nao equivale a precisao do classificador; avaliacao em corpus real rotulado permanece futura.
- Apenas nova copia alterada; instalacao original preservada. Sem coleta externa, exclusao de dados, commit/push ou implementacao de desktop/Azure. Servicos da aplicacao permanecem ativos; containers de teste parados, volumes preservados.

## Qualidade TDD e preparacao de publicacao em 14/11/2026
- Usuario autorizou consolidar evidencias de TDD/CI e atualizar o GitHub. Fetch confirmou main remota na base 895b79e; acesso REST autenticado confirmado sem exibir/gravar credencial. Execucao anterior 43354598188 dessa base concluida com sucesso, sem confundir com as novas alteracoes.
- Entregas anteriores de streaming/PLN consolidadas no commit local 9367d25. Auditoria verificou nove valores secretos locais contra arquivos compartilhados sem achados; arquivos de ambiente, backups e relatorios privados permanecem ignorados.
- Ciclo TDD real novo: 8e328d1 RED com teste de combo mouse/mousepad falhando; 1286f53 GREEN com correcao minima; c04b52d REFACTOR com regra extraida e mesmo teste aprovado. Evidencias com hashes/comandos/horarios em docs/evidence/tdd-combo; escopo restrito a esse caso, sem alegacao de TDD retroativo de todo o projeto.
- CI preparada para guardar logs, cobertura XML/JSON, resumo por SHA/run, demos e capturas isoladas como artefatos com retencao de 30 dias. Segredos efemeros mascarados. Nenhum dump/arquivo de login da demo e enviado.
- Documentacao em docs/TDD_QUALIDADE.md e fluxo em CONTRIBUTING.md. Regressao local atual e nova execucao remota serao conferidas antes do encerramento; nao ha resultado remoto das novas alteracoes neste registro.

## Publicacao e CI comprovadas em 14/11/2026
- Push normal autorizado publicou a main ate d59198c, incluindo streaming, PLN, autocomplete, ciclo TDD e artefatos CI. Sem force-push ou alteracao da instalacao original.
- Actions 43563594614 concluido success no SHA d59198c1748f25ea9c479c7c2f618d6f552a4adf: validate e mobile aprovados. URL https://github.com/souzaoryon3/Hunter/actions/runs/43563594614.
- Conferidos artefatos baixados: 218 testes backend/integracao sem skips em 12,666s; 2474/2969 linhas, 83,3277% de cobertura (minimo80). Mobile: 12 testes pass, zero falhas/skips, TypeScript/Expo/bundles Android/iOS aprovados. Demos e navegador passaram.
- Artefatos hunter-quality-43563594614-1 e mobile-tests-43563594614-1, retencao30 dias. Registro selecionado permanente em docs/evidence/ci/run-43563594614.json; logs/ZIP privados em local-reports/ci-20261114. Antes da publicacao final, testes.log/demos sao sanitizados contra segredos efemeros, alem de mascaramento do console.
- Correcao TDD do consumidor NLP ativada em imagem nova para novas analises; resultados historicos preservados. Testes locais finais:218 sem skips,83%; servicos de teste parados preservando volumes, aplicacao principal ativa.
- docs/TDD_QUALIDADE.md documenta prova e limites: TDD comprovado para novo caso mouse/mousepad, nao todo legado; CI nao equivale a protecao de branch, teste fisico mobile ou deploy Azure. Relatorio final segue em commit de evidencias, que gerara nova execucao automatica.

## 2026-11-16 - Atualizacao da main local (0a244ab -> 07905f8)

- Release de restauracao publicada antes da atualizacao: tag hunter-pre-update-20261116 no commit 0a244ab, apenas codigo-fonte, sem backup de banco, credenciais ou chaves; nao marcada como Latest.
- origin/main validada em worktree temporario antes do pull; pull fast-forward de 7 commits (mineracao streaming, PLN/autocomplete, evidencias TDD/CI, imagens Fast Shop).
- Validacao apos o pull (.venv, Python 3.11): Ruff e check_quality aprovados; unittest discover -s tests: 218 executados, OK, 81 ignorados por dependerem de PostgreSQL/RabbitMQ de teste. Docker Desktop parado, integracao local nao executada; CI GitHub 43564094545 aprovado com integracao no mesmo commit.
- Migracoes autorizadas pelo operador e aplicadas no hunter_dev da stack hunter-dev-scrapling. Backup previo pg_dump -Fc em local-reports/backup-hunter_dev-pre-007-20261116.dump (ignorado; 20 tabelas com dados, listagem pg_restore conferida).
- Aplicacao via .venv\Scripts\python.exe -B scripts/dev.py up --instance scrapling: imagens reconstruidas, bootstrap aplicou 007, 008 e 009 sem remover dados; servicos novos analytics e nlp iniciados e saudaveis.
- Verificacao: hunter_schema_migrations 002-009; 253 observacoes e 252 produtos preservados; replay concluido com 253 eventos analytics e 253 eventos PLN processados, 253 resultados em cada tabela. /health/ready, /sugestoes?q=mouse, /analytics/categorias e /nlp/analises retornaram 200 em http://localhost:18088.
- ops/postgres_roles.sql nao aplicado: a stack dev usa o proprietario hunter_dev e os grupos hunter_runtime/hunter_migrator nao existem nesse banco; grants so se aplicam a ambientes com papeis minimos.
- Sem commit ou push de codigo nesta etapa.

## 2026-11-16 - Integracao Azure para entrega academica (branch feat/azure-entrega)

- Branch feat/azure-entrega criada a partir da main 07905f8. Integracao opcional: sem .env.azure.local nada muda na stack.
- Codigo novo: modulo cloud/ (config, mensagens, storage Blob/Queue, worker de exportacao, telemetria OpenTelemetry), scripts/azure_backup.py, tests/test_cloud.py, docs/AZURE.md, infra/azure/ (provision.ps1, lifecycle-policy.json, workbook.json). Alterados: backend/main.py (instrumentacao condicional), compose.dev.yaml (APPLICATIONINSIGHTS e servico azure-export no perfil azure), scripts/dev.py (inclui .env.azure.local e perfil azure quando existir), requirements.txt (azure-storage-blob 12.31.1, azure-storage-queue 12.18.1, azure-monitor-opentelemetry 1.8.12).
- Azure CLI instalada (winget) e autenticada por device code na assinatura Azure for Students. Politica da assinatura permite somente eastus, centralus, northcentralus, southcentralus e mexicocentral; usado eastus.
- Recursos em rg-hunter-entrega: storage sthunter26143 (ZRS, TLS 1.2, sem acesso publico, versionamento, soft delete 14 d, ciclo de vida), containers backups/exportacoes, filas hunter-exportacoes(-poison), Log Analytics law-hunter (30 d, 0,5 GB/dia), Application Insights appi-hunter, 3 alertas de metrica e workbook "Hunter - Monitoramento do ambiente". VM provap2 de outro trabalho permaneceu desalocada e nao foi usada.
- Incidente: o cmd do Windows ecoou a connection string do Storage no log da sessao; as duas chaves foram rotacionadas e .env.azure.local atualizado sem exibir valores. Docs orientam usar --auth-mode key.
- Testes: 228 testes Python OK (81 ignorados por integracao), 10 novos; Ruff e check_quality aprovados. Azure: 2 backups (24 tabelas) enviados e verificados com SHA-256 e pg_restore; 3 exportacoes (252 produtos) via fila; mensagem invalida desviada para poison; telemetria da API (requisicoes, 422 propositais, latencia) visivel no Application Insights e no workbook.
- Correcao: amostragem fixada em 100% (sampling_ratio=1.0); o padrao limitava por segundo e perdia rajadas. Logs HTTP do SDK silenciados.
- Documento ABNT (22 paginas, capturas do portal) em local-reports/azure/Hunter_Azure_ABNT.docx/.pdf, ignorado pelo Git por conter o e-mail da conta nas capturas; geradores em local-reports/azure/gerador. Campos de identificacao (instituicao, curso, aluno, professor, cidade) ficaram entre colchetes para preenchimento.
- Pendente: commit/push da branch (nao autorizados); agendamento diario do backup (descrito, nao agendado); excluir rg-hunter-entrega ao fim da disciplina.

## 2026-11-16 - Publicacao temporaria de demonstracao na VM provap2
- A pedido do usuario, o Hunter foi publicado temporariamente na VM provap2 (rg PROVAP2, Ubuntu 24.04, 1 vCPU) em http://hunter-demo-26143.eastus.cloudapp.azure.com (porta 80). Commit/push da branch feat/azure-entrega ja foram feitos (5eec2dd).
- Feito: Docker instalado na VM; codigo (git archive do HEAD) e o backup hunter_dev-20261116T140324Z.dump enviados por container privado "deploy" com SAS de leitura de 2 h; banco restaurado com pg_restore antes do bootstrap (restauracao real do backup do Blob). Projeto compose "hunter-demo" em /opt/hunter, senhas aleatorias em /opt/hunter/.env.demo (so na VM), telemetria enviada ao appi-hunter. Servicos da outra disciplina na VM (MySQL, Grafana, Prometheus) nao foram alterados.
- Rede: regras NSG hunter-demo-http (80) e hunter-demo-https (443), origem Internet; rotulo DNS hunter-demo-26143 no IP provap2-ip. HTTPS via Caddy (compose.demo.yaml na VM) com certificado Let's Encrypt automatico; HTTP redireciona (308) para HTTPS; o frontend ficou so em 127.0.0.1 na VM.
- Verificado pela internet: /, /health/ready e /sugestoes?q=mouse retornaram 200.
- Para desligar: az vm deallocate -g PROVAP2 -n provap2; az network nsg rule delete -g PROVAP2 --nsg-name provap2-nsg -n hunter-demo-http (e -n hunter-demo-https); az storage container delete --account-name sthunter26143 --auth-mode key -n deploy. Religando a VM, o stack volta com: sudo /opt/hunter/run.sh.
- Roteiro local-reports/azure/Roteiro_Apresentacao_Azure.docx atualizado (fora do Git): aba 10 (VM), nova secao 3 "Explicacao tecnica por etapa" (10 etapas com fala e perguntas/respostas), pergunta sobre publicacao corrigida, comandos para desligar a VM. Validado por XSD; sem renderizacao visual (sem Word/LibreOffice na maquina).
- Documento ABNT (local-reports/azure/Hunter_Azure_ABNT.docx/.pdf, 23 paginas) atualizado com a VM: resumo, introducao, linha no Quadro 1, nova secao 2.5 (publicacao em VM), restauracao real na 6.3, ponto unico de falha na 7.2, 2 testes no Quadro 6, consideracoes finais e comandos da VM no Apendice A. Gerado com gerador/gerar.js (modulo docx instalado fora do repo) e sumario/PDF via LibreOffice portatil em local-reports/doc-tools; paginas revisadas visualmente. Figura 1 (diagrama) continua mostrando so o ambiente local; o texto explica a diferenca.
- ABNT: capa e folha de rosto preenchidas (Fatec-Cotia, DSM, grupo de 4 integrantes, Cotia, prof. Eduardo Tadeu); falta apenas o nome da disciplina.
- ABNT: disciplina Computacao em Nuvem preenchida; sem campos pendentes na capa/folha de rosto.

## 2026-11-17 - Assistente de precos com DeepSeek V4

- Novo modulo agent/: config (DEEPSEEK_API_KEY, DEEPSEEK_MODEL deepseek-v4-pro|deepseek-flash, DEEPSEEK_THINKING, DEEPSEEK_TIMEOUT, HUNTER_AGENT_MAX_PER_HOUR), cliente HTTPS para https://api.deepseek.com/chat/completions (formato OpenAI, via requests ja fixado), 5 ferramentas somente leitura (buscar_produtos, estatisticas_produto, comparar_lojas, oportunidades, meus_alertas) sobre os repositorios e data_mining existentes, loop de tool calling limitado (6 rodadas/12 chamadas; ultima com tool_choice none) e rotas POST /agente/perguntar e GET /agente/sugestoes, ambas autenticadas.
- Seguranca: usuario sempre do JWT (meus_alertas ignora ids vindos do modelo); historico do cliente aceita somente papeis usuario/assistente (max 10 turnos); resultados de ferramentas tratados como dados no prompt; erros do provedor com mensagens fixas sem chave; reasoning_content devolvido ao provedor (exigido no modo thinking com tools). Sem chave a rota responde 503 e o restante da API segue normal.
- Migracao 010_agente_perguntas.sql (exige 009): hunter_agent_questions guarda somente metadados (status, modelo, ferramentas, tamanho da pergunta, tokens, duracao) para limite por hora e auditoria; texto de perguntas/respostas nao e armazenado. Incluida em migrate.py, ops/bootstrap.py, ops/dev_bootstrap.py, messaging/testing.py; GRANT em ops/postgres_roles.sql.
- Frontend: assistente.html + assets/js/pages/assistant.js (chat em memoria, links via safeProductLink, sugestoes por categoria), link "Assistente" no menu via ui.js, pagina protegida; api.js aceita timeout opcional (120 s no chat). Estilos no fim de ui.css.
- Configuracao: chave somente em .env.agent.local (ignorado; scripts/dev.py inclui quando existir) ou ambiente; compose.dev.yaml e compose.app.yaml repassam variaveis opcionais; .env.example documentado. agent/ adicionado a Dockerfile.test, check_quality, cobertura e prepare_share.
- Testes: tests/test_agent.py com 22 testes sem rede (DeepSeek/banco/usuario simulados). Suite completa: 250 executados, OK, 81 ignorados por integracao. Ruff e check_quality aprovados; git diff --check sem erros; sintaxe JS conferida com node --check.
- Nao validado: chamada real a DeepSeek (nenhuma chave fornecida nesta etapa), migracao 010 no hunter_dev e pagina no navegador (Docker Desktop parado). Pendente tambem: tela no app mobile. Sem commit ou push.

## 2026-11-17 - Coleta de +100 produtos por loja e historico de precos

- Por pedido do operador, coleta real de perifericos nas 5 lojas do banco (KaBuM!, Pichau, TerabyteShop, Amazon Brasil, Fast Shop) e reprecificacao dos produtos existentes. Mercado Livre, Magalu e GK nao acessados (bloqueios ja registrados).
- Codigo: collect_peripherals aceita ate 200 produtos/loja e grava relatorio com a loja no nome (processos paralelos sobrescreviam o mesmo arquivo). KaBuM ignora page_number (sempre as mesmas 10 ofertas do JSON-LD): KABUM_VARIANTS adiciona variacoes de busca por categoria, ainda filtradas por matches_category.
- Novos scripts: scripts/refresh_existing_prices.py (preco atual pela pagina do produto: JSON-LD unico, parser da loja ou, na Amazon, titulo + unico priceToPay do bloco principal, ignorando o preco riscado; ambiguidade/indisponivel/404 nao geram observacao; para no primeiro bloqueio) e scripts/import_peripherals_report.py (identidade por ID KaBuM, ASIN Amazon e URL Fast Shop sem sufixo _prd-N; existentes viram nova observacao; ate --new-per-store novos por loja, em round-robin por categoria; --dry-run e --expect-database). Testes em tests/test_price_refresh.py.
- Coleta: Amazon 200 (10 categorias); TerabyteShop 200 (5 categorias; 403 em webcam interrompeu); Pichau 177 (6 categorias; fone/headset 404, 403 apos webcam); KaBuM 183 com variacoes; Fast Shop 97 (catalogo limitado em 10 paginas). 403 transitorio da TerabyteShop no inicio passou apos alguns minutos; nada foi contornado.
- Reprecificacao por pagina dos existentes nao reencontrados: KaBuM 7/7, Pichau 10/10, TerabyteShop 17/24 (4 fora de estoque, 3 nao reconhecidos), Amazon 15/23 (6 redirecionam para fora da loja, 2 nao reconhecidos), Fast Shop 0/10 (7 fora de estoque, 3 removidos/404).
- Backup previo: local-reports/backup-hunter_dev-pre-historico-20261117.dump (pg_dump -Fc, 24 tabelas, ignorado). Importacao no hunter_dev executada dentro do container api existente (credenciais do proprio container, sem leitura de segredos), via save_observations, sem remocao/sobrescrita.
- Resultado: 457 produtos novos (100 por loja; Fast Shop 57) e 684 observacoes inseridas. Banco: 709 produtos, 937 observacoes, 227 produtos com 2+ observacoes (36 quedas, 14 altas, 177 iguais). Consumidores analytics e nlp processaram as 937 observacoes. Relatorios JSON em %TEMP%\HunterRuntime (fora do repositorio).
- Estado da stack: iniciados somente postgres, rabbitmq e api existentes (imagem anterior, sem rebuild); migracao 010 do assistente ainda NAO aplicada no hunter_dev.
- Validacao: 255 testes Python, OK, 81 ignorados por integracao; Ruff e check_quality aprovados. Sem commit ou push.
- Limitacoes: Fast Shop nao alcanca 100 novos; 25 produtos antigos ficaram sem nova observacao (fora de estoque, removidos ou redirecionados). Historico tem 2 pontos (12/11 e 17/11); tendencia exige coletas periodicas.

## 2026-11-17 - Assistente ativado no hunter_dev e testado com DeepSeek real

- Chave DeepSeek gravada somente em .env.agent.local (ignorado pelo Git, conferido com git check-ignore); modelo deepseek-v4-pro, thinking desligado. Backup previo: local-reports/backup-hunter_dev-pre-010-20261117.dump.
- scripts/dev.py up --instance scrapling: imagens reconstruidas, bootstrap aplicou a migracao 010 (002-010 registradas). 709 produtos e 937 observacoes preservados; chave presente no container api.
- Correcao: ops/nginx.conf e ops/nginx.simulation.conf nao repassavam /agente (404 pelo proxy). Novo bloco so para /agente/(perguntar|sugestoes) com proxy_read_timeout 150s.
- Correcoes apos teste real: busca das ferramentas aceita varias palavras em qualquer ordem e sem acento ("headset HyperX" nao achava nada); datas das ferramentas convertidas para horario de Brasilia (UTC-3) antes de chegar ao modelo, e data de hoje no prompt tambem; links pedidos como URL simples e pagina converte [texto](url) e **negrito** com textContent; sugestao de SSD trocada (catalogo so tem perifericos); no celular a conversa aparece antes das sugestoes.
- Teste real: conta de teste agente-teste-6ec1c83e@example.com criada no hunter_dev, com 1 alerta (Mouse Gamer Xtrike, R$ 25). 12 perguntas via proxy, todas HTTP 200, media 4,7 s, 43.023 tokens de entrada e 2.908 de saida. Verificados: quedas de preco, estatisticas de produto, comparacao de lojas, alertas da conta, pergunta de seguimento usando o historico, recusa de tema fora do escopo, aviso de 1-2 observacoes sem tendencia.
- Playwright (desktop 1280 e celular 390): sem erros de JS nem rolagem horizontal; negrito e link "ver oferta" renderizados.
- Validacao: 256 testes Python, OK, 81 ignorados por integracao; Ruff e check_quality aprovados. Sem commit ou push.
- Pendente: tela do assistente no app mobile; rotacionar a chave DeepSeek se ela tiver sido compartilhada fora deste ambiente; remover a conta de teste quando nao for mais necessaria (nao removida por ser exclusao de dados).

## 2026-11-17 - Assistente no app mobile

- Nova aba "Assistente" (entre Ofertas e Alertas) em mobile/: src/screens/AssistantScreen.tsx, src/lib/richText.ts (so **negrito**, listas "- " e URLs HTTPS viram formatacao; [texto](url) vira link; HTML continua texto), src/lib/conversation.ts (historico enviado a API so com perguntas respondidas, sem erros).
- Cliente: api.agentSuggestions() e api.askAgent(pergunta, historico, signal), com timeout opcional por requisicao (130 s no assistente; demais rotas seguem 15 s) e historico limitado a 10 turnos/4000 caracteres, como a API exige. Tipos AgentTurn/AgentAnswer/AgentSuggestions.
- Comportamento: exige login (Guest para visitante); sugestoes por categoria vindas de /agente/sugestoes; pergunta com erro mostra "Tentar novamente"; links abrem via openProduct (somente HTTPS); conversa so em memoria, descartada e requisicao abortada ao trocar conta/servidor; botao "Nova conversa".
- Ponte scripts/mobile_api.py: libera somente /agente/perguntar e /agente/sugestoes (timeout de 150 s so na pergunta); /agente e outras subrotas continuam 404. Teste novo em tests/test_mobile_bridge.py.
- Validacao: TypeScript sem erros; 16 testes mobile (4 novos em mobile/tests/assistant.test.ts); expo lint sem avisos nos arquivos novos (20 avisos preexistentes em outras telas); export Android Hermes gerado com sucesso. Smoke real com o cliente mobile pela ponte (porta temporaria 18099, encerrada) contra a stack com DeepSeek: sugestoes, resposta com link/negrito e pergunta de seguimento usando o historico. Python: 257 testes OK, 81 ignorados; Ruff e check_quality aprovados.
- Nao validado: renderizacao visual nativa (nenhum emulador instalado nem aparelho conectado; adb sem dispositivos). APK nao regenerado. Sem commit ou push.

## 2026-11-17 - Assistente publicado na VM de demonstracao

- A pedido do usuario, a VM provap2 (estava desalocada) foi ligada e atualizada: https://hunter-demo-26143.eastus.cloudapp.azure.com (pagina do assistente: /assistente.html).
- Transferencia: pacote da arvore de trabalho atual (arquivos versionados + novos nao ignorados, sem mobile/, sem .env/backups) e relatorios de coleta enviados ao container privado "deploy" de sthunter26143 com SAS de leitura de 2 h; blobs apagados apos o uso. Execucao por az vm run-command (o script roda em sh; etapas gravadas em arquivo e executadas com bash, removidas ao final).
- VM: backup /opt/hunter-backups/pre-assistente-20261118T021351Z.dump antes de qualquer mudanca; codigo extraido em /opt/hunter (preservados .env.demo, compose.demo.yaml, run.sh, .restored); DEEPSEEK_API_KEY/MODEL/THINKING acrescentados ao .env.demo (600); run.sh reconstruiu as imagens e o bootstrap aplicou a 010 (002-010). Todos os containers saudaveis.
- Dados: mesma importacao aditiva do ambiente local (scripts/import_peripherals_report.py dentro do container api): 252/253 -> 709 produtos, 937 observacoes, 227 com historico. Nada removido.
- Teste publico: /health/ready, /assistente.html e JS 200; HTTP redireciona 308 para HTTPS; conta de teste agente-teste-b37c0399@example.com criada na VM; perguntas reais com HTTP 200 em 5,6-7,6 s (quedas de preco e comparacao HyperX).
- Documentacao: docs/ASSISTENTE.md (arquitetura, configuracao, ferramentas, contrato HTTP, seguranca, interfaces, historico, custos, testes, limitacoes) e paragrafo no README.
- Atencao: a URL e publica; qualquer conta cadastrada usa a chave DeepSeek (limite 30 perguntas/hora por conta). Para desligar: az vm deallocate -g PROVAP2 -n provap2. Recomendado rotacionar a chave DeepSeek (foi colada no chat) e atualizar .env.agent.local e /opt/hunter/.env.demo.
- Conta de testes criada na VM a pedido do usuario, via /cadastrar (senha com hash bcrypt): teste.hunter@example.com (id 3), com alerta "Headset Gamer HyperX Cloud III" ate R$ 300. Senha entregue ao usuario no chat, nao registrada em arquivos versionados.

## 2026-11-17 - Documento ABNT v2 com o assistente

- local-reports/azure/Hunter_Azure_ABNT.docx/.pdf (ignorados pelo Git) regenerados a partir de gerador/gerar.js: 32 paginas (antes 23). Versao anterior preservada em Hunter_Azure_ABNT_v1_20261116.docx/.pdf e gerador/gerar_v1_20261116.js.
- Novo capitulo 8 "Assistente de precos com inteligencia artificial" (objetivo, arquitetura com Figura 6, etapas, Quadro 5 de ferramentas, regras/seguranca/privacidade, ampliacao do historico com Quadro 6 por loja, interfaces web/celular com Figuras 7 e 8 capturadas da VM, publicacao e operacao). Atualizados capa/folha de rosto (subtitulo), resumo, palavras-chave, introducao, 2.2-2.5 (servico externo, chave, custos, republicacao de 17/11), testes (agora capitulo 9, Quadro 7), consideracoes finais (capitulo 10), referencias DeepSeek em ordem alfabetica e Apendice A.
- Corrigidas referencias cruzadas erradas da v1: "Quadro 5"/"Quadro 6" no texto apontavam para os quadros 4/5 reais.
- Novos arquivos do gerador: agente.svg/agente.png (diagrama, renderizado com @resvg/resvg-js do mobile), assistente-web.png e assistente-celular.png (Playwright na VM com a conta de teste). Modulo docx 9.5.1 reinstalado fora do repositorio (scratchpad da sessao), pois a instalacao anterior nao existia mais; ferramental validado regenerando a v1 com as mesmas 23 paginas.
- Revisao: paginas renderizadas e conferidas (capa, sumario, capitulo 8, quadros, figuras, testes, apendice). Documento sem chave DeepSeek, senha ou e-mail da conta de teste.

## 2026-11-17 - VM desligada a pedido

- az vm deallocate -g PROVAP2 -n provap2: VM deallocated (unica VM da assinatura). Site de demonstracao fora do ar ate religar (az vm start + sudo /opt/hunter/run.sh).
- Container local hunter-dev-scrapling-azure-export-1 parado (deixa de consultar a fila do Azure). Nenhum recurso excluido: regras NSG, Storage, filas, Log Analytics, Application Insights e alertas permanecem.
- A API local ainda envia telemetria ao Application Insights enquanto a stack dev estiver ligada com .env.azure.local; para cessar, parar a stack (scripts/dev.py stop --instance scrapling).

## 2026-11-24 - Material da apresentacao, nova coleta e historico simulado

- Roteiro da apresentacao (14 slides, foco no assistente): local-reports/apresentacao/Roteiro_Apresentacao_Hunter.docx (ignorado pelo Git; validado no esquema OOXML, nao renderizado visualmente: sem LibreOffice/Word na maquina).
- Stack: Docker Desktop iniciado; containers existentes religados; azure-export parado de novo (reiniciou sozinho com o Docker). Backup previo: local-reports/backup-hunter_dev-pre-demo-20261124.dump.
- Coleta real (collect_peripherals, ate 200/loja): Amazon 200, TerabyteShop 200, KaBuM 179, Pichau 171, Fast Shop 11 (timeout de rede no navegador em 2 tentativas; nao e bloqueio). Importacao aditiva: 307 produtos novos (Amazon 100, TerabyteShop 100, KaBuM 54, Pichau 52, Fast Shop 1 -- KaBuM/Pichau nao tinham mais ineditos na listagem) e 752 observacoes reais. Banco: 1016 produtos, 1689 observacoes reais.
- Historico SIMULADO a pedido do usuario (para a apresentacao): local-reports/apresentacao/simular_historico.py inseriu 8238 observacoes com fonte_coleta='simulacao-apresentacao', de 24/10 ate 2 dias antes da primeira coleta real de cada produto (nunca intercaladas nem alterando dados reais), cenarios queda/alta/estavel/volatil com semente fixa. Remocao: ver docstring do script (apaga eventos analytics/nlp ligados e depois as observacoes dessa fonte). NAO removido.
- Codigo: data_mining/repository.py ganhou analysis_sources(): a fonte simulada so entra na analise com HUNTER_DEMO_HISTORY=1 (padrao 0; streaming continua so com fontes reais). compose.dev.yaml repassa a variavel; .env.agent.local (ignorado) tem HUNTER_DEMO_HISTORY=1. Stack reconstruida com scripts/dev.py up --instance scrapling. Documentado em docs/ASSISTENTE.md. Teste novo em tests/test_data_mining.py.
- Correcao de teste: tests/test_agent.py rows() usava data fixa (17/11) e statistics() mede frescor contra o relogio real; desde 24/11 test_opportunities_filter_and_order falhava. Fixture agora relativa ao horario atual.
- Demo do agente (conta demo.apresentacao@example.com criada no hunter_dev, id 2, 3 alertas; senha so no scratchpad da sessao, nao versionada): 8 perguntas, todas HTTP 200, 1,9-10,3 s, as 5 ferramentas acionadas e recusa de previsao. Respostas em local-reports/apresentacao/respostas_agente.json.
- Graficos (matplotlib fora do repo): local-reports/apresentacao/graficos/*.png (produtos por loja, observacoes por dia real x simulado, historico de 3 produtos com queda, maiores quedas, comparacao por loja, tempo/ferramentas do agente). Graficos com dados simulados trazem nota de rodape.
- Validacao: 258 testes Python OK (81 ignorados por integracao); Ruff e check_quality aprovados; graphify update executado. Sem commit ou push.
- Pendente: remover o historico simulado e desligar HUNTER_DEMO_HISTORY depois da apresentacao; contas de teste (ids 1 e 2) continuam no hunter_dev.

## 2026-11-24 - Commit e publicacao na VM de demonstracao

- Commit local 3dc2222 em feat/azure-entrega (assistente, coleta ampliada, HUNTER_DEMO_HISTORY, testes e docs). graphify-out/ fora do commit (artefato local gerado pelo graphify update). Sem push.
- VM provap2 ligada (az vm start). Pacote git archive do HEAD (sem mobile/) e dados (6 relatorios de 24/11 + simular_historico.py) enviados ao container privado "deploy" com SAS de leitura de 2 h; os dois blobs foram apagados apos o uso. Resta no container um hunter-src.tar.gz de deploy anterior (nao mexido).
- VM: backup /opt/hunter-backups/pre-demo-20261124.dump; codigo extraido em /opt/hunter (arquivos so da VM preservados); HUNTER_DEMO_HISTORY=1 acrescentado ao .env.demo; run.sh reconstruiu e subiu a stack (todos saudaveis). Importacao aditiva igual a local (307 produtos novos, 752 observacoes) e 8238 observacoes simuladas: 1016 produtos. Dados em /opt/hunter-dados.
- Teste publico (https://hunter-demo-26143.eastus.cloudapp.azure.com): /health/ready, /index.html e /assistente.html 200; conta demo.apresentacao@example.com criada na VM (senha so no scratchpad da sessao) com 3 alertas; 8 perguntas ao agente, todas HTTP 200 em 3,7-10,1 s; previsao de Black Friday recusada. Respostas em local-reports/apresentacao/respostas_agente_azure.json.
- Atencao: o site e publico e mostra o historico simulado como se fosse coletado (o agente chega a chamar as quedas de "reais"). A VM fica ligada (custo); desligar com az vm deallocate -g PROVAP2 -n provap2. Depois da apresentacao: remover a fonte simulacao-apresentacao e tirar HUNTER_DEMO_HISTORY=1 do .env.demo e do .env.agent.local.
- A pedido do usuario, senha da conta teste.hunter@example.com (id 3) na VM redefinida: hash bcrypt gerado localmente e aplicado com UPDATE em uma linha de usuarios (somente o hash foi enviado a VM). Login conferido no site publico (200, alerta HyperX Cloud III preservado). Senha entregue no chat, nao registrada em arquivos versionados.

### Azure desligada (24/11/2026)
- Containers do projeto `hunter-demo` parados com `docker compose stop` (dados preservados no volume do PostgreSQL).
- VM `provap2` desalocada (`az vm deallocate`): sem custo de computação. Disco, IP estático (20.39.63.113) e DNS `hunter-demo-26143` mantidos.
- Alertas `hunter-api-falhas`, `hunter-api-lenta` e `hunter-storage-disponibilidade` desativados (reversível).
- Para religar: `az vm start -g PROVAP2 -n provap2`, depois `bash /opt/hunter/run.sh` na VM e reativar os alertas com `az monitor metrics alert update ... --enabled true`.

## 2026-12-05 - Segunda rodada de historico simulado (ate 04/12)

- Docker Desktop iniciado; containers existentes da stack scrapling religados com docker start (volumes preservados); azure-export mantido parado. Backup previo: local-reports/backup-hunter_dev-pre-simulacao-dez-20261205.dump (pg_restore --list conferido, 25 tabelas com dados).
- A pedido do usuario, nova rodada SIMULADA: local-reports/apresentacao/simular_historico_dez.py (ignorado pelo Git) inseriu 11480 observacoes com a mesma fonte_coleta='simulacao-apresentacao' (a remocao descrita em simular_historico.py apaga as duas rodadas). Um ponto por dia por produto, do dia seguinte a ultima observacao (nunca antes de 20/11) ate 04/12/2026: 752 produtos de 25/11 a 04/12 e 264 (sem coleta real em 24/11) de 20/11 a 04/12. Base no ultimo preco conhecido; cenarios black friday (desconto 27-30/11 e volta parcial) 302, estavel 291, volatil 147, queda 144, alta 132; semente fixa 20261205. Protecao contra execucao repetida (aborta se ja houver simulacao depois de 21/11).
- Conferencia: 1016 produtos com observacao em 04/12; 0 pontos simulados novos anteriores a uma observacao real; total 1689 reais + 19718 simuladas. /health/ready 200 e /produtos/{id}/historico devolve os novos pontos.
- Somente o banco local hunter_dev foi alterado. A VM de demonstracao (provap2) continua desalocada e NAO recebeu esta rodada.
- Pendente (mantido): remover o historico simulado e desligar HUNTER_DEMO_HISTORY depois da apresentacao.

## 2026-12-05 - Revisao geral (main + feat/azure-entrega) e correcoes

- Branch review/revisao-geral-20261205 (a partir de feat/azure-entrega). Revisao de codigo do diff main...feat (64 arquivos) e varredura da main (autenticacao JWT, SQL dinamico, CORS, HTML no frontend): main sem achados; 10 achados no diff, todos corrigidos.
- Correcoes: limite de analise 20.000 -> 60.000 observacoes (com a 2a rodada simulada, /analytics/estatisticas no padrao de 90 dias respondia 413); assistente sem segurar conexao do pool durante o loop com o modelo (conexao curta por ferramenta e no registro), uma pergunta por vez por usuario (fecha o contorno do limite por hora com pedidos paralelos), maximo 4 simultaneas por processo, prazo total de 110 s (504); ferramentas: busca sem acento no SQL (translate), varredura de ate 500 linhas, palavras sem acento em oportunidades, NaN/Infinity e ValueError viram mensagem e nao HTTP 500; catalogo e exportacao Azure ignoram a fonte simulada quando HUNTER_DEMO_HISTORY != 1 (com 1, comportamento igual); worker Azure le uma mensagem por vez e nao morre se o delete falhar; refresh_existing_prices nao perde as ofertas da loja por erro inesperado de parser; cloud/ incluido em Dockerfile.test, check_quality e cobertura; cloud, nlp e infra no prepare_share; compose repassa DEEPSEEK_TIMEOUT, HUNTER_AGENT_MAX_PER_HOUR (e DEEPSEEK_THINKING/HUNTER_DEMO_HISTORY no compose.app); expo 58.0.25 -> ~58.1.1 (CI mobile falhava em expo install --check).
- Testes: 266 Python OK (81 ignorados por integracao; 8 novos); Ruff e check_quality aprovados; mobile TypeScript e 16 testes aprovados. Stack local reconstruida (scripts/dev.py up; frontend reiniciado por causa do 502 conhecido; azure-export parado): analytics 30/90/365 dias 200, busca com precos de 04/12, pergunta real ao DeepSeek pela nova fabrica de conexoes (3 ferramentas, 12,6 s, pool liberado).

## 2026-12-05 - Merge na main e deploy na VM de demonstracao

- CI (workflow_dispatch) da branch de revisao aprovado: validate (inclui integracao) e mobile. Merge --no-ff de review/revisao-geral-20261205 na main (e398758) e push para origin/main. feat/azure-entrega e a branch de revisao continuam no remoto.
- Azure: login renovado (device code; token anterior expirado por acesso condicional). VM provap2 ligada (az vm start). Pacote git archive da main (sem mobile/) e simular_historico_dez.py enviados ao container privado "deploy" de sthunter26143 com SAS de leitura de 2 h; os dois blobs foram apagados apos o uso (resta o hunter-src.tar.gz antigo, nao mexido).
- VM: backup /opt/hunter-backups/pre-simulacao-dez-20261205.dump; codigo extraido em /opt/hunter (arquivos so da VM preservados); run.sh reconstruiu e subiu a stack (todos saudaveis); 2a rodada simulada aplicada no banco da VM: 11480 observacoes (1689 reais + 19718 simuladas, ate 04/12). Log em /opt/hunter/deploy-20261205.log.
- Teste publico (https://hunter-demo-26143.eastus.cloudapp.azure.com): /health/ready, /index.html, /assistente.html 200; /analytics/estatisticas 90 dias 200; busca com precos de 04/12; HTTP -> 308. Pergunta real ao assistente dentro do container api da VM: 9,3 s, ferramenta oportunidades, resposta correta.
- Alertas hunter-api-falhas, hunter-api-lenta e hunter-storage-disponibilidade reativados. A VM FICA LIGADA (custo): desligar com docker compose stop no projeto hunter-demo + az vm deallocate -g PROVAP2 -n provap2 e desativar os alertas.
- Pendente (mantido): remover o historico simulado e desligar HUNTER_DEMO_HISTORY depois da apresentacao (local e VM).

## 2026-12-05 - Coleta real de hoje (todas as lojas) e atualizacao local + VM

- Refresh por pagina de todos os 1016 produtos, uma loja por processo (delay 2 s). Pichau e TerabyteShop receberam 403 logo no inicio (o script para no primeiro bloqueio, nada contornado); para elas foi usada a coleta por listagem (collect_peripherals --target 200 --max-pages 10), como em 24/11.
- Amazon: o processo parou no produto 104 com XMLSyntaxError (pagina malformada) e descartou as 58 ofertas lidas. Correcao em scripts/refresh_existing_prices.py: leitura da pagina isolada em page_offers(); qualquer excecao vira status erro_parser_<tipo> e a coleta segue. Amazon refeita em 2 processos paralelos, sem os 46 links que ja redirecionavam para fora da loja ou nao eram reconhecidos.
- Importacao somente de produtos existentes (import_peripherals_report --new-per-store 0), local e na VM (backup /opt/hunter-backups/pre-coleta-20261205.dump): 645 precos reais de 05/12 -- KaBuM 206, Pichau 139, TerabyteShop 119, Amazon 139, Fast Shop 42. Relatorios em local-reports/coleta-20261205 (ignorado) e /opt/hunter-dados/coleta-20261205. Blob temporario apagado apos o uso.
- Sem preco de hoje (continuam com o ultimo preco, simulado de 04/12): indisponiveis/404 (Fast Shop 59), Amazon com redirecionamento/nao reconhecido (~110), e os da Pichau/TerabyteShop fora das listagens.

## 2026-12-05 - Historico demo v2 (realista), analises no padrao dos comparadores e Black Friday

- Pesquisa (fontes citadas ao usuario): Neotrust (Black Friday 2026: e-commerce +4,4%, ticket medio -5,5%, eletronicos/informatica com queda de preco medio), Procons SP/AM/Fortaleza (alerta de "maquiagem"/"metade do dobro"), padrao dos comparadores (Google: faixa tipica dos ultimos ~3 meses; Buscape/Zoom: janelas 40 dias-1 ano; Keepa/camelcamelcamel: degraus, min/max).
- Avaliacao das curvas antigas: o simulado mudava todo dia (99,8% dos pontos, ~1,3%), sem precos psicologicos e com saltos grandes para o preco real. Gerador novo scripts/demo_price_history.py (+ tests/test_demo_price_history.py): degraus ancorados nos precos reais (passa exatamente por eles), finais ,90/,99, preco_cartao na razao real, cenarios desconto_real 40% / maquiagem 20% / sem_desconto 32% / relampago 8% na Black Week (23-30/11). Com autorizacao explicita do usuario, as 19718 observacoes simuladas antigas foram apagadas e regeneradas (backup local-reports/backup-hunter_dev-pre-demo-v2-20261205.dump): 40984 simuladas + reais.
- Analises (data_mining): pontos marcados como simulado; leitura do preco (price_insight: faixa tipica P25-P75, baixo/tipico/alto, minimo/maximo, menor preco do periodo); black_friday (outubro x 2 semanas antes x Black Week; desconto_real / maquiagem / sem_desconto; por loja, dia do menor preco, top descontos e maquiagens) em GET /analytics/black-friday e no /analytics/historico/{id}. estatisticas, agrupamentos e black_friday vetorizados (90 dias, 43 mil linhas: 4,5 s -> 1,3 s; 18,6 s -> 3,9 s; 29,5 s -> 1,1 s).
- Frontend: frontend/assets/js/price-chart.js (SVG local: degraus, faixa tipica, Black Week, coletas reais destacadas, min/max, cursor). Dashboard com secao "Black Friday 2026: o desconto foi de verdade?"; card do produto (buscar) com "Historico e analise de preco"; assistente devolve "graficos" (series do banco dos produtos consultados com estatisticas_produto) e a pagina desenha o grafico abaixo da resposta. O app mobile ainda nao desenha os graficos do assistente (ignora o campo).
- KaBuM 05/12: 36 produtos com queda >40% foram reconsultados; 35 confirmaram o preco baixo (promocao real estendida) e 1 (mouse Rise Mode, 49,99) voltou a 299,99 -- a nova coleta foi importada como observacao real; nada foi apagado.
- APK release (API Azure) gerado em mobile/dist/hunter-mobile-preview.apk (45 MB, assinatura de depuracao).
- Quedas reais maiores que 35% vistas so na coleta seguinte nao sao atribuidas a Black Friday (degrau na vespera da coleta); simulado regenerado de novo: 40984 observacoes; Black Friday local: 549 desconto real (mediana 15,7%), 195 maquiagem, 242 sem desconto.
- Testes: 279 Python OK (81 ignorados de integracao); Ruff e check_quality aprovados; telas renderizadas no Chromium headless sem erros de console.
