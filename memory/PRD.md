# NATALMÁTICO / X-MATHS Challenge — PRD

## Problema / Visão
Plataforma bilingue (PT/EN) de concursos de matemática para crianças (7–12 anos) e professores, com tema natalício, efeitos especiais, backoffice totalmente editável, diplomas em PDF, rankings, pagamentos e emails.

## Stack
- Backend: FastAPI + MongoDB (`/app/backend/server.py`, monolito >3900 linhas)
- Frontend: React + Tailwind + Shadcn (`/app/frontend/src`)
- Auth: JWT custom (admin) + contas teacher/parent
- Integrações: Emergent LLM Key (tradução IA PT→EN), Google/Facebook OAuth, SendGrid/SMTP, Stripe/PayPal/Ifthenpay
- PDF: reportlab + qrcode + PyMuPDF

## Credenciais de teste
Ver `/app/memory/test_credentials.md`.

## Implementado (histórico recente)
- Home 100% responsiva (HeroLogo com ResizeObserver), SideButtons globais, tradução IA PT→EN, logo/tipografia independentes PT/EN.
- QuizPlay otimizado para landscape mobile (media queries `[@media(max-height:520px)]`) — VALIDADO (2026-06-25).
- **QR Code nos diplomas PDF** (2026-06-25): QR aponta para `{SITE_URL}/results?quiz={quiz_id}`; configurável no Admin (Definições → Diplomas → bloco "QR Code → ranking público": visível, X, Y, tamanho, legenda PT/EN). Página Resultados pré-seleciona o concurso via `?quiz=`. Implementado em `diploma.py` (`_make_qr_png`, `_resolve_qr`), `server.py` (`_diploma_qr`, settings `diploma_qr_caption_pt/en`), `AdminContentSection.jsx`, `Results.jsx`.
- **7 pedidos UI/Admin da Mensagem 582** (2026-06-26) — todos verificados (testing agent iteration_24, 100%):
  - Botão "SUBSCREVER" do rodapé agora usa o `SiteButton` global (formato/efeito/fonte herdados; cor configurável). (`Footer.jsx`)
  - Novas posições da Contagem Decrescente: `above_alunos`, `above_docentes`, `above_laptop`, `above_loja`, `above_bottom_box`. (`AdminCountdownSection.jsx`, `SideButtons.jsx`, `Home.jsx`)
  - Popup de vídeo: clicar no portátil abre lightbox grande (YouTube/vídeo). Config `screen_popup_enabled`. (`CornerLaptop.jsx`, `CornerLaptopEditor.jsx`)
  - Secção Admin "Rodapé & Newsletter": contactos, redes sociais, copyright, newsletter (título/subtítulo), botão Subscrever (label PT/EN + cor via ColorSelect), e toggles + URLs editáveis dos links legais (Termos, Privacidade, Livro de Reclamações). (`AdminSettings.jsx`)
  - Novos campos backend + defaults: `footer_terms_enabled/url`, `footer_privacy_enabled/url`, `footer_reclamacoes_enabled`, `footer_subscribe_label_pt/en`, `footer_subscribe_color`. (`server.py`)
  - Reorganização dos separadores do Admin em secções: GERAL, CONCURSO, APARÊNCIA, COMUNICAÇÃO, FERRAMENTAS. (`AdminLayout.jsx`)
- **Refatoração modular do backend** (2026-06-26) — `server.py` de **4072 → ~173 linhas** (entrypoint fino), zero alterações de comportamento, **110/110 rotas preservadas** (verificado por diff), testing agent 32/32 testes de regressão. Nova arquitetura:
  - `core.py`: env, logger, cliente Mongo, `db`, router partilhado `api` (prefix `/api`), helpers base (`_now_iso`, `_gen_id`, `_clean`, `_ensure_admin`, `_send_email`) e constantes `DIPLOMA_CATEGORIES`/`CATEGORY_DEFS`.
  - `models.py`: modelos Pydantic partilhados.
  - `routers/`: auth, accounts, quizzes, questions, uploads, credentials, test_zone, play, rankings, texts, settings (`get_settings`/`_base_settings`), site_config (settings admin + config export/import + i18n sync), buttons, email, diplomas, enrollments_payments (inscrições + Stripe/PayPal/Ifthenpay + poller), smtp_config, newsletter, email_logs, diploma_configs, health.
  - `server.py`: cria `FastAPI`, importa todos os routers (regista rotas no `api`), startup (seed admin/textos/botões, índices DB, poller Ifthenpay), CORS, `include_router`.
  - Cross-imports (sem ciclos): `play → diplomas._ranking_and_score`; `test_zone`/`enrollments_payments → credentials._gen_unique_credential`; vários → `settings.get_settings`; `payments → enrollments` (mesmo módulo).
