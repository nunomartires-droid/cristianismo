# NATALMÁTICO / X-MATHS Challenge — PRD

## Problem Statement
Christmas-themed math quiz platform for kids 7-12. Bilingual (PT/EN). All site texts editable by admin. Toggleable Christmas effects (snow, confetti, lights). Public area: training quizzes (no auth), competition quizzes (with credentials), rules, results. Teacher class-enrollment + diploma generation deferred to phase 2.

## User Personas
- **Student (Trainer)** — plays training quizzes anonymously, for fun/practice.
- **Student (Competitor)** — logs in with credential, registers name + school, plays competition quiz, time + penalties scored.
- **Teacher** — reads rules; enrolls class (phase 2); generates student diplomas (phase 2).
- **Admin** — full back-office: quizzes, questions, credentials, results, site texts (PT/EN), effects/settings.

## Core Requirements (static)
- Bilingual PT/EN with admin-editable strings (DB-driven).
- Quizzes: training & competition; CRUD; ordering; activate/deactivate.
- Questions: image (object storage) + text + 5 options + correct + max_time + penalty.
- Competition mechanic: per-quiz credentials (single + bulk), randomized question order, time + penalty scoring, ranking.
- Training mechanic: open access, no leaderboard required.
- Public rankings (Top-N configurable, optional school display).
- Admin: JWT auth (admin@natalmatico.pt / Natal2026!) seeded on startup.
- Effects toggleable: snow, confetti, lights.

## Tech Stack
- Backend: FastAPI + Motor (MongoDB), bcrypt + PyJWT, Emergent Object Storage.
- Frontend: React + react-router + Tailwind + Shadcn (admin) + lucide-react + canvas-confetti + sonner.
- Hosting: Emergent preview (Kubernetes ingress).
## Feature — 18 Jun 2026: Login social + contas de professor/encarregado (Fase 0 concluída) ✅
- **Sistema de contas professor/encarregado** (email/password + JWT próprio): `POST /api/account/register|login`, `GET /api/account/me`. Coleção `accounts`. Página `/account` (entrar/criar) + `/account/dashboard` (protegida). Ícone de conta no Header. Pré-preenchimento do formulário de inscrição (/enroll) com dados da conta.
- **Segurança RBAC:** `auth.py` agora inclui `role` no JWT; `get_current_admin` exige role=admin (default p/ tokens antigos), novo `get_current_account` exige role teacher/parent. Tokens de conta NÃO acedem ao admin (403) e vice-versa. Testado: backend 14/14 pytest, frontend 100% (iteration_15.json).
- **Botões sociais (Google/Facebook/Apple)** renderizados como placeholders "(brevemente)" em `SocialAuthButtons.jsx` — aguardam credenciais.
- **Plano faseado restante:** Fase 1 Google (playbook verificado obtido; precisa Client ID+Secret do utilizador + redirect URIs `…/auth/google` nos 2 domínios) → Fase 2 Facebook/Instagram → Fase 3 Apple (Team ID, Services ID, Key ID, .p8; Return URLs `…/auth/apple/callback`). Sem domínio personalizado por agora.



## 📌 BACKLOG / IDEIAS GUARDADAS (relembrar ao utilizador)
- **[GUARDADO 18 Jun 2026 — a pedido do utilizador]** Tornar os **limiares de alerta** da página Health & Métricas **configuráveis no Admin** (latência da BD em ms + submissões/min para os estados Atenção/Sobrecarga). Ajustar à capacidade real do servidor depois de a Emergent confirmar as specs de produção (pico de Dezembro ~2000 utilizadores). Atualmente os limiares estão fixos no código: ping 100/300ms; ritmo 200/500 submissões/min (ver `AdminMetrics.jsx` constantes PING_WARN/PING_CRIT/RATE_WARN/RATE_CRIT).
- 🔵 QR Code nos diplomas PDF → ranking público
- 🔵 Bloquear links diretos de diplomas quando indisponíveis (Admin bypassa)
- 🔵 Exportar (CSV) subscritores da newsletter no Admin


## Implemented (Feb 2026)
- ✅ Backend JWT auth + admin seeding.
- ✅ Quizzes CRUD (admin + public list).
- ✅ Questions CRUD with image upload to Object Storage.
- ✅ Competition credentials (single + bulk + bulk delete).
- ✅ Compete login → register participant → submit result → ranking.
- ✅ Site texts (PT/EN) i18n DB + admin editor; default texts seeded.
- ✅ Settings (snow/confetti/lights, ranking Top-N, school visibility).
- ✅ Public pages: Home (5 CTAs), Train, Compete (login + name/school), QuizPlay, QuizComplete with confetti, Results (with selector), Rules, Enroll placeholder.
- ✅ Admin back-office: Login, Layout/sidebar, Dashboard, Quizzes, Questions, Credentials, Results (CSV export), Texts, Settings.
- ✅ Snow effect (CSS particles) + canvas-confetti on completion.
- ✅ Language switcher PT/EN in header.
- ✅ End-to-end tested (20/20 backend, frontend smoke 100%).

## Implemented (Jun 2026) — Fase A (Quiz Core) ✅
- ✅ Per-quiz global time limit (`global_time_seconds` on quiz; admin "Tempo total" field + Tempo column).
- ✅ Removed per-question time limit (per-question penalty kept).
- ✅ Questions accept fewer than 5 options (min 2 non-empty; correct must be non-empty); admin option inputs optional.
- ✅ Public `GET /api/quizzes/{id}` endpoint.
- ✅ QuizPlay full redesign: dedicated full-screen UI (no Header/Footer), single global countdown, color-coded time bar (green <50% / yellow 50-80% / red >80% elapsed).
- ✅ Visual feedback: wrong option → red + disabled, correct → green + auto-advance (~0.65s).
- ✅ Time-up overlay with configurable message (default "O tempo terminou!") + "Ver resultado".
- ✅ Exit button + confirmation modal, all texts configurable PT/EN (Sair / Continuar / Desistir / confirm).
- ✅ Admin Settings "Jogo / Quiz" section: question font size, image size, time-up & exit modal texts.
- ✅ Tested: 30/30 backend pytest, frontend E2E 100%.

## Implemented (Jun 2026) — Fase B (Credentials & Backoffice) ✅
- ✅ Generated usernames = exactly 8 numeric digits; passwords = exactly 4 numeric digits (single + bulk).
- ✅ Manual credential creation validates format (^\d{8}$ / ^\d{4}$) and rejects duplicate username within quiz.
- ✅ Bulk generation ensures unique usernames within a quiz.
- ✅ Admin Results: added Utilizador (username) column + Quiz Name in header; CSV export includes quiz + username.
- ✅ Backend `admin_results` enriches rows with quiz_name_pt/en.
- ✅ Tested: 38/38 backend pytest, frontend E2E 100%.
- Note (minor, deferred): Admin Results/Credentials UI is PT-only (no EN locale switch); credential passwords shown plaintext for admin handouts (by design); consider Mongo unique index on (quiz_id, username).

## Implemented (Jun 2026) — Fase C (Inscrições de Turmas) ✅
- ✅ Formulário público "Inscrever a Minha Turma" (`/enroll`): campos fixos (professor, email, escola, turma, nº de alunos) + campos extra configuráveis pelo admin; concurso = concurso de competição ativo (não escolhido pelo professor).
- ✅ Ao submeter, gera automaticamente N credenciais (= nº de alunos, máx 300) com formato 8/4 dígitos, associadas via `enrollment_id`; NÃO envia email.
- ✅ Admin `/admin/enrollments`: tabela (data, professor, email, escola, turma, nº alunos, concurso, pagamento, envio) + painel para configurar campos extra do formulário (add/remove/editar) + exportação Excel (.xlsx, openpyxl).
- ✅ Fluxo de pagamento em 2 passos: "Confirmar pagamento" → ativa "Enviar credenciais"; envio bloqueado (400) antes da confirmação. Email com a lista completa de credenciais enviado ao professor.
- ✅ DELETE de inscrição remove também as credenciais associadas.
- ✅ Tested: 8/8 backend pytest (test_phase_c.py), frontend E2E 10/10.
- Nota (refactor sugerido): server.py ~1075 linhas — considerar dividir em routers por domínio.

## Implemented (Jun 2026) — Cartão "Convidar outra turma" ✅
- ✅ Cartão na página pública de Resultados (`/results`) com link partilhável para `/enroll`, botão "Copiar" (com fallback execCommand), e partilha por WhatsApp/Email com mensagem pré-preenchida (inclui nome do concurso selecionado).
- ✅ Formulário `/enroll` aceita query params (`?teacher=&email=&school=&class=`) para pré-preencher campos.
- ✅ Verificado via screenshot (card, link, hrefs WhatsApp/Email, prefill).

