# NATALMÁTICO / X-MATHS Challenge — PRD

## Problema original
Aplicação bilingue (PT: NATALMÁTICO / EN: X-MATHS Challenge) de desafios de matemática com tema natalício para crianças (7-12 anos) e professores. Admin edita todos os textos nas duas línguas, ativa efeitos especiais (neve, confetis) e configura toda a UI.

## Stack
- Backend: FastAPI + MongoDB (server.py >3800 linhas), JWT Auth, Object Storage
- Frontend: React + Tailwind/Shadcn, contexto de idioma e settings
- Integrações: Google/Facebook OAuth, SendGrid (emails), Stripe/PayPal/Ifthenpay (pagamentos), Gemini 3.1 (geração de imagem via Emergent LLM Key)

## Componentes-chave
- HeroLogo + HeroLogoEditor, CornerLaptop, SideButtons (Alunos/Docentes/Geral), PromoCard, ChristmasBackdrop
- Admin: AdminSettings, AdminSideButtons; configs em `admin_configs`, `admin_configs_x` (overlay x_overlay), `side_buttons`

## Credenciais de teste
- Admin: admin@natalmatico.pt / Natal2026!
- Professor: prof@escola.pt / Teste123

## Implementado (2026-06-23)
- ✅ Logos Hero PT e EN recriados no estilo X-MATHS (candy 3D, fita arco-íris, estrela), fundo xadrez removido → PNG transparente real (OpenCV/PIL chroma + proteção do logo). Aplicados em `hero_logo.logo_image` (PT) e `hero_logo.logo_image_en` (EN). Validado em PT/EN na homepage.
  - PT: natalmatico/images/ed0b6e0e-3fe9-44e0-9d7c-de89a68b231b.png
  - EN: natalmatico/images/e75f1570-3861-4822-bf72-e2f7d4cf7810.png

## Implementado (2026-06-23 — sessão 2)
- ✅ Logos recriados SEM arco-íris e SEM estrela (apenas o texto candy): PT `9f45807c...`, EN `7b4b1114...`.
- ✅ Estrela passou a ELEMENTO INDEPENDENTE e formatável (imagem própria `a62242d7...`, tamanho, posição X/Y, inclinação, efeito, animação). `star_enabled`/`star_*`.
- ✅ Toggles independentes no HeroLogoEditor: `logo_visible`, `badge_enabled`, `star_enabled`.
- ✅ Posicionamento independente no ecrã: `logo_offset_x/y`, `badge_offset_x/y`, `star_offset_x/y` (estrela em posição absoluta relativa ao centro).
- ✅ Halo/sombra configurável do logótipo (`logo_glow_*`).
- Ficheiros: HeroLogo.jsx, HeroLogoEditor.jsx (reescritos). Verificado PT/EN por screenshot.

- ✅ Estrela com predefinições de posição rápida no Admin (Topo, Topo esq/dir, Sobre o texto, Esquerda, Direita); estrela ancorada ao TOPO do logótipo (consistente entre PT/EN).
- ⚠️ Causa de revert resolvida: uma sessão Admin (Definições X) com estado antigo regrava os caminhos das imagens ao Guardar. Mitigação à prova de falhas: bytes das imagens antigas (ed0b6e0e/e75f1570) substituídos pelos wordmarks. Nota: cache de /api/files é 24h.

## Implementado (2026-06-24 — sessão 3)
- ✅ Efeito de cor animado do HeroLogo agora segue a moldagem: nos moldes por filtro SVG (Onda/Bandeira/Ondulação/Bolha) o `filter` deixa de ser descartado quando há efeito ativo (HeroLogo.jsx — `mainFilter` combina glow + mold.filter).
- ✅ Ícone "Admin" (escudo) removido do cabeçalho público (Header.jsx); mantém-se apenas o botão "Sair" para admins autenticados (desktop e menu mobile).
- ✅ Refactor do AdminSettings.jsx: 1437 → 353 linhas. Blocos extraídos para `src/components/admin/`: AdminBackgroundSection, AdminPromoCard1Section, AdminCountdownSection, AdminContentSection. FONT_OPTIONS movido p/ `lib/fontOptions.js`. Tracking `dirty.current` preservado no pai (setters passados por props). Verificado por testing agent (iteration_17.json — 100%, sem regressão de edição/gravação em /admin/settings e /admin/settings-x).

## Implementado (2026-06-24 — sessão 4)
- ✅ Estilo GLOBAL de botões do site: criado `SiteButton` (src/components/SiteButton.jsx) que herda FORMATO + FONTE + EFEITO dos botões da Home (1.º botão do grupo "Alunos", via `/side-buttons` exposto em `AppContext.buttonStyle`), mantendo a COR própria de cada botão. Aplicado aos CTAs principais: Compete (login/iniciar/diploma), AccountAuth (entrar/criar conta), EnrollTeacher (inscrever turma), QuizComplete (voltar à Home), AccountDashboard (inscrever + descarregar diplomas PDF/ZIP). Botões de pagamento (Stripe/PayPal/MBWay) e botões dentro do jogo mantidos com estilo próprio. Verificado por testing agent (iteration_18.json — 100%, sem regressões).
- ✅ Conta de professor semeada: prof@escola.pt / Teste123.
- ✅ Admin → Botões: adicionada pré-visualização "Estilo global dos botões do site" (data-testid `global-buttons-preview`) que reflete o formato/efeito/letra herdados do 1.º botão "Alunos" (atualiza ao vivo ao editar esse grupo).
- ✅ Verificado (req. 23) o fluxo de geração em lote de credenciais no preview: POST /api/admin/credentials/bulk gera 7 credenciais únicas (HTTP 200) e persiste; credenciais de teste removidas após validação.
- ℹ️ Req. 18 (ecrã "tempo esgotado") já estava implementado: ecrã cinzento neutro + mensagem configurável (`quiz_time_up_message`) + botão discreto "Voltar ao início" (QuizPlay.jsx).

