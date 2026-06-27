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

## Backlog (prioridade)
- [P1] Emails SMTP/SendGrid: bloqueado por egress do servidor (aguarda ação do utilizador).
- [P2] Bloquear acesso direto a PDF/PNG de diplomas quando `diplomas_available=false` (Admin mantém acesso).
- [P2] Área Admin para ver/exportar (CSV) subscritores da newsletter.
- [P2] Limites de Saúde/Métricas configuráveis no Admin (latência ping DB, submissões/min).
- [P3] Refatorar `server.py` em routers modulares.

## Arquitetura chave
- DB: `admin_configs` (base), `admin_configs_x` (overrides visuais), `quizzes`, `questions`, `participations`, `credentials`, `diploma_configs`.
- Diplomas: `_build_diploma` (individual), `_teacher_entries` + `generate_diplomas_pdf` (turma), `/api/diploma/preview` (amostra).