## Implemented (Jun 2026) — Lote reqs 16–23 ✅
- ✅ (16) Email automático de confirmação após inscrição → professor + **Cc natalmatico@eudactica.com**; não bloqueia a submissão se o SMTP falhar.
- ✅ (17) Código identificativo único por inscrição: `NomeQuizSanitizado-001` (sequencial por quiz); visível no backoffice, no export Excel (coluna "Código") e no assunto dos emails de confirmação e de credenciais.
- ✅ (18) Ecrã de tempo esgotado neutro/cinzento: só a mensagem configurável + botão "Voltar ao início" (sem enquadramento festivo, sem "Ver resultado").
- ✅ (19–22) Gestão de "Botões da Home" no admin (`/admin/home-buttons`): criar/editar/remover/ordenar/ativar; conteúdo de texto personalizado (modal) OU PDF (abre em nova aba); upload de PDF agora permitido. Botões são adicionais aos 5 fixos.
- ✅ (23) Geração em lote: confirmada a funcionar no preview (gera N corretamente). O problema reportado era da build em PRODUÇÃO — resolve-se com redeploy.
- ✅ Tested: 15/15 backend (test_phase_d.py), frontend 100%.
- Nota técnica: código de inscrição usa count+1 (risco baixo de colisão concorrente); server.py ~1162 linhas (refactor para routers recomendado).

## Implemented (Jun 2026) — Credenciais (follow-ups req 23) ✅
- ✅ Email do professor agora **obrigatório** na criação individual (400 se vazio) e na geração em lote (param `email` obrigatório → 422 sem ele).
- ✅ Todas as credenciais geradas (individual, em lote e via inscrição) ficam associadas ao **email do professor**.
- ✅ Tabela de credenciais com colunas de resultado: **Nome, Escola, Tempo, Erradas, Certas** (join por username com a participação mais recente). `correct_count` agora guardado no submit e contado no QuizPlay.
- ✅ Tested: 10/10 backend (test_credentials_req23.py), frontend 100%.
- Notas (refactor): extrair `_validate_teacher_email()` (DRY); dividir server.py (~1190 linhas) em routers.

## Implemented (Jun 2026) — Diploma + PDF parental + tabela credenciais ✅
- ✅ Email automático de confirmação de inscrição passa a **anexar os PDFs de autorização parental (PT + EN)** configurados no admin (não bloqueia se falhar).
- ✅ Novos campos de upload no admin (Definições): Autorização Parental PT/EN.
- ✅ **Modelo de diploma embutido (PT/EN)** desenhado (moldura dupla, título/subtítulo/nome/escola/concurso/tempo/rodapé) usando textos configuráveis no admin (`diploma_title/subtitle/footer _pt/_en`). Usado quando não há imagem de template.
- ✅ Tabela de credenciais **pesquisável** (utilizador/nome/escola/email), **ordenável** (todas as colunas, asc/desc) e **exportável para CSV** (com BOM UTF-8).
- ✅ Tested: 13/13 backend, frontend 100%.
- Nota (backlog técnico): refatorar `admin_send_diplomas` para usar `send_email(attachments=...)` (DRY); dividir server.py (~1220 linhas) em routers.

## Implemented (Jun 2026) — Pré-visualização de diploma + emojis no PDF ✅
- ✅ Botão "Pré-visualizar diploma" (PT/EN) no admin (Definições → Diplomas) → abre `/api/diploma/preview?lang=` com dados de exemplo e os textos atuais (endpoint público).
- ✅ Suporte a emojis no PDF do diploma via fonte `NotoEmoji` (bundle em `/app/backend/fonts/NotoEmoji.ttf`); helper `_draw_centred` desenha texto+emoji centrado misturando fontes. O 🎄 do rodapé passa a aparecer.
- ✅ Verificado visualmente (PT/EN) + endpoints retornam PDF válido.

## Implemented (Jun 2026) — Diploma v2 + Transferência + Vista Pagamentos ✅
- ✅ **Diploma**: removidas as "respostas certas". Mostra apenas **posição no ranking** + **tempo final (com penalidades)**. Novo campo admin **"Texto do diploma" (PT/EN)** que surge **centrado, por baixo do nome da escola** (`diploma_message_pt/en` em Definições). Validado visualmente.
- ✅ **Transferência bancária** configurada (EUR): SWIFT/BIC **BBPIPTPL**, IBAN EUDACTICA **PT50 0010 0000 3967 6720 0015 0** — em `payment_instructions_pt/en` (aparece na página de pagamento + emails).
- ✅ **Vista "Pagamentos" no Backoffice** (`/admin/payments`): tabela de transações (data, método, estado, montante, professor, turma/escola, concurso, referência/código, credenciais enviadas), filtros Todos/Pagos/Pendentes/Falhados, total recebido, e botão **Sincronizar Multibanco/PIX**. Endpoint `GET /api/admin/payments`.
- ✅ **Stripe produção (LIVE)** (Jun 2026): configurada a `sk_live_...` do utilizador, validada (saldo EUR + sessão `cs_live_...` criada). Stripe agora cobra a sério (cartões + Apple Pay + Google Pay).

## Implemented (Jun 2026) — Lote reqs 26–33 (Diplomas, Participantes, Resultados) ✅
- ✅ (28) Diploma PDF passa a incluir **respostas certas** + **posição no ranking** (X de N). Suportado tanto no diploma desenhado embutido como no modo template (imagem). `_ranking_and_score()` calcula posição por `final_seconds` ascendente.
- ✅ (26) Botão fixo na Home "Sou aluno e quero o meu diploma" → modal pede username+password → `POST /api/diploma/student` devolve o próprio diploma (PDF). 401 credenciais inválidas, 404 sem participação.
- ✅ (27) Botão fixo na Home "Sou professor e quero os diplomas dos meus alunos" → modal pede email → `POST /api/diploma/teacher` devolve **um único PDF com todas as páginas** (1 página por aluno, `generate_diplomas_pdf`). 400 email inválido, 404 sem diplomas.
- ✅ (32) Área Participantes (Admin Credenciais): colunas Username, Senha, Email, Nome, Escola, **Quiz**, Tempo, Certas, Erradas, **Ranking** + pesquisa/ordenação + **export Excel (.xlsx)** via `GET /api/admin/quizzes/{id}/credentials/export`.
- ✅ (33) Admin Resultados: seletor **Top 10/25/50/Todos** (filtro client-side) + contador de linhas mostradas.
- ✅ (29) Definições admin: checkbox "Mostrar todos os participantes" → `ranking_top_n=0` (= todos no ranking público; `get_rankings` usa `limit(0)`=sem limite). Valor 0 persistido corretamente.
- ✅ Tested: 13/13 backend pytest (test_diploma_credentials_rankings_req26_33.py), frontend E2E (testIDs + happy paths + mensagens de erro PT/EN). DiplomaFetchModal usa `fetch` com mapeamento de status→mensagem (evita interceptor da plataforma).
- Nota técnica: server.py ~1465 linhas (refactor para routers recomendado).

## Implemented (Jun 2026) — Partilhar diploma (PNG + link) ✅
- ✅ Diploma partilhável como **imagem PNG** (render do PDF via PyMuPDF/fitz) + **link público partilhável**.
- ✅ Modal do aluno passou a fluxo de 2 passos: valida credenciais (`POST /api/diploma/student/lookup`) → painel de partilha com pré-visualização (imagem), botões PNG/PDF, **Partilhar no WhatsApp**, Copiar link, Ver página.
- ✅ Nova página pública `/diploma/view/:id` (sem auth) com a imagem do diploma + downloads + partilha (para a família/redes).
- ✅ Endpoints: `GET /api/diploma/{id}/image` (PNG), `GET /api/diploma/{id}/info` (meta), `POST /api/diploma/student/lookup`.
- ✅ Tested: 12/12 backend pytest (test_diploma_share_req34.py) + frontend 7/7 (modal, painel, página pública, regressões). 0 issues.

### P1 — Pagamento online automático
- ✅ **Fase 1 — Stripe** (Jun 2026): cartões + Apple Pay + Google Pay. Confirmação automática + envio de credenciais. Tested e2e.
- ✅ **Fase 2 — PayPal (LIVE)** (Jun 2026): create-order + capture (Orders v2 REST). Ao capturar COMPLETED → inscrição paga + credenciais enviadas. Validado live (token+order). Botão ativo na página de pagamento.
- ✅ **Fase 3 — Ifthenpay (LIVE)** (Jun 2026):
  - **Multibanco** (key NTC-199182) e **PIX**: confirmação por **polling** da API "Lista de Pagamentos" (`POST /v2/payments/read` com **boKey** `1943-9620-9161-0329`), em segundo plano a cada 5 min + endpoint admin `POST /api/admin/payments/ifthenpay/sync`. **Sem callback** → não afeta os outros sites do utilizador que partilham as chaves. Filtrado estritamente pela nossa referência.
  - Callback `GET /api/webhook/ifthenpay` continua disponível (robusto a params PT/EN) mas NÃO é usado (evita conflito de URL único por conta na Ifthenpay).