- **Lint `ruff` no fluxo** (2026-06-26): `/app/backend/ruff.toml` com `select=["F"]`. `F821` (nome indefinido) apanha imports cross-module em falta ANTES de darem 500 em runtime. Apanhou e corrigiu ~11 imports latentes que a regressão não detetou (`logger`, `os`, `HTTPException`, `_gen_id`, `_now_iso`, `_ensure_admin`, função `list_credentials`) + limpeza de 26 imports não usados. `ruff check .` → tudo verde; suite de regressão 32/32 OK. Comando: `cd /app/backend && ruff check --select F .` (autofix: `--fix`). NOTA: `requirements.txt` tem um conflito PRÉ-EXISTENTE emergentintegrations==0.2.0 vs litellm 1.80.0 que faz a resolução do pip falhar em qualquer edição (pacotes já instalados no pod, app corre normal) — a rever em separado.
- **Separador "Aparência do Quiz"** (2026-06-26): novo separador Admin (`/admin/quiz-appearance`, secção APARÊNCIA) com **pré-visualização ao vivo** e 3 sliders globais — tamanho da imagem (20–100% da largura), texto da pergunta (12–48px), texto das respostas (12–36px). Settings `quiz_image_width_pct`(70), `quiz_question_text_px`(22), `quiz_answer_text_px`(16) em `_base_settings`; guardados via `/admin/settings_x`. `QuizPlay.jsx`: imagem ocupa janela grande mantendo a proporção original (`width:pct%`, `object-contain`, `max-height:78vh`), texto/botões em px. Presets antigos (sm/md/lg/xl) substituídos por nota a remeter para o novo separador. Ficheiros: `pages/Admin/AdminQuizAppearance.jsx` (novo), `pages/QuizPlay.jsx`, `App.js`, `AdminLayout.jsx`, `components/admin/AdminContentSection.jsx`, `routers/settings.py`.

- **Layout QuizPlay proporção 2:11:5** (2026-06-26): grid `lg:grid-cols-[2fr_11fr_5fr]` (18 unidades — 2: Tempo/contagem, 11: Imagem, 5: Pergunta/respostas). Container `min-h-screen lg:h-screen` em flex-col; grid `flex-1` com `lg:items-stretch`. Imagem ocupa altura máxima da coluna central (`lg:h-full`, `object-contain`, fallback `max-h-[78vh]`). Coluna de respostas compacta com `lg:overflow-y-auto`. Removido `quiz_image_width_pct` do QuizPlay (a imagem agora maximiza dentro das 11 unidades). Ficheiro: `pages/QuizPlay.jsx`.

- **Fix: logótipo EN não aparecia no admin** (2026-06-27): causa raiz — as chaves dedicadas por idioma (`logo_image_en`, `badge_image_en`, `star_image_en`, `badge_en`/`badge_pt`) são gravadas no nível de topo de `hero_logo` (via `uploadHL`/`setHL`), mas eram LIDAS através de `c` (que faz merge de `hero_logo.en`). O botão "Remover" em modo EN gravava `''` dentro de `hero_logo.en.logo_image_en`, que passava a sobrepor (shadow) o valor real do topo → thumbnail/preview vazios e logótipo EN ausente na home. Correção: ler estas chaves dedicadas sempre de `base` (topo) em `HeroLogo.jsx` (logoPath/badgeImg/badgeText/star) e em `HeroLogoEditor.jsx` (thumbnails + botões "Remover" passam a usar `setHL` no topo). Limpeza de dados obsoletos `hero_logo.en.logo_image_en` na coleção `settings`. NOTA: o doc `settings` repolui ocasionalmente `en.logo_image_en=''`, mas o fix torna-o irrelevante (leitura ignora `en` para chaves dedicadas).