## Implementado (2026-06-24 — sessão 5)
- ✅ Sincronização Home PT → EN com tradução IA: novo endpoint `POST /api/admin/i18n/sync-pt-to-en` + módulo `backend/i18n_sync.py` (Claude sonnet-4-6 via Emergent LLM key). Traduz TODOS os textos `_pt`→`_en` em Definições (base + X), objetos aninhados (promo_card, hero_logo, corner_laptop), botões laterais (label/subtitle/content) e textos i18n (`site_texts`). Copia media não-logo PT→EN (fundo, música, intro). **Preserva o logótipo EN** e PDFs (conteúdo específico do idioma); mantém os links. Botão no Admin → Definições (`data-testid="i18n-sync-btn"`). Testado e2e no preview: 73 campos + 37 textos + 9 botões traduzidos (HTTP 200, ~32s); traduções validadas (ex.: "I WANT TO PRACTISE", "Time's up!", "VISIT THE SHOP").

## Implementado (2026-06-24 — sessão 6)
- ✅ Correção do logo/badge EN vs PT: as imagens dos logos têm rácios diferentes (PT 1094×198 / EN 1049×459); com a `logo_width` partilhada o logo EN ficava ~2× mais alto e o badge deslocava-se. `HeroLogo.jsx` passa a escalar a largura do logo EN para que a sua ALTURA renderizada iguale a do PT (`effWidth = logo_width × enRatio/ptRatio`; flag `logo_en_match_pt`, default on; PT inalterado). Verificado (iteration_19.json): altura EN≈PT (rácio 0.88) e badge na mesma posição relativa nos dois idiomas; 100% pass.

## Implementado (2026-06-24 — sessão 7)
- ✅ "Logótipo principal + Badge (zona central)" agora com definições **independentes PT/EN**: seletor PT/EN no `HeroLogoEditor`; os valores EN ficam em `hero_logo.en` (override sobre o PT). `HeroLogo.jsx` faz merge `base+base.en` no EN; suporte a `star_image_en`. O auto-match de altura EN→PT foi removido (já não faz sentido). EN começa igual ao PT até ser editado.
- ✅ Botões X: tamanho da fonte do **Título independente por idioma** (`title_size` = PT, novo `title_size_en` = EN) no Admin → Botões e no render (`SideButtons.jsx`).
- 🐞 Corrigido bug crítico: `hero_logo` (e `corner_laptop`) faltavam no modelo `SettingsUpdate` do backend → o PUT `/admin/settings` (página base) descartava-os silenciosamente. Adicionados; persistência confirmada.
- Verificado por testing agent (iteration_21.json): 100% backend (3/3) e UI (independência + persistência PT/EN). Nota: o pedido dizia "EN e ES" mas a app só suporta PT/EN — implementado como PT/EN.

## Implementado (2026-06-24 — sessão 8)
- ✅ Fundo da Home EN = PT: no X (home ativo) o `background_image_path_en` estava vazio e caía numa imagem base diferente; definido igual ao PT (`background_image_path`). As restantes definições de fundo (ajuste, posição, blur, zoom, efeito, overlay) são partilhadas, logo aplicam-se igualmente aos dois idiomas. Correção de dados verificada via API (PT==EN).

## Implementado (2026-06-24 — sessão 9)
- ✅ "Logótipo principal + Badge (zona central)" EN passa a usar as MESMAS definições do PT: o X tinha um bloco de overrides `hero_logo.en` divergente (badge_size 16 vs 23, badge_offset_y -300, etc.); removido. Sem `en` override, o EN herda todas as dimensões/efeitos/posições do PT. A imagem EN do logótipo mantém-se (per-idioma). Verificado via API.

## Implementado (2026-06-25 — sessão 10)
- ✅ Responsividade mobile/landscape (iOS/Android, telemóveis/tablets/iPad): `HeroLogo` passou a escalar toda a composição (logo+badge+estrela+offsets) para caber na largura disponível (ResizeObserver + transform scale), eliminando o overflow horizontal. Home com `overflow-x-clip` e padding responsivo; `html/body` com `overflow-x:hidden`. Verificado (iteration_22.json): 0px de overflow em 390×844, 844×390, 360×640, 768×1024, 1024×768 e em /compete e /account; botões empilham em mobile; sem erros de consola.

## Backlog
- P1: QR Code nos Diplomas PDF a apontar para o ranking público
- P1: Emails SMTP/SendGrid — BLOQUEADO (egress/infra do fornecedor; aguarda ação do utilizador)
- P2: Bloquear links diretos de diplomas quando indisponíveis (exceto Admin)
- P2: Área Admin para ver/exportar (CSV) subscritores da Newsletter
- P2: Tornar configuráveis limites de Health & Metrics (latência DB + submissões/min)
- P3: Refactor de server.py em routers modulares; AdminSettings.jsx demasiado grande