### ✅ Pagamentos — estado final
- Stripe, PayPal (live), MB WAY: confirmação automática imediata.
- Multibanco/PIX: confirmação automática por polling (boKey configurada). Validado live (ref gerada + sync sem falso positivo).
- Manual (transferência): mantido em paralelo.
- ⏳ PIX: criação ainda "em breve" no frontend (precisa CPF/BRL); polling já preparado.






## Implemented (Jun 2026) — Lote 9 requisitos (consistência, faturação, diplomas) ✅
- ✅ (1) Tempos exibidos **exclusivamente em segundos** (QuizComplete deixou de mostrar minutos; restantes ecrãs já em `Xs`).
- ✅ (2) Eliminar credencial → **apaga também o resultado** (participação) do aluno (match por quiz_id+username). `delete_all_credentials` apaga participações de competição do quiz.
- ✅ (3) Eliminar concurso → cascata: questões + credenciais + participações + **inscrições**.
- ✅ (4) Eliminar inscrição → cascata: credenciais + **participações** dos alunos dessa turma.
- ✅ (5) Gestão de resultados no Backoffice (`/admin/results/{quizId}`): eliminar individual (`DELETE /api/admin/results/{id}`), em massa (`POST /api/admin/results/delete-bulk`) e **todos** (`DELETE /api/admin/quizzes/{id}/results`); UI com checkboxes + botões.
- ✅ (6) Email de confirmação de inscrição indica **valor a pagar** (preço × nº alunos) + **todos os métodos** (Visa/Mastercard, MB WAY, Multibanco, PayPal, Transferência) + botão **"Pagar agora online"**.
- ✅ (7) **Configuração avançada de diplomas**: editor por elemento (título, subtítulo, "atribuído a", nome, escola, texto, concurso, tempo, ranking, rodapé) com **x, y (fração), tamanho, fonte (normal/negrito/itálico), alinhamento, cor e visibilidade**. `diploma.py` reescrito com layout baseado em elementos (`DEFAULT_LAYOUT`, `_resolve_layout`, `_draw_element`); aplica-se ao modelo desenhado E ao modo template/imagem. Persistido em `settings.diploma_layout`.
- ✅ (8) **Autorização parental** já NÃO é anexada aos emails de confirmação (lógica removida); uploads mantidos só para download manual.
- ✅ (9) **Valor de inscrição predefinido** por aluno (Definições): `enrollment_price_eur` (0,50 €) e `enrollment_price_gbp` (0,40 £), usados quando o concurso não tem preço próprio. `_effective_price()` + `_enrollment_amount` (async) aplicados em payment-info, Stripe, PayPal e Ifthenpay.
- ✅ Tested: 8/8 backend pytest (`test_req_batch9.py`), frontend 100%. 0 issues.
- Nota técnica: server.py ~2089 linhas — recomenda-se dividir em routers antes do próximo lote.

## Implemented (Jun 2026) — Lote de 5 pontos (diplomas, botões, tolerância, credenciais) ✅
- ✅ **1.1 Bug** — mensagem de diploma indisponível: o modal de obter diploma (aluno/professor) passa a mostrar a **mensagem configurada no BO** (403 com detalhe) em vez do erro genérico.
- ✅ **2. Botões do Ecrã Principal** — o BO gere agora os **7 botões fixos** (texto PT/EN, cor de 5 opções, ativo/inativo, visível/oculto, ordem) via `home_fixed_buttons` + `GET /home-fixed-buttons` / `PUT /admin/home-fixed-buttons/{key}`. Botões adicionais ganharam **cor** e **visível**. Home renderiza a partir da config.
- ✅ **3. Diploma "Tempo esgotado"** — remove **Ranking** e **Tempo Final** (mantém nome, escola, quiz, mensagem, tempo médio e template). Renderer ignora o elemento `time` quando `final_seconds=None`.
- ✅ **4. Tolerância de 3s** — ao atingir o limite, o ecrã **escurece ligeiramente** (overlay não-bloqueante) e o quiz **continua jogável** 3s; concluir na tolerância regista **exatamente o tempo limite**; não concluir até limite+3s → **Time ran out**.
- ✅ **5. Edição inline de credenciais** — Nome/Escola editáveis diretamente na linha (Guardar/Cancelar), sem prompts.
- ✅ Segurança: `/play/compete/start` passa a validar a **password** da credencial (não só o utilizador).
- ✅ Tested: 14/14 backend pytest (`test_batch_p1_p5.py`) + frontend (BO botões fixos, reflexo na Home, P1.1 save, P3 via PDF text, P5). **P4 (tolerância) precisa de verificação funcional manual** num quiz com tempo curto.

## Implemented (Jun 2026) — Configuração SMTP no Admin ✅
- ✅ Credenciais de envio de email configuráveis no **BO → Emails**: host, porta, SSL/STARTTLS, contas PT e EN (utilizador, palavra-passe, remetente). Guardadas em `db.smtp_config` (doc id="smtp"), com **fallback para variáveis de ambiente**.
- ✅ `email_service.send_email(..., config=)` usa a config da BD (precedência) ou env. `_send_email` injeta a config da BD em todos os envios.
- ✅ Endpoints: `GET/PUT /api/admin/smtp-config` (passwords nunca devolvidas — só `*_pass_set`; em branco mantém a atual) e `POST /api/admin/smtp-config/test` (envio de teste + registo em email_logs).
- ✅ Botão **"Enviar teste"** na UI para validar a configuração imediatamente.
- ✅ Tested via curl e2e (env fallback, PUT BD, teste OK, blank password mantém) + screenshot. Resolve o problema de produção sem depender de env vars no deploy.
- Nota: as passwords ficam guardadas em texto na BD (GET nunca as expõe). Aceitável para esta app.

## Implemented (Jun 2026) — Lote de 8 secções (4 fases) ✅
**Fase 1 — Emails & correções rápidas**
- ✅ Registo de TODOS os envios de email em `db.email_logs` (sucesso/falha + erro) com nova página BO **Emails** (`/admin/emails`). `send_email` passou a devolver `(ok, error)`; wrapper `_send_email` regista contexto.
- ⚠️ Falha de emails é só em PRODUÇÃO (preview envia OK — SMTP testado). Provável falta de variáveis SMTP no deploy → reportar ao Suporte Emergent / reconfigurar e fazer redeploy. O log de erros ajuda a auditar a causa em produção.
- ✅ Eliminação em massa de inscrições (`DELETE /api/admin/enrollments`, cascata creds+participações) com duplo-confirm (botão "Eliminar todas").
- ✅ Botão fechar (X) no cartão "Convidar Outra Turma" (Results).

**Fase 2 — Tempo & Ranking**
- ✅ `SubmitResult.timed_out`. "Tempo esgotado/Time ran out" sempre no fim do ranking, sem segundos. Ordenação: concluídos por tempo asc → time-outs no fim. Aplicado a `/rankings`, Admin Results e Admin Credentials.
- ✅ Tolerância de 3s com ecrã escurecido (overlay `quiz-grace-overlay`) ao esgotar o tempo, antes de finalizar.

**Fase 3 — Credenciais (uso único)**
- ✅ Editar Nome/Escola por credencial (`PATCH /api/admin/credentials/{id}/participant`).
- ✅ Uso único: replay bloqueado (`compete/start` → 409); `compete/login` devolve `already_used` + resultado (nome, escola, tempo/Time ran out, ranking, disponibilidade de diploma + mensagem). Compete mostra vista de resultado só-leitura com download de diploma (se disponível) ou mensagem.

**Fase 4 — Diplomas**
- ✅ "Tempo médio de resolução da prova/Average test completion time" em todos os diplomas (média dos concluídos, exclui time-outs).
- ✅ 6 categorias automáticas (Top10/Top20/Top50/Acima da média/Abaixo da média/Time ran out) por classificação.
- ✅ BO **Gestão de Diplomas** (`/admin/diplomas`): por categoria — template, logótipo, textos PT/EN, cor, ativo/inativo, pré-visualização. `diploma_configs` collection + CRUD. Posições configuráveis em Definições → Diplomas (renderer com elementos `logo` e `avgtime`).
- ✅ Disponibilidade global (disponível/indisponível) + mensagem editável (default "Diploma indisponível. Volta mais tarde!"); bloqueia download de aluno/professor (403) quando indisponível.
- ✅ Tested: 20/20 backend pytest (`test_phase_email_diploma_batch.py`), frontend confirmado. 0 issues.