- **3 novas funcionalidades** (2026-06-27) — testadas (testing agent iteration_26, sem problemas críticos):
  - **Separador "Definições principal"** (vazio): novo item no menu GERAL → `/admin/main-settings` (`AdminMainSettings.jsx`, rota em `App.js`, ícone `SlidersHorizontal` em `AdminLayout.jsx`). Placeholder à espera de campos a definir pelo utilizador.
  - **Perguntas ativas/inativas + importar de outro quiz** (`AdminQuestions.jsx`, `routers/questions.py`, `models.py`): cada pergunta tem toggle Ativa/Inativa (PUT `/admin/questions/{id}` {active}); só perguntas ativas entram no jogo (`GET /quizzes/{id}/questions?active_only=true`, filtro `{'active':{'$ne':False}}` — legado conta como ativo). QuizPlay passou a usar `?active_only=true`. Botão "Usar pergunta de outro quiz" abre modal que lista quizzes/perguntas e copia (cópia independente) via `POST /admin/quizzes/{id}/questions/import` (modelo `QuestionImport`). Form de pergunta tem checkbox "Pergunta ativa" (default true).
  - **Aparência do Quiz — disposição das 3 áreas** (`AdminQuizAppearance.jsx`, `QuizPlay.jsx`, `App.css`, `routers/settings.py`): 3 sliders (1–16) para proporções das áreas 1/2/3 (Tempo · Imagem · Pergunta/respostas), botão repor 2:11:5, e toggle "Centrar verticalmente as áreas 1 e 3". Settings: `quiz_col_left`(2), `quiz_col_center`(11), `quiz_col_right`(5), `quiz_side_vcenter`(false). QuizPlay usa classe `.quiz-play-grid` com `--quiz-cols` (1 coluna no mobile, fr configurável em lg) e `lg:justify-center` condicional nas áreas 1 e 3. Esquema visual ao vivo no separador (`layout-schematic`).

- **Bloco hero principal configurável** (2026-06-27) — separador "Definições principal" implementado (testing agent iteration_27, 6/6 fluxos OK). Bloco NOVO e independente na Home (`MainHero.jsx`, settings key `main_hero`, default `{enabled:false}` em `_base_settings`), renderizado em `Home.jsx` quando `main_hero.enabled`. 6 elementos com controlo independente em `AdminMainSettings.jsx`: título superior, título principal linha 1 e 2, texto (multilinha), botão 1 e botão 2. Cada elemento: texto PT/EN, mostrar/ocultar, fonte, tamanho, cor, efeito (`promo-card-fx-*`), alinhamento e posição X/Y. Botões ainda: cor de fundo, forma (pílula/arredondado/retângulo), ícone, e ação ao clicar — `route` (página interna), `link` (URL) ou `popup` (vídeo YouTube/MP4 embebido ou texto PT/EN). Editor tem pré-visualização ao vivo (PT/EN) e guarda via `PUT /admin/settings_x {main_hero}`. NOTA: bloco vem desativado por defeito (não duplica o hero atual); ativar no toggle quando configurado.

- **Faixa de botões + imagens laterais** (2026-06-27) — extensão do bloco "Definições principal" (testing agent iteration_28, 6/6 fluxos OK). Abaixo do hero: imagem decorativa esquerda + grelha de botões (nº de colunas 1–4 configurável, botões ILIMITADOS) + imagem decorativa direita. `MAIN_HERO_DEFAULTS` ganhou `band_show`, `btn_columns`, `buttons[]` (cada botão: título/subtítulo PT/EN, cor de fundo, cor de texto, ícone, ação route/link/popup) e `left_img/right_img` (+ `_show/_w/_x/_y`). Render em `MainHero.jsx` (componente recebe `backendUrl`); editor em `AdminMainSettings.jsx` com upload de imagens (`POST /admin/upload`), CRUD de botões e slider de colunas. Render na Home confirmado igual ao anexo (3 colunas: VOU PARTICIPAR / REGULAMENTO / INSCRIÇÕES). Vem desativado por defeito.

- **Imagem principal do hero (2 colunas)** (2026-06-27): o bloco "Definições principal" passou a hero de 2 colunas — texto à esquerda e uma **imagem principal** à direita (`main_img` + `main_img_show/_w/_x/_y`), renderizada ACIMA da faixa de botões (pedido do utilizador: logótipo Santa "à esquerda" devia subir para cima dos botões). `MAIN_HERO_DEFAULTS.max_width` passou a 1080. Controlos de upload/largura/posição em `AdminMainSettings.jsx` (`mh-main-img`). Render confirmado por screenshot (texto + imagem Santa lado a lado, botões por baixo).