### Backlog técnico (do code review)
- `server.py` ~2374 linhas → dividir em routers (auth/quizzes/credentials/play/diploma/enrollments/settings/emails/payments).
- `POST /api/admin/credentials/bulk` usa query params (migrar para body Pydantic).
- `DELETE /api/admin/enrollments` é destrutivo (tem auth admin + duplo-confirm; opcional reforçar com token no backend).
- `GET /api/diploma/preview` é público e CPU-bound (considerar cache/rate-limit por IP).

### Older P1 (still open)
- Teacher class-enrollment form + admin inscription listing/export (.xlsx/.csv).
- Diploma generation: template upload + visual coord placement editor + per-student PDF/PNG render.
- Resend email integration: send credentials + inscription confirmation + diploma delivery.
- Floating Christmas lights animation (toggle exists; visual not yet wired).
- Authentication-field text customization (already DB-driven via texts; UI fields exist).

### P2
- Question max_time enforcement (visual countdown per question).
- Re-send diplomas via email.
- Diploma generation history + batch ZIP export.
- Production hardening (CORS explicit origins, secure cookies on HTTPS, brute-force lockout collection wired).

## Atualização — 12 Jun 2026 (fork)
- ✅ SendGrid: integração adicionada (`email_service.py` `_send_via_sendgrid`), seletor de fornecedor (SMTP/SendGrid) + campo seguro de API Key no Admin (`AdminEmails.jsx`). Backend `smtp-config` GET/PUT e `/test` agora suportam `provider` e `sendgrid_api_key`. Verificado via curl (routing OK, 401 esperado com chave falsa).
- ✅ SMTP_USE_SSL: default alterado para `false` (.env + fallback `email_service.py`).
- ✅ Pré-visualização ao vivo dos botões da Home (`AdminHomeButtons.jsx`) usando `ClayCard`, com toggle PT/EN; estado dos botões fixos elevado ao pai.
- Backlog P2 mantido: QR Code no PDF do diploma; bloquear links diretos de diplomas quando indisponíveis (bypass admin).

## Correção — 12 Jun 2026: mensagem BO no download de diplomas em massa (professor)
- BUG: ao descarregar diplomas em massa por email (modal professor), com diplomas indisponíveis no BO, mostrava "Ocorreu um erro" em vez da mensagem configurada.
- CAUSA RAIZ: `submitTeacher` usava `fetch` cru; um interceptor global de monitorização (DEV) consome o body → `resp.json()` falhava ("body stream already read"). O fluxo do aluno funcionava por usar axios (XHR).
- FIX: `DiplomaFetchModal.jsx` passou a usar axios. Nova validação JSON `/diploma/teacher/check` (backend) ANTES do download binário (responseType blob só no sucesso) — devolve detail limpo no erro e evita o crash do monitor com responseText em blob. Testado: mensagem do BO aparece, 0 page errors.
- Nota: este é código novo; produção precisa de redeploy para refletir.

## Feature — 12 Jun 2026: subtítulo editável dos botões fixos da Home
- Adicionados campos Subtítulo (PT/EN) a TODOS os botões fixos (train, compete, enroll, rules, results, student_diploma, teacher_diploma).
- Backend: FIXED_BUTTON_DEFS com subtitle_pt/en por defeito; FixedButtonUpdate + _fixed_buttons_list retornam subtítulos.
- Frontend: AdminHomeButtons (colunas editáveis + preview), Home.jsx usa b.subtitle_pt/en (fallback para default). Testado via curl (persiste) e UI.
- Produção: precisa de redeploy.

## Lote grande — 12 Jun 2026: Empates no ranking, Nacionalidade e Zona de Testes
- 1) RANKING com EMPATES (competição 1,2,2,4): get_rankings reescrito; tempos iguais partilham posição, seguinte respeita a contagem real; timed-out por último.
- 2/3) NACIONALIDADE: combo box obrigatório no login Competir (lista mundial via /lib/countries.js, default 1º alfabético). Guardada em participant/participation/credential. Mostrada com bandeira (flagcdn.com, componente Flag.jsx) em: ranking público, vista de resultado do aluno, tabela de credenciais (admin), tabela de resultados (admin) + CSV. Sem bandeira no diploma (por opção do user).
- 4-9) ZONA DE TESTES (Admin → /admin/test-zone): gera utilizadores de teste (quiz, quantidade, tempo mín/máx, nacionalidade ou aleatória) com nomes TESTE{n}/ESCOLA{n}, resultado aleatório, diploma automático e is_test=true. Integram-se em credenciais/participantes/resultados/ranking/diplomas. Eliminação em massa por quiz (DELETE /admin/test-users). Endpoints: POST/GET/DELETE /api/admin/test-users*.
- 10) Mensagem BO no download de diplomas em massa — já corrigido (endpoint /diploma/teacher/check).
- Backend countries.py (COUNTRY_CODES) para nacionalidade aleatória. Testado: iteration_14.json 100% (9/9 backend, 3/3 frontend).
- Produção: precisa de redeploy.

## Feature — 12 Jun 2026: Botões da Home com formatos, efeitos e mais cores
- ClayCard reescrito (CSS vars --btn-bg/--btn-dark/--btn-text) + App.css com formatos e efeitos.
- FORMATOS (6): Clay 3D, Plano, Contorno, Pílula, Vidro, Gradiente.
- EFEITOS (13): Nenhum, Elevar, Brilho, Reflexo, Pulsar, Ícone saltita, Abanar, Inclinar, Zoom, Flutuar, Gelatina, Cintilar, Borda animada.
- CORES: 15 predefinidas harmonizadas com o fundo do site (sem hex personalizado, por opção do user).
- Aplicável a botões fixos + adicionais. Seletores no Admin → Botões da Home (colunas Formato/Efeito nos fixos; campos no formulário dos adicionais) com pré-visualização ao vivo. Backend: campos format/effect em HomeButtonCreate/Update, FixedButtonUpdate e _fixed_buttons_list (default clay/lift).
- Testado: persistência (curl fixos+adicionais), render Home (7 botões, 0 erros), preview ao vivo. Produção: precisa redeploy.

## Feature — 12 Jun 2026: Registo de envios (emails) com seleção/eliminar/exportar
- AdminEmails.jsx: checkbox por linha + selecionar todos; eliminar individual (ícone) e em lote (botão); exportar CSV (selecionados ou todos, com BOM UTF-8).
- Backend: POST /api/admin/email-logs/delete {ids[]} e DELETE /api/admin/email-logs/{id}.
- Testado: endpoints (curl), UI (screenshot, contadores Exportar/Eliminar refletem seleção, 0 erros). Produção: precisa redeploy.

## Lote — 12 Jun 2026: subtítulo adicionais, tabelas compactas, badge prod, música de fundo
- 1) Botões ADICIONAIS: subtítulo editável (PT/EN) — campos no backend (HomeButtonCreate/Update), inputs no admin, render na Home com fallback. Testado (persiste).
- 2) Tabelas de Credenciais e Resultados COMPACTAS (classe .compact-table em App.css) — todas as colunas cabem no ecrã a 1440px. Verificado.
- 3) BADGE Emergent escondido em PRODUÇÃO (script condicional em public/index.html: esconde #emergent-badge quando hostname != preview/localhost). Mantém-se no preview.
- 4) MÚSICA DE FUNDO: Admin → Definições → "Música de Fundo" (toggle music_enabled default ON, slider music_volume default 20%, uploads separados PT/EN music_path_pt/en). Componente BackgroundMusic.jsx no Shell: loop, muda por idioma, arranca após 1ª interação, botão flutuante (canto inf. esquerdo) ligar/desligar (localStorage). Backend: storage.py MIME aceita mp3/m4a/ogg/wav/aac; settings com campos de música. Testado: upload áudio (200), serve, settings, botão e secção.
- PENDENTE: ficheiros de áudio reais (PT "NATALMÁTICO TEMA PT", EN "X-MATH VIDEO") não vieram nos anexos — utilizador tem de os carregar no admin.
- Produção: precisa redeploy.

## Feature — 13 Jun 2026: Countdown "Centro" + Header lockup + Termos/Privacidade ✅
- COUNTDOWN: nova posição `center` ("Centrado horizontalmente no ecrã"), renderizada via `flex justify-center` em Home.jsx (após o subtítulo); funciona em desktop e telemóvel.
- HEADER: nome NATALMÁTICO/X-MATHS passa a mostrar-se sempre junto ao logo (removido `!isHome`), com a marca EUDACTICA/EDITORES à direita (separador vertical) → lockup `logo | NATALMÁTICO | EUDACTICA/EDITORES`.
- LEGAL: Termos & Condições e Política de Privacidade simplificados (PT/EN, RGPD) em `settings.terms_content_*` / `privacy_content_*` (defaults no backend). Páginas públicas `/terms` e `/privacy` (LegalPage.jsx), links no rodapé (Footer.jsx), editor no Admin (Definições). Componente `TermsAcceptance.jsx` (checkbox obrigatório, links em nova aba) adicionado aos formulários de Inscrição (EnrollTeacher) e Competir (Compete, passo 2) — submissão bloqueada sem aceitação.
- Verificado: header text 'NATALMÁTICO | EUDACTICA | EDITORES', countdown-center presente, footer links, enroll checkbox, página /terms a renderizar. Produção: precisa redeploy.