- **Cor por letra + fonte Anton no título** (2026-06-27): linhas 1 e 2 do título principal (`MainHero`) suportam **cor independente por letra** (arrays `l1_colors_pt/_en`, `l2_colors_pt/_en`, aplicadas por índice no idioma ativo; fallback para a cor base). Predefinições como no anexo: NATALMÁTICO verde, CONCURSO vermelho (#C1121F), 2025 dourado (#C8A24B). Fonte predefinida `anton` (Anton, condensada/bold) adicionada ao `index.css` (`.font-anton` + import Google Fonts) e às fontes do editor. Editor de cor por letra em `AdminMainSettings.jsx` (`mh-l1-lettercolors`/`mh-l2-lettercolors`) com inputs de cor por caractere e botão "Limpar (cor única)". Render confirmado na Home.

- **Secção "Sobre o concurso" (bloco repartido)** (2026-06-27): novo bloco abaixo da faixa de botões no separador "Definições principal" (`MainHero.jsx` componente `About` + controlos em `AdminMainSettings.jsx`). Layout dividido: coluna de texto à esquerda (rótulo com estrela editável, título multilinha, parágrafo, botão com ação route/link/popup) + grelha de cartões à direita (nº colunas 1–4, cartões ILIMITADOS — cada um com imagem upload + título + descrição PT/EN). Todos os textos editáveis PT/EN; cores configuráveis (fundo do painel, título, parágrafo, botão, fundo/título/texto/barra dos cartões). Keys em `MAIN_HERO_DEFAULTS`: `about_show`, `about_bg`, `about_max_width`, `about_label_*`, `about_title_*`, `about_text_*`, `about_btn_*`, `about_cols`, `about_card_*`, `about_cards[]`. Guarda via `PUT /admin/settings_x {main_hero}`. Vem desativado por defeito (`about_show:false`). Render confirmado por screenshot — idêntico ao anexo (label SOBRE O CONCURSO, título "Aprender, praticar e divertir!", 4 cartões: DESAFIOS DIVERTIDOS / APRENDIZAGEM ATIVA / TRABALHO EM EQUIPA / PRÉMIOS E RECONHECIMENTO).

- **Faixa de informação (banda verde)** (2026-06-27): nova secção abaixo do bloco "Sobre o concurso" no separador "Definições principal" (`MainHero.jsx` componente `InfoStrip` + controlos em `AdminMainSettings.jsx`). Banda verde escura horizontal com itens ILIMITADOS (nº colunas 1–4) — cada item: ícone (lucide via `BUTTON_ICONS`) + título + descrição PT/EN — e uma seta CTA circular à direita (ação route/link/popup). Cores configuráveis: fundo, ícones/setas, títulos, descrições; fonte dos títulos. Keys em `MAIN_HERO_DEFAULTS`: `strip_show`, `strip_bg`, `strip_max_width`, `strip_icon_color`, `strip_title_color`, `strip_title_font`, `strip_text_color`, `strip_cols`, `strip_cta_*`, `strip_items[]`. Predefinições: INSCRIÇÕES ABERTAS / PARTICIPA E GANHA / DÚVIDAS?. Vem desativada por defeito (`strip_show:false`). Render confirmado por screenshot — idêntico ao anexo.

- **Cores predefinidas nos botões da faixa** (2026-06-27): paleta de 8 cores natalícias (`BAND_PRESETS`) em `AdminMainSettings.jsx` — swatches por botão (aplica `bg`+`color`), botão "Aplicar paleta a todos" (cicla a paleta) e legenda das cores. Os 6 botões existentes na faixa foram recoloridos em conformidade (script DB direto: verde/vermelho/dourado/azul-petróleo/azul-céu/roxo).

- **Alinhamento da coluna de texto "Sobre o concurso"** (2026-06-27): adicionados 2 controlos em `AdminMainSettings.jsx` — "Alinhar coluna" (`about_align`: esquerda/centro/direita, afeta rótulo+título+parágrafo+botão via `alignItems`/`textAlign`) e "Alinhar parágrafo" (`about_text_align`, sobrepõe-se ao alinhamento da coluna só no parágrafo). Aplicado em `MainHero.jsx` (`flexAlign`).

- **Flash azul/escuro no splash de entrada — correção definitiva** (2026-02-23): `IntroSplash.jsx` passa a forçar `overlayColor = '#ffffff'` independentemente do valor guardado em `settings.intro_overlay_color` (produção tinha `#212121`, outros histórico `#050a19`/`#0B1D3A`). `AdminEffects.jsx`: input `type="color"` do campo "Cor de fundo do overlay" fica `disabled` com `value="#ffffff"` e label a 60% opacidade + `title` explicando que a cor é branca por pedido do utilizador e que a opacidade continua a controlar visibilidade. Smoke test mobile (390px) em preview confirma `getComputedStyle(splash).background = rgba(255,255,255,0.45)` — sem fundo escuro no primeiro paint.

- **Harmonização cromática do cabeçalho e rodapé** (2026-06-27): `Header.jsx` e `Footer.jsx` alinhados à paleta do bloco "Definições principal"/MainHero (verde #1B5E3A, vermelho #C1121F, dourado #C8A24B, navy #0B1D3A). Header: pills de idioma planas (`bg-[#1B5E3A]`, removida sombra 3D `shadow-[0_3px_0_...]`), ícones nav Início/Ranking ativos verdes, hovers verde/dourado/vermelho, logótipo fallback verde (antes coral #FF6B6B), ticker dourado (antes #FFD93D). Footer: títulos secções em dourado #C8A24B (antes #FFD93D amarelo e #FF4D8D rosa), bullets/hover/foco a dourado.

## Backlog (prioridade)
- [DONE 2026-02-12] Admin: separador unificado "Inscrições & Pagamentos"; pagamentos online marcam automaticamente como pago, credenciais só são enviadas manualmente.
- [DONE 2026-07-31] Textos do Site (i18n) formatáveis: editor WYSIWYG (bold/italic/sublinhado/tamanho/cor/listas/link/alinhamento) em Admin→Textos PT/BR/EN; render sanitizado (DOMPurify) via RichText/tHtml. Ver CHANGELOG.
- [DONE 2026-07-08] PT-BR Fase 2: edição BR em todo o admin (hero/definições, quizzes, perguntas, emails, diplomas) + render no site com fallback PT. Ver CHANGELOG.
- [P1] Emails SMTP/SendGrid: bloqueado por egress do servidor (aguarda ação do utilizador).
- [P2] Bloquear acesso direto a PDF/PNG de diplomas quando `diplomas_available=false` (Admin mantém acesso).
- [P2] Área Admin para ver/exportar (CSV) subscritores da newsletter.
- [P2] Limites de Saúde/Métricas configuráveis no Admin (latência ping DB, submissões/min).
- [P3] Refatorar `server.py` em routers modulares.

## Arquitetura chave
- DB: `admin_configs` (base), `admin_configs_x` (overrides visuais), `quizzes`, `questions`, `participations`, `credentials`, `diploma_configs`.
- Diplomas: `_build_diploma` (individual), `_teacher_entries` + `generate_diplomas_pdf` (turma), `/api/diploma/preview` (amostra).

- **CC editável no email de Segunda Vida** (2026-12-07): campo "Email em CC (cópia)" em Admin → Classificações → Email de Segunda Vida. Guardado em `email_templates.cc` (chave `second_life_retake`), predefinição `natalmatico@eudactica.com`, vazio = sem CC, validação de formato no backend. "Repor original" não apaga o CC. Usado em `_send_retake_emails` (individual e em massa). ID do projeto: Cristianismo.

## 2026-12-07 Nome do site editável (marca)
- Admin → Dashboard → card "Nome do site" (PT / BR opcional / EN) grava a site text `app_name` (PUT /admin/texts).
- Backend `brand.py`: cache do nome (refrescada no arranque, em cada `_load_texts` e ao guardar). `brand.apply()` troca NATALMÁTICO/NATALMATICO/Natalmático (PT/BR) e "X-MATHS Challenge" (EN) pelo nome configurado — aplicado em `core._send_email` (todos os emails, incl. templates guardados), teste SMTP, email de diploma, título do diploma (v1), alertas perf, descrições Stripe/PayPal/ifthenpay (`ascii_brand`).
- Frontend `lib/brand.js` `brandName(texts, lang)`: Back Office (sidebar, login, dashboard), textos de partilha de diploma e convite em Resultados.
- Não altera: remetente "From" das contas SMTP, textos de conteúdo já editáveis (hero, regras, termos), imagens de diplomas v2.

## 2026-12-07 Contas de email no admin (separação do Natalmático)
- Contas SMTP/SendGrid já eram configuráveis em Admin → Emails (DB vence ENV).
- Envio de diplomas por email (`/admin/quizzes/{id}/send-diplomas`) passou a usar `core._send_email` (contas do admin, SendGrid/SMTP, rodapé, registo) em vez de ENV SMTP direto.
- CC da confirmação de inscrição agora editável: `email_templates.cc` de `enrollment_confirmation` (default ENV ENROLLMENT_CC_EMAIL / natalmatico@eudactica.com). Campo CC no editor de templates para enrollment_confirmation e second_life_retake.
- Admin "O meu acesso" (/admin/access): GET/PUT /api/admin/access; seed ENV ignorado quando credentials_managed_in_app=true.
- Remetente: `email_service.branded_sender` segue o nome do site; preview POST /api/admin/brand/preview.

## 2026-12-07 Tema "Olimpíada" (cristianismo adaptado a olimpíada juvenil, sem elementos religiosos explícitos)
- Referências: caderno de apoio (azul-céu #3FA0D8, azul #10609F, laranja #F08A1C, âmbar #F2A93B, sálvia #6FAF80, creme #FBF6EC; títulos arredondados condensados) e layout do site em produção natalmatico.eudactica.com.
- Fontes: `--font-display` Dosis, `--font-body` Lexend (index.css). `.font-fredoka`/`.font-nunito` passam a usar estas variáveis. Novas classes `.font-dosis`, `.font-lexend` (+ opções no editor Definições principal).
- Cores natalícias substituídas em componentes/páginas públicas (script de remapeamento; admin mantido). Paleta de botões `olimp_*` em ClayCard.
- Novo efeito `LightEffect` (partículas de luz a subir) — settings `light_motes_enabled`, `light_motes_count`; toggle em Admin → Efeitos. Neve/nevão/luzes/estrelinhas desligados.
- Gradiente `olimpiada` (default) em ChristmasBackdrop; sublinhado pontilhado no StylizedLogo; emojis 🎄 → ⭐.
- Imagens geradas (emblema com louros+livro, 2 jovens laterais, 4 cartões, fundo céu/colinas) carregadas em storage preview `natalmatico/images/...`.
- Dados: `backend/scripts/apply_olimpiada_theme.py` aplica o tema (main_hero estilo produção, ticker, header logo, footer, fundo, efeitos, desativa botões fixos antigos). Backup em settings `backup_pre_olimpiada`; `--restore` repõe overlay.
- Header: título da marca vazio → usa nome do site (Dashboard).

## 2026-12-07 Diploma do tema + Ecrã de entrada animado
- Diploma v2: modelo "Olimpíada" (moldura creme, bordo azul duplo, louros dourados, emblema no topo) em `natalmatico/images/571ceb43-...jpg` aplicado aos 4 níveis × PT/BR/EN por `backend/scripts/apply_olimpiada_diploma.py` (doc `site_config._id=diploma_v2`; backup `diploma_v2_backup_pre_olimpiada`; `--restore`). Campos: DIPLOMA/CERTIFICATE, NÍVEL {tier} (cor por nível), Atribuído a, {nome}, {escola}, linha quiz/tempo/classificação. Selo/assinatura em y=-72. `enabled` não é alterado.
- Fontes PDF novas em backend/fonts: Dosis ExtraBold/SemiBold, Lexend Regular/SemiBold (AVAILABLE_FONTS keys dosis-extrabold, dosis-semibold, lexend, lexend-semibold).
- Intro: efeito de entrada `olimpiada` (components/OlimpIntroStage.jsx + CSS App.css): fundo creme→céu, raios a rodar, halo a pulsar, emblema com brilho dourado + reflexo recortado à forma (mask-image), partículas de luz, nome do site + subtítulo (intro_show_title, intro_subtitle_pt/en), botões de idioma com cores do tema, saída com clarão. Opção em Admin → Efeitos (+ pré-visualização).
- apply_olimpiada_theme.py agora grava tudo exceto main_hero no doc base (para as páginas do admin funcionarem) e ativa a intro olimpíada com seleção de idioma.

## 2026-12-07 Logo oficial "Olimpíada de Cristianismo — Online"
- Logo do utilizador (fundo removido) em storage: 700px `natalmatico/images/b0638c30-...png` (hero, intro), 256px `natalmatico/images/033af37b-...png` (cabeçalho, Back Office). Favicons/PWA icons em frontend/public substituídos.
- Diploma v2 template recomposto com o logo: `natalmatico/images/631727b5-...jpg`; título DIPLOMA y=36.5 size 56.
- Intro: intro_show_title=false (o logo já tem o nome).
- Back Office: novo `components/SiteLogoMark.jsx` (usa header_logo_path) na sidebar, topo mobile e login (fundo do login azul #10609F).

## 2026-12-07 Nome oficial
- site_text app_name = PT/BR "Olimpíada de Cristianismo", EN "Christianity Olympiad" (preview DB). Emails/remetente/diplomas/pagamentos seguem via brand.py.
- index.html title/description/og + manifest.json atualizados; Header define document.title = nome do site (dinâmico).

## 2026-12-07 Idiomas ativos
- Settings base `active_langs` (subset ordenado de pt/br/en, ≥1, validado no backend em PUT /admin/settings e /admin/settings_x) + `default_lang`.
- Admin → Definições: cartão "Idiomas ativos" (data-testid active-langs-card, active-lang-pt/br/en, default-lang-select).
- AppContext: `activeLangs`, `defaultLang`; idioma inativo (guardado, /en, /br…) → idioma principal. Header filtra pílulas (esconde seletor se ≤1). Intro: passo de idioma só se >1 ativo; com 1 variante PT ativa, "Português" escolhe-a direto; EN escondido se inativo.

## 2026-12-07 Exportar / importar quizzes
- backend/routers/quiz_transfer.py: GET /api/admin/quizzes/export?ids= (todos se vazio), GET /api/admin/quizzes/{id}/export, POST /api/admin/quizzes/import (multipart file). Formato JSON "olimpiada-quiz-export" v1 com quiz (sem id/question_ids), perguntas e ficheiros referenciados (paths `natalmatico/...`) em base64.
- Import cria SEMPRE cópia nova: novos ids, novos paths de ficheiros (db.files registado), nome com " (importado)" se já existir, `active=false`, order no fim.
- Admin → Quizzes: botões "Exportar todos", "Importar" e "Exportar" por linha.
- Duplicar quiz: POST /api/admin/quizzes/{id}/duplicate — copia quiz + perguntas (novos ids, imagens partilhadas), nome " (cópia)"/" (cópia 2)", inativo, mesma ordem. Botão "Duplicar" por linha.
- Exportar selecionados: caixas de seleção por quiz + "selecionar todos"; botão "Exportar selecionados (N)" usa ?ids=.
- Limpeza ao eliminar: routers/quiz_bulk.py — GET /admin/quizzes/{id}/delete-preview (perguntas exclusivas/partilhadas, imagens exclusivas), DELETE /admin/quizzes/{id}/purge (apaga quiz + perguntas só dele + marca ficheiros só dele is_deleted). Imagem "exclusiva" = não referida noutros quizzes/perguntas/settings/site_config/site_texts/botões/email_templates.
- Ações em massa: POST /admin/quizzes/bulk {ids, action: activate|deactivate|delete, purge}; quizzes com Segunda Vida pendente são ignorados (skipped) e a limpeza calcula-se só sobre os eliminados.
- UI: diálogo de eliminação (quiz-delete-dialog, quiz-delete-purge, quiz-delete-confirm) com resumo; barra de seleção (quizzes-bulk-bar: Ligar/Desligar/Eliminar/Limpar seleção).
- Reordenar quizzes: PUT /api/admin/quizzes-order {ids} (order = posição; não listados ficam depois). UI: pega (quiz-drag-<id>) para arrastar linhas (HTML5 DnD, só ativa ao carregar na pega) + setas quiz-up/quiz-down na coluna Ordem; guarda automaticamente.
- Reordenar perguntas: AdminQuestions com pega q-drag-<id> (HTML5 DnD) + setas q-up/q-down; usa PUT /admin/quizzes/{id}/questions/reorder.
- Export inclui também kind:'quizzes' e original_filename (compatível com o importador do site NATALMÁTICO original).

## 2026-12 — Questões por jogo
- Quiz field questions_count (0=all). Public /api/quizzes/{id}/questions draws random sample (random order) when more questions are associated; only drawn images preload.

## 2026-12 — Inscrição multi-categoria
- /enroll lists all active competition quizzes with a student count each; class name removed (class_name=school). Submit items[] -> one enrollment per category sharing group_id; payment amount/fulfil/confirm/mark-pending act on whole group; payment page + admin payments list show group.