## Feature — 13 Jun 2026: indicador de música (equalizer) + marca junto ao logo ✅
- BOTÃO DA MÚSICA: barras de equalizador a pulsar (.eq/.eq-bar em index.css) enquanto a faixa toca; estado `playing` via eventos onPlay/onPlaying/onPause do <audio>. Pausa → nota musical; desligado → som cortado.
- MARCA JUNTO AO LOGO: bloco de 2 linhas (título + subtítulo) ao lado do logo do cabeçalho, editável PT/EN. Campos `header_brand_title_pt/en` e `header_brand_subtitle_pt/en` (backend SettingsUpdate+defaults; Admin Definições → Logo e Texto; Header.jsx renderiza com separador vertical). Preenchido por defeito: EUDACTICA / EDITORES (PT), EUDACTICA / PUBLISHERS (EN).
- (13 Jun) MARCA CLICÁVEL: campo `header_brand_url` (opcional) torna o bloco um link `<a target="_blank">` para o site da editora (default https://eudactica.com); hover destaca o título. Bloco movido para fora do `<Link>` do logo para evitar âncoras aninhadas.
- Verificado no browser (innerText 'EUDACTICA\nEDITORES', barras visíveis com música a tocar). Produção: precisa redeploy.

## Correção — 13 Jun 2026: música de fundo não arrancava (HTTP Range) ✅
- BUG: a música não arrancava de forma fiável ao interagir (scroll/click). Causa: `/api/files/{path}` devolvia sempre `200` com o ficheiro inteiro e sem `Accept-Ranges`; o Chrome pede media com Range e, sem `206`, **aborta** o pedido (`net::ERR_ABORTED`) → áudio não toca.
- FIX: `serve_file` passou a honrar Range → `206 Partial Content` com `Content-Range` + `Accept-Ranges: bytes` (e `200`+`Accept-Ranges` no pedido completo). Beneficia áudio/vídeo/PDF.
- Verificado: curl (206 com Content-Range; 200 com Accept-Ranges) + browser (audio.paused=false, currentTime a progredir, readyState=4). Produção: precisa redeploy.
## Performance — 18 Jun 2026: Auditoria para pico de Dezembro (~2000 utilizadores) ✅
- **Índices MongoDB** criados no arranque (`ensure_indexes()` em server.py) — antes NÃO existiam índices. Cobrem todas as hot-paths das provas/ranking: `participations` (quiz_id+username, quiz_id+timed_out+final_seconds, quiz_id+submitted_at, username+submitted_at, id), `credentials` (quiz_id+username, username+password, id, email, enrollment_id, quiz_id+is_test), `quizzes`, `users.email`, `enrollments`, `questions`, `payment_transactions`, etc.
- **Pool de conexões Mongo** aumentado: maxPoolSize=200, minPoolSize=10 + timeouts e retryWrites (configurável via env MONGO_MAX_POOL_SIZE/MONGO_MIN_POOL_SIZE).
- **Média de tempos** (`_quiz_avg_seconds`) migrada para agregação `$avg` server-side (deixa de transferir todas as linhas).
- Teste de carga local: 300 pedidos simultâneos ao ranking em 0,74s, 0 erros. Produção: precisa redeploy.
- NOTA infra: specs de servidor/auto-scaling/custos do pico de Dezembro são da Emergent → utilizador vai contactar support@emergent.sh (email redigido).



## Feature — 12 Jun 2026: Nevão (v2, simples) + som de vento ✅
- Recriado o efeito "Nevão": rajada periódica de neve mais INTENSA (120 flocos grandes/rápidos) que se repete a cada X segundos e dura Y segundos — `blizzard_interval` / `blizzard_duration` configuráveis no Admin → Definições → Efeitos.
- SOM SUAVE DE VENTO sintetizado via Web Audio (ruído rosa filtrado + LFO de rajada), sem precisar de ficheiro; faz fade-in/out com cada ciclo. Arranca após 1ª interação (regra de autoplay). Toggle `blizzard_wind` (default ON) no admin.
- Removida a versão anterior (acumulação/derretimento) por opção do utilizador ("não estava a funcionar"). Sem capas/pingos.
- Ficheiros: `BlizzardEffect.jsx` (reescrito), `index.css` (`blizzard-flake`/`blizz-in`), `App.js` (montagem), `AdminSettings.jsx` (toggle+campos+vento), `server.py` (campo `blizzard_wind`+default). Verificado: burst de 120 flocos no preview. Produção: precisa redeploy.

## Melhoria — 12 Jun 2026: "Nevão" realista (intensificação + forma + derretimento) ✅
- Intensificação GRADUAL: flocos com animation-delay escalonado (0→3.4s) + camada `.blizzard-layer` com fade-in (`@keyframes blizz-in`). 110 flocos.
- Acumulação ADAPTADA À FORMA: cada `.snow-cap` lê `border-top-left/right-radius` do botão (getComputedStyle) e aplica nos cantos superiores — segue pílula/clay/contorno. 7 capas.
- DERRETIMENTO com PINGOS: `snow-melt` (translateY+scaleY) + 4 `.snow-drip` por botão (`drip-fall`) que escorrem. Confirmado: 7 capas `melt` + 28 pingos.
- Ficheiros: `BlizzardEffect.jsx` (fases idle/blizzard/melting, meltMs=3500, drips), `index.css`. Verificado por screenshot real (accumulate + melt). Produção: precisa redeploy.

## Feature — 12 Jun 2026: Efeito especial "Nevão" (snowstorm periódica)
- Admin → Definições → Efeitos: toggle "Nevão" (blizzard_enabled, default OFF) + campos "Repetir a cada (s)" (blizzard_interval, default 30) e "Duração (s)" (blizzard_duration, default 8).
- Quando ativo: ciclo periódico — neve intensa (95 flocos grandes/rápidos) acumula montes de neve no topo de cada botão da Home (.home-btn), depois derrete e volta ao normal; repete a cada X segundos.
- Componente BlizzardEffect.jsx (montado no Shell) + CSS em index.css (.blizzard-flake, .snow-cap, snow-grow/snow-melt). Capas posicionadas via getBoundingClientRect (reposiciona em scroll/resize). Testado: 95 flocos + 7 capas, 0 erros. Produção: precisa redeploy.

## Feature — 22 Jun 2026: Fundo da Home — Imagem & Efeitos movido para Definições X
- A secção "Fundo da Home (PT)/Home background (EN)" (uploaders das imagens) foi REMOVIDA do separador "Definições" e recriada apenas no separador "Definições X".
- Na "Definições X" adicionados controlos de efeitos sobre a imagem: Ajuste ao ecrã (bg_fit: cover/contain/fill/none), Posicionamento (bg_position), Mesclagem/Blend Mode (bg_blend_mode), Desfoque/Blur (bg_blur 0-30px), Cor da Sobreposição (bg_overlay_color) + Intensidade (background_overlay_opacity), Zoom Ken Burns (bg_ken_burns), Paralaxe (bg_parallax), Vidro Fosco/Glassmorphic (bg_glass), Preenchimento Fixo (bg_fixed).
- O separador "Definições" mantém "Fundo da Página" (apenas gradiente predefinido + CSS custom).
- Backend: defaults adicionados em _base_settings; campos passam via /api/admin/settings_x (aceita dict arbitrário) e aparecem no /api/settings efetivo.
- Frontend: ChristmasBackdrop.jsx aceita as novas props (fit/position/blur/kenBurns/parallax/glass/blendMode/fixed/overlayColor); Home.jsx passa settings; animação CSS .bg-ken-burns em index.css.
- Testado: UI (screenshots X e base) + fluxo PUT settings_x → GET /api/settings (200, persistência OK). Produção: precisa redeploy.

## Feature — 22 Jun 2026: Refinamentos do Fundo da Home + reorganização de separadores
0. Mini pré-visualização ao vivo do Fundo da Home (imagem PT + efeitos) dentro de Definições X (ChristmasBackdrop num contentor `relative h-64 isolate`; testid x-bg-live-preview).
1. A imagem de fundo da Home passa a ocupar TODA a área entre cabeçalho e rodapé (ChristmasBackdrop movido para fora do contentor max-w-7xl em Home.jsx; absolute inset-0 relativo ao <main>, full width).
2. Removidas de Definições/Definições X as opções "Logo NATALMÁTICO (PT)/X-MATHS Logo (EN) — central na Home" (uploaders logo_image_path_pt/en).
3. Removido o "Gradiente predefinido" (select) de Fundo da Página; fica apenas o gradiente CSS personalizado.
4. Secção "Cabeçalho (Ticker / Texto)" movida de Definições/Definições X para o separador Efeitos (AdminEffects.jsx). Campos: header_ticker_*, header_extra_text_*, header_brand_*.
- Testado via screenshots: preview X (imagem+efeitos OK), base sem preset/ticker/logo central, Efeitos com ticker, Home com fundo full-width (box x=0 width=1920 abaixo do header). Produção: precisa redeploy.

## Feature — 22 Jun 2026: Novo separador "Botões X" (botões nos cantos da Home)
- Novo separador admin "Botões X" (/admin/side-buttons): cria botões adicionais nos cantos da Home. Grupo "alunos" = canto superior esquerdo; "docentes" = canto superior direito; empilham na vertical pela ordem.
- Admin: título+subtítulo (PT/EN), ícone (~30 festivos), cor (15), formato/forma (10), efeito (18), tamanho (Pequeno/Médio/Grande), link interno (rota) OU externo (URL novo separador), Ativo/Inativo, ordem (subir/descer), duplicar e eliminar. Pré-visualização ao vivo (PT/EN) por colunas.
- Backend: coleção side_buttons; endpoints GET /api/side-buttons (público), GET/POST/PUT/DELETE /api/admin/side-buttons, POST /api/admin/side-buttons/{id}/duplicate. Índice (group,order). Modelos SideButtonCreate/Update.
- Frontend: componente SideButtons.jsx na Home — desktop (lg+) colunas absolutas nos cantos; mobile empilha por baixo do conteúdo (alunos depois docentes). ClayCard ganhou prop size (sm/md/lg) sem quebrar usos existentes (default lg).
- São ADICIONAIS aos botões centrais existentes (não os substituem).
- Testado: CRUD+duplicar via curl (200), página admin (preview+form+tabelas), Home desktop (colunas nos cantos x=320 esq / x=1344 dir). Dados de teste limpos. Produção: precisa redeploy.

## Fix — 22 Jun 2026: Fundo da Home full-bleed atrás do cabeçalho + Altura configurável
- "Altura do fundo" (Definições X): bg_height_mode (screen/auto/manual) + bg_height_value. screen=preenche ecrã entre header/footer; auto=proporção real da imagem (sem cortes); manual=valor (px/vh/%). Default base "screen". Home.jsx aplica minHeight ao container; mede header+ticker dinamicamente; auto carrega img p/ ratio.
- Cabeçalho translúcido tapava topo da imagem: ChristmasBackdrop ganhou prop topOffset; Home passa headerH → backdrop estende-se para cima (top:-headerH) atrás do header sticky (z-40 translúcido), imagem visível através do header. backdropTop=0. Testado nos modos screen e auto.

## Feature — 22 Jun 2026: Opções de cabeçalho + fundo abaixo do cabeçalho (Definições X)
- header_enabled (bool, default true): mostrar/ocultar cabeçalho em todo o site (Header.jsx retorna null se false).
- header_autohide (bool, default false): cabeçalho auto-esconde ao descer e reaparece ao subir (scroll listener + transform -translate-y-full no wrapper sticky data-testid=site-header-wrap).
- bg_below_header (bool, default true): imagem de fundo começa abaixo do cabeçalho (topOffset=0) vs atrás (topOffset=headerH full-bleed). Home mede site-header-wrap p/ headerH.
- Controlos em Definições X (AdminSettings X tab): secção "Cabeçalho" (2 toggles) + toggle no bloco de fundo. Defaults em _base_settings.
- Testado via API+screenshots: header off (fundo no topo), autohide (esconde top=-100 ao descer / reaparece ao subir), below-header default (backdropTop=fim do header). Produção: precisa redeploy.

## Feature — 22 Jun 2026: Botões X com caixa de enquadramento + badge editável
- Cada bloco (Alunos/Docentes) tem agora uma CAIXA de enquadramento por trás, que auto-ajusta à altura (flex column dos botões).
- BADGE no topo da caixa com título (Alunos/Docentes), editável e formatável no admin: título PT/EN, cor (BUTTON_COLORS), ícone (BUTTON_ICONS). Alunos badge à esquerda, Docentes à direita.
- Posição dos blocos ajustada aos cantos (absolute top-4 left-0/right-0, w-64/72) conforme imagem de referência SUPERTMATIK.
- Definições da caixa: side_box_enabled, side_box_color, side_box_opacity (rgba). Badges: side_{alunos,docentes}_title_pt/en, _badge_color, _badge_icon. Defaults em _base_settings + campos no modelo SettingsUpdate.
- Admin (Botões X): nova secção "Caixas de enquadramento e Badges" (carrega /admin/settings/base, guarda /admin/settings). Pré-visualização atualizada com caixas+badges sobre fundo escuro.
- SideButtons.jsx reescrito: GroupBadge + caixa rgba; mobile empilha por baixo. ClayCard com size sm/2xs/xs/md/lg.
- Testado: Home (caixas+badges renderizam, ALUNOS verde/DOCENTES roxo), save settings via API (200, persistência). Produção: precisa redeploy.

## Fix — 22 Jun 2026: Alinhar caixas dos Botões X com os painéis da imagem de fundo
- Causa: caixas ancoradas ao contentor central (max-w-7xl, estreito) em vez da largura total da imagem; + imagem em "cover" (cortada) tornava o mapeamento instável.
- Correção: SideButtons movido para fora do contentor central → ancorado ao <main> (largura total). Posições agora em % (side_block_width_pct, side_{alunos,docentes}_top_pct, side_alunos_left_pct, side_docentes_right_pct). Modo de fundo definido para "auto" (imagem inteira, mapeamento 1:1).
- Defaults detetados por análise da imagem (deteção de painéis brancos): ALUNOS left=5% top=6.5% width=17%; DOCENTES right=5% top=6.5%. Aplicados via /admin/settings (não eram "missing" no doc).
- Admin (Botões X → Caixas e Badges): novos sliders de posição (largura, topo/lateral por grupo) para alinhar exatamente com qualquer imagem. Nota: usar "Altura do fundo: Automática" p/ alinhamento exato.
- Nota: _base_settings só preenche chaves em falta; alterar defaults não sobrepõe valores já guardados → usar PUT /admin/settings.

## Feature — 22 Jun 2026: Badges ALUNOS/DOCENTES com forma, efeito e transparência
- Novas settings por grupo: side_{alunos,docentes}_badge_format (10 formatos), _badge_effect (18 efeitos), _badge_opacity (20-100%). Defaults pill/none/100. Em SettingsUpdate + _base_settings.
- GroupBadge (SideButtons.jsx) e PreviewBadge (AdminSideButtons) reescritos para usar classes `home-btn side-badge fmt-X fx-Y` + CSS var de cor + opacity inline. Nova classe .side-badge.home-btn (width auto) em App.css.
- Admin (Botões X → Caixas e Badges): selects Forma/Efeito + slider Transparência por grupo. Pré-visualização ao vivo.
- Também: gerada e aplicada imagem de fundo limpa (cena natalícia sem painéis/botões) via Gemini, upload p/ object storage, definida em settings_x (bg auto, overlay 0).
- Testado: classes fmt-clay/fx-glow e fmt-glass/fx-pulse aplicadas na Home; save via /admin/settings 200. Produção: precisa redeploy.

## UX — 22 Jun 2026: Unificação do controlo "Apresentação do fundo"
- Removidos os controlos separados "Ajuste da imagem ao ecrã" (bg_fit) e "Altura do fundo" (bg_height_mode); unificados num único seletor "Apresentação do fundo" (data-testid bg-present-mode) com 4 modos: fill_screen (screen+cover), full_width (auto+cover), contain (screen+contain), manual (manual+cover, mostra campo valor).
- O seletor deriva o valor de bg_height_mode/bg_fit e, ao mudar, escreve ambos. Posicionamento (bg_position) mantido como sub-opção contextual ao lado. Sem alterações no backend (compatível).
- Botões X finais configurados: ALUNOS (Quero jogar/Inscrever escola/Competir/Ranking alunos) cores quentes; DOCENTES (Quero ensinar/Recursos didáticos→eudactica.com/Resultados turmas/Ranking escolas) cores frias.

## Feature — 22 Jun 2026: 2ª imagem de fundo (camada sobreposta) + estilo do badge/tagline da Home
- Hero: hero_badge_bg_color/text_color/font + hero_tagline_color/font (8 fontes: nunito,fredoka,outfit,manrope,baloo,chewy,luckiest,comic em index.css). Controlos no separador Definições (base). Texto continua no separador Textos (edition_badge/tagline).
- 2ª imagem de fundo (Definições X): bg2_enabled, bg2_image_path(_en), bg2_fit, bg2_position, bg2_blend_mode (11 modos), bg2_blur, bg2_opacity, bg2_ken_burns, bg2_parallax, bg2_anim_mode (static/delay/cycle/once), bg2_delay, bg2_fade, bg2_visible, bg2_interval. Defaults+modelo SettingsUpdate.
- ChristmasBackdrop ganhou prop layer2 + componente Layer2 (timing via setTimeout: delay/once/cycle; opacity transition=fade; blend via mix-blend-mode dentro do mesmo stacking p/ mesclar com camada 1). preview=true força sempre visível no admin.
- Testado: layer2 blend=screen opacity=0.7 renderiza e mescla na Home; badge/tagline cor+fonte mudam. Tudo reposto a default. Produção: precisa redeploy.

## Feature — 22 Jun 2026: Múltiplas camadas de fundo (bg_overlays) com zoom por camada
- Migração: substituído o sistema single-layer bg2 por array `bg_overlays` (List[dict]) em Definições X. Cada camada: enabled, image_path(_en), fit, position, blend (11 modos), blur, opacity, **zoom (1-3x)**, ken_burns, parallax, anim_mode (static/delay/cycle/once), delay, fade, visible, interval.
- Backend: modelo SettingsUpdate + default `"bg_overlays": []`. Testado via curl (PUT settings_x + GET settings persiste).
- AdminSettings.jsx: UI de cartões por camada (Adicionar/Duplicar/Eliminar/Ativa) + slider de zoom. Helpers já existiam (addOverlay/setOverlay/dupOverlay/removeOverlay/uploadOverlay). Pré-visualização ao vivo usa prop `overlays` (preview=true → sempre visível).
- ChristmasBackdrop.jsx: prop `overlays` (array) → mapeia para componente `Overlay` (antigo Layer2 renomeado). Zoom aplicado via transform scale(zoom), combinável com paralaxe (1.15*zoom).
- Home.jsx: passa `overlays` mapeando settings.bg_overlays com URL por idioma. Campos bg2_* legados mantidos no modelo mas já não são renderizados (migração total escolhida pelo utilizador).
- Testado: UI renderiza camadas, add/save funciona, valores persistem. Produção: precisa redeploy.

## Feature — 22 Jun 2026: Cartão promocional editável (estilo "Loja Online")
- Novo componente PromoCard.jsx (recriado em CSS a partir da imagem de referência): cartão vertical roxo no canto inferior esquerdo da Home, com toldo às riscas (mask scallop), caixa de ícone dourada, título 2 linhas, etiqueta destaque, subtítulo, botão CTA e X de fechar.
- Editável 100% no admin (Definições X → "Cartão promocional"): ligar/desligar, dismissível, dimensões/posição/cantos, cores do cartão (gradiente), ícone (lucide cart/store/bag/tag ou imagem própria) + cores, título 1/2 (PT/EN, cores, fonte), etiqueta (PT/EN, cores, fonte), subtítulo (PT/EN, cor, fonte), botão (PT/EN, link, cores, fonte). Pré-visualização ao vivo com alternador PT/EN.
- Backend: campo promo_card (dict) em SettingsUpdate + default completo. NOTA: settings_x faz merge shallow no topo, por isso o objeto promo_card é substituído por inteiro ao guardar (o frontend envia sempre o objeto completo; o componente tem defaults por campo).
- buttonIcons.js: adicionados ícones cart/store/bag/tag. index.css: keyframe promoIn.
- Testado: default presente em /api/settings; save via settings_x; pré-visualização no admin e render real na Home (canto inferior esquerdo). Produção: precisa redeploy.

## Feature — 22 Jun 2026: Textos vazios escondidos + anel circular nos badges ALUNOS/DOCENTES
- Home.jsx: helper siteText(key) lê textos do contexto (valor do idioma ativo ou "" ); badge "Edição", subtítulo/tagline e logo-texto (app_name) só renderizam se tiverem valor — sem espaço reservado quando vazios (pedido 1a).
- Badges laterais: anel/círculo decorativo configurável à volta do ícone, SEPARADO para ALUNOS e DOCENTES. Campos: ring_enabled, ring_color, ring_thickness (1-8px), ring_size (28-64px), ring_opacity (10-100%). Backend modelo+defaults (enabled=false por defeito).
- SideButtons.jsx (GroupBadge/IconBadge) e AdminSideButtons.jsx (PreviewBadge + controlos) renderizam o anel; overflow:visible no badge quando anel ativo para não cortar. Chaves adicionadas ao saveSx.
- Testado: tagline vazia desaparece na Home; controlos e preview do anel no admin Botões X; persiste via /admin/settings. Produção: precisa redeploy.

## Feature — 22 Jun 2026: Animação+inclinação dos badges & rebordo/posição sticky do cartão promocional
- Badges ALUNOS/DOCENTES: animação do anel (none/pulse/spin-tracejado/glow) e INCLINAÇÃO do badge (-20°..+20°), configuráveis SEPARADAMENTE. Campos: side_(alunos|docentes)_badge_ring_anim, side_(alunos|docentes)_badge_tilt. CSS keyframes ringPulse/ringSpin/ringGlow em index.css. Render em SideButtons.jsx + AdminSideButtons.jsx (controlos + preview + saveSx).
- Cartão promocional: rebordo configurável (border_enabled/color/style[solid/dashed/dotted/double]/width) e sombra (none/soft/medium/strong). Controlos em AdminSettings (editor do cartão).
- Posição do cartão: novo campo promo_card.anchor (below_alunos|corner). Em "below_alunos" (default) o cartão posiciona-se automaticamente por baixo do bloco ALUNOS e acompanha o scroll (fixed recalculado via getBoundingClientRect do side-block-alunos, com clamp ao topo). Mobile cai para canto inferior. PromoCard aceita prop anchorStyle; Home.jsx mede o bloco e calcula a posição.
- NOTA: override settings_x do utilizador substitui promo_card inteiro (shallow merge) e pode não ter as novas chaves; componente tem defaults por campo (anchor->below_alunos, sombra->medium, rebordo off).
- Testado: anéis animados + badges inclinados na Home; cartão posicionado por baixo do bloco ALUNOS (x=96,y=527) e a seguir o scroll. Produção: precisa redeploy.

## Feature — 22 Jun 2026: Badges auto-ajustáveis ao anel + toggles de sombra
- badgeSizes(ring) em SideButtons.jsx (e badgeSizesA em AdminSideButtons.jsx): com o anel ativo, o badge dimensiona tudo a partir de ring.size — módulo do ícone = ring.size, círculo do ícone = size*0.66, glyph = ~size*0.36, fontSize do texto = max(14, size*0.34), padding X/Y proporcionais. Resultado: ao aumentar/diminuir o anel, o badge (texto+tamanho) cresce/decresce mantendo as margens; o ícone escala com o anel.
- Sombras ON/OFF: side_box_shadow (caixa de enquadramento), side_alunos_badge_shadow, side_docentes_badge_shadow. Backend modelo+defaults (True). Render: box usa shadow-xl condicional; badge usa boxShadow:none inline quando desligado. Controlos no admin (Botões X) + saveSx.
- Testado: ALUNOS ring=62 → badge grande proporcional; DOCENTES ring=48 médio; sombras desligadas tornam caixas/badges planos. Produção: precisa redeploy.

## Fix — 22 Jun 2026: Badges nunca sobre os botões
- O padding-top da caixa de enquadramento passou a ser dinâmico: boxPadTop = max(28, (badgeH-16)+12), onde badgeH = sz.module + 2*sz.padY (derivado do tamanho do anel). Substituiu o pt-7 fixo em SideButtons.jsx e AdminSideButtons.jsx. Garante que o badge (mesmo grande) nunca tapa o 1.º botão.
- Testado: ALUNOS ring=62 deixa de sobrepor "Quero jogar"; DOCENTES idem. Produção: precisa redeploy.

## Feature — 22 Jun 2026: Margem do anel no badge
- Novo controlo side_(alunos|docentes)_badge_ring_margin (0-30px, default 10): define o espaço entre o anel e o bordo do badge. badgeSizes/badgeSizesA usam m -> padX=m+4, padY=m. Backend modelo+defaults; controlos no admin (Botões X, dentro da config do anel) + saveSx.
- Testado: ALUNOS margem 22 (mais folga) vs DOCENTES 10 (mais justo); padding-top dinâmico continua a evitar sobreposição com botões. Produção: precisa redeploy.

## Fix — 22 Jun 2026: Simplificação dos modos de Fundo da Home + modo "altura total centrada"
- Modos do dropdown reduzidos/clarificados: Preencher o ecrã (cover), Altura total da imagem centrada (NOVO, fit=height), Imagem inteira com margens (contain), Altura personalizada (manual). Removido o modo confuso "full_width/auto ratio".
- ChristmasBackdrop.jsx: novo fit="height" — img com h-full w-auto max-w-none, left:50
## Fix — 22 Jun 2026: Modos de Fundo da Home simplificados + modo "altura total centrada"
- Dropdown clarificado: Preencher o ecra (cover), Altura total da imagem centrada (NOVO, fit=height), Imagem inteira com margens (contain), Altura personalizada (manual). Removido o modo confuso full_width/auto.
- ChristmasBackdrop.jsx: novo fit=height -> img com h-full w-auto max-w-none, left 50% + translateX(-50%); mostra a ALTURA TOTAL da imagem centrada (corta laterais se preciso), combinavel com paralaxe.
- AdminSettings.jsx: seletor + ajuda atualizados; Posicionamento so no modo Preencher. bg_fit/bg_height_mode sao overrides em settings_x.
- Testado: altura total mostra imagem completa centrada entre cabecalho/rodape. Producao: precisa redeploy.

## Fixes/Features — 22 Jun 2026: Cartão promo (toldo/botão/inclinacoes) + previews de fundo
- BUGFIX critico: AdminSettings rebentava com "Cannot access backendUrl before initialization" (bgPreviewUrl usava backendUrl declarado mais abaixo). Corrigido para usar process.env.REACT_APP_BACKEND_URL.
- Mini-previews dos modos de fundo no admin (Definicoes X): 3 cartoes clicaveis (Preencher/Altura total/Imagem inteira) com a imagem real renderizada em cada object-fit; o ativo fica destacado. applyBgMode reutilizado pelo dropdown e pelos cartoes.
- Cartao promo: toldo de riscas agora colado exatamente ao topo da caixa do icone (largura=caixa, top:0, sobreposicao). Botao CTA passou a estar centrado em cima do rebordo inferior (absolute, translate(-50%,50%)) com inclinacao regulavel (btn_tilt). Etiqueta e subtitulo tambem com inclinacao (badge_tilt, subtitle_tilt). Todos -20..20 graus, no editor do cartao.
- Cartao cortado: corrigido o clamp da posicao below_alunos em Home.jsx (mede card.offsetHeight, maxTop = innerHeight - cardH - 16 - 30) para o cartao+botao caberem sempre no ecra.
- Backend defaults promo_card: badge_tilt/subtitle_tilt/btn_tilt = 0.
- Testado: Home (cartao completo, botao no rebordo, toldo colado) + admin (previews, sem erro). Producao: precisa redeploy.

## Fix — 22 Jun 2026: Altura minima do fundo garante ALUNOS + cartao promo visiveis
- Rearquitetura do cartao promo no modo below_alunos: deixou de ser fixed/sticky (cortava) e passa a ser renderizado INLINE dentro da coluna ALUNOS (SideButtons), logo abaixo do bloco, largura 100% da coluna. Desktop e mobile.
- PromoCard ganhou prop inline (sem wrapper fixed; width 100%). Home so renderiza o cartao fixed no modo anchor=corner.
- Home.jsx calcula promoExtraPx de forma deterministica (sem loop): B = (col.offsetHeight + 56) / (1 - side_alunos_top_pct/100); bgMinHeight = max(modo atual, B). Garante que o fundo (entre cabecalho/rodape) e alto o suficiente para mostrar ALUNOS + cartao completos.
- Testado: cartao inline abaixo do bloco ALUNOS, ambos 100% visiveis; fundo estende-se para os conter. Producao: precisa redeploy.

## Feature — 22 Jun 2026: Cartao promo mais fiel + deslocacao a esquerda
- Visual aproximado da referencia: titulo maior (30px) com contorno (WebkitTextStroke) + sombra; toldo com "neve" (cap branco arredondado por cima das riscas); rebordo dourado configuravel; botao no rebordo inferior.
- Novo campo promo_card.shift_x (default -28): no modo below_alunos desloca o cartao para a esquerda (margin-left negativo) ficando mais perto da margem esquerda que o bloco de botoes. Slider no admin (-160..40).
- Testado: card left=56 vs bloco=96 (mais a esquerda); ambos visiveis. Producao: precisa redeploy.

## Feature — 22 Jun 2026: Etiqueta do cartao (tamanho+forma) e vistas/perspetiva do cartao
- Etiqueta (badge): novo badge_size (11-30px) e badge_shape (pill/rounded/rect/ribbon/burst via clip-path). PromoCard aplica fontSize/borderRadius/clipPath/padding; clipPath desliga box-shadow. Controlos no editor do cartao.
- Cartao: novo card_view (flat/persp_left/persp_right/tilt_up/tilt_down/iso) aplica transform perspective+rotate ao cartao (transformStyle preserve-3d). Select no admin. Default flat.
- Backend defaults: badge_size 17, badge_shape pill, card_view flat.
- Testado: etiqueta maior/forma fita + perspetiva renderizam; compila. Producao: precisa redeploy.

## Feature — 22 Jun 2026: Promo Card avancado + Cores HEX + Botoes X + 2a Caixa inferior
- Promo Card: 17 formas de etiqueta, 16 perspetivas do cartao, 6 efeitos da etiqueta, efeito GLOBAL do cartao (float/pulse/swing/glow/shine/shimmer), tamanho+inclinacao do titulo, linha divisoria configuravel (11 estilos + cor + espessura + inclinacao).
- Componente ColorField (swatch+caixa hex) em TODOS os seletores de cor do Admin (Definicoes X, Botoes X, Diplomas).
- Botoes X: cores aceitam codigo HEX personalizado (ColorSelect+paletteFromColor no ClayCard, caixa hex sempre visivel) mantendo paleta nomeada; clicar na linha da tabela abre edicao; scroll suave para o formulario ao editar; tamanho de titulo/subtitulo por botao (title_size/subtitle_size).
- NOVA 2a caixa "Caixa inferior" (promo_card_2): editor completo reutilizavel (PromoCardEditor.jsx) com as mesmas opcoes do Promo Card; ativar/desativar; renderiza centrada ao fundo da imagem de fundo (desktop+mobile); default caixa branca, texto escuro, cantos arredondados, sombra (CARD2_DEFAULTS).
- Backend: novos campos promo_card_2 (dict), side button title_size/subtitle_size (int).
- Testado via screenshots (editor + Home). Producao: precisa redeploy.

## Feature — 23 Jun 2026: Portatil CSS + Etiqueta (canto inferior direito) e alinhamento exato das camadas
- ChristmasBackdrop (Overlay): alinhamento vertical exato das camadas sobrepostas relativo a imagem de fundo. "No topo"=limite superior, "No fundo"=limite inferior; vp unificado (0/50/100). transform-origin = center vp% para que o zoom in/out mantenha a ancora (limite) fixa. Vale para todos os modos (cover/contain/width).
- NOVO CornerLaptop.jsx: portatil 100% CSS (aro/moldura/dobradiça/base trapezoidal + camera + touchpad) fixo no canto inferior direito. Ecra mostra imagem (PT/EN, upload) ou gradiente. Etiqueta/balao editavel estilo "EXPERIMENTA O JOGO!" com bico, presa ao portatil (posicoes topo dir/esq/centro), bilingue, cores hex, fonte, tamanho, cantos, inclinacao, contorno, efeito (float/pulse/swing/glow/shine), offsets. Opcoes: largura, offsets, z-index, sombra, brilho, link ao clicar, esconder no telemovel, animacao flutuante.
- NOVO CornerLaptopEditor.jsx (com CORNER_LAPTOP_DEFAULTS) integrado no AdminSettings apos "Caixa inferior". Estado corner_laptop em settings_x (setCL/uploadCL). Home renderiza quando settings.corner_laptop.enabled.
- Backend: settings_x ja aceita chaves arbitrarias (corner_laptop como dict); /settings faz merge. Sem alteracoes de modelo.
- Testado: compila OK; persistencia settings_x->/settings confirmada via curl. Validacao VISUAL PENDENTE (gateway de preview em repouso). Producao: precisa redeploy.
