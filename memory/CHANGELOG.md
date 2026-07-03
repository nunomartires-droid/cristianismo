# Changelog

## 2026-06-28 — Quiz gameplay: option labels, penalty counter, intro window
- **Option labels (A/B/C/D) destacados** em `QuizPlay.jsx`: crachá sólido (var(--btn-text) bg / var(--btn-bg) letra) + divisória, distinto do texto da resposta (resolve confusão quando a resposta é um número).
- **Contador de penalizações** na área do tempo (`quiz-penalty-area`): total a vermelho `+Xs`, flash transitório `+Ns` ao errar (CSS `quiz-penalty-flash`), opção errada fica vermelha. Ecrã final (`QuizComplete.jsx`) já mostra tempo usado / penalizações / total.
- **Janela de introdução + contagem 3-2-1**: fases `intro → countdown → playing`. Timer só arranca após countdown. Mensagem pedagógica predefinida PT/EN (texto fornecido pelo cliente). CSS `quiz-countdown-num`.
- **Admin (Aparência do Quiz)**: `quiz_intro_enabled`, `quiz_intro_title_pt/en`, `quiz_intro_message_pt/en`, `quiz_intro_button_pt/en`.
- Testado e2e via screenshots (intro→countdown→playing→wrong=+10s).

## 2026-06-27 — Definições principal & harmonização
- Bloco "Sobre o concurso" (texto + 4 cartões com elfos), faixa verde de informação, alinhamentos, espaçamentos verticais, raio dos cantos.
- Paleta de botões: todos planos (`fmt-flat`) + cores natalícias remapeadas (`BUTTON_COLORS`).
- Cabeçalho/rodapé harmonizados (verde/dourado); footer bg verde-escuro `#123D28`.
- Linha 3 do título principal; imagem principal PT/EN independente (`main_img`/`main_img_en`).
- Posições do countdown alinhadas com bloco principal (mh_below_title/buttons/band, mh_above/below_about, mh_below_strip).
- Toggle ativo/desativo da etiqueta do countdown.
- Responsividade mobile (iOS/Android): grids colapsam, título com clamp().
- BUGFIX: `mh` no AdminMainSettings deixava de ser reinicializado em cada refresh (apagava uploads); agora carrega só 1x.
- Elfos laterais e dos cartões gerados (estilo elfos.png) com remoção de fundo axadrezado (dechecker via scipy).

## 2026-06-30 — Logo do site igual ao EUDACTICA + config do anel
- Migração final: secções "Diplomas" e "Ranking público" movidas de "Outras definições" (ex-"Definições X") para a página Admin → Diplomas.
- Separador "Definições X" renomeado para "Outras definições".
- Título da zona de treino: PT "Escolhe uma prova de treino!" / EN "Choose a practice test."
- Coluna PDF no separador Quizzes: gera PDF (PT/EN) com perguntas ativas (zona1 sem valores de tempo/penalizações, zona2 imagem, zona3 enunciado+opções). Backend: quiz_sheet.py + GET /api/admin/quizzes/{id}/questions-pdf.
- Ícone+cor por prova configuráveis no Admin (cores distintas automáticas por botão na zona de treino). lib/quizIcons.js.
- Logo do cabeçalho: carregada imagem EUDACTICA (cérebro) e painel completo de configuração do anel (estilo, espessura, distância, animação, velocidade, direção, intensidade, cores principal/secundária/brilho, tamanho, link, pré-visualização). HeaderLogoRing.jsx config-driven.
- Definições do anel alinhadas ao site de referência: solid, 3px, gap 2px, glow #ff00c8 pulsante, cor #000000, tamanho 54px.
- Botões da faixa (MainHero band buttons): adicionados controlos de Posição horizontal (X) e vertical (Y) por botão no Admin (AdminMainSettings.jsx), a par do Tamanho da fonte já existente. MainHero.jsx BtnCard aplica transform: translate(b.pos_x, b.pos_y). Verificado por screenshot (Admin renderiza controlos para todos os botões). [2026-07-01]
- Botão "Repor predefinições" por secção do hero (AdminMainSettings.jsx): cada secção (Título superior, linhas 1-3, Texto, Botão 1/2, Imagem principal, Faixa de botões, Sobre o concurso, Faixa de informação) tem botão "Repor" que restaura só as chaves dessa secção a partir de MAIN_HERO_DEFAULTS, com confirmação. Helpers resetKeys/resetBtn. Verificado por screenshot (7 testids presentes + click com confirm). [2026-07-01]
- Deploy Produção: deployment_agent -> PASS, sem bloqueadores (env ok, CORS ok, compila, supervisor ok). Timeout K8s anterior provavelmente transitório; recomendado novo deploy. Otimização não-bloqueante sugerida: rankings.py:16 usa .to_list(100000) sem paginação (pico de dezembro). [2026-07-01]
- Mobile: imagem do logo do hero e todos os botões (b1/b2 + faixa) centram-se no ecrã em <=768px; deslocamentos X/Y do desktop ignorados no mobile via classes mh-main-img-el / mh-hero-btn / mh-hero-btns / mh-band-btn-el em App.css. [2026-07-01]
- Popup dos botões (MainHero) abre agora alinhado ao topo, logo ABAIXO do cabeçalho (mede altura real de site-header-wrap), em vez de centrado no ecrã. Cabeçalho continua visível/não escurecido. Verificado por e2e (overlay top = header bottom = 130px). [2026-07-01]
- Ticker do cabeçalho: máx. de velocidade aumentado de 120s para 600s (AdminEffects.jsx). [2026-07-01]
- Modal do Home (home-text-modal em Home.jsx) tambem passa a abrir abaixo do cabecalho (top=headerH, items-start), tal como o popup do MainHero. Havia DOIS popups distintos; ambos corrigidos. Verificado por e2e (overlay top=header bottom=130px). [2026-07-01]
- Adicionado scroll-padding-top global (150px desktop / 140px mobile) em App.css: evita que o topo das paginas (titulo/1o campo) fique escondido atras do cabecalho sticky quando o browser rola para um input focado (teclado mobile) ou ancora. Corrige o corte no topo da pagina de login /compete relatado no mobile. [2026-07-01]
- ScrollToTop reforcado (App.js): define window.history.scrollRestoration='manual' e repoe scroll a 0 em dois momentos (imediato + requestAnimationFrame). Corrige paginas de link (ex.: /rules via REGULAMENTO) abrirem roladas para baixo em telemoveis reais. Verificado por e2e (scrollY=0 apos click com home rolada a 900px). [2026-07-01]
- ScrollToTop: migrado para useLayoutEffect (reset de scroll antes do paint) + scrollRestoration=manual + rAF + setTimeout(120). Objetivo: garantir que paginas curtas (ex.: /rules, /compete) abrem no topo mesmo vindo de uma home muito longa e rolada. Verificado por e2e em varios cenarios (scrollY=0, titulo visivel). Caso persista para o utilizador, e cache do browser (bundle antigo). [2026-07-01]
- ROOT CAUSE FIX do scroll: index.css tinha html,body,#root { height:100% } que quebrava o scroll do documento (window.scrollY nao refletia o scroll real -> ScrollToTop nao repunha o topo em browsers reais). Trocado para min-height:100%. Agora o window e o scroller real (scrollY=1228 no fundo da home vs 0 antes) e todas as paginas abrem no topo consistentemente ao clicar qualquer botao. ScrollToTop tambem reforcado (useLayoutEffect + reset documentElement/body/scrollingElement). [2026-07-01]
- Intro de entrada "retroexplosao" + selecao de idioma (IntroSplash.jsx / AdminEffects.jsx / models.py / App.css): novo efeito de entrada retro-explosion (raios sunburst rotativos + flash + burst da imagem). Modo "Selecao de idioma": 2 botoes PT/EN + legenda configuravel; a imagem so desaparece apos escolher idioma, e a escolha define o idioma do site (setLang + localStorage). Frequencia "Só na 1.ª visita" (localStorage introShownEver). Novos campos admin: intro_overlay_color, intro_anim_speed, intro_language_select, intro_caption_pt/en. Verificado e2e: intro aparece na 1a visita, clique EN muda site para ingles e fecha. [2026-07-02]
- Admin Efeitos: botao "Pre-visualizar intro" (IntroPreview em AdminEffects.jsx) que renderiza o overlay da intro com os valores nao guardados do formulario (raios/imagem/legenda/botoes idioma), com botao Fechar. Nao persiste nem muda o idioma do site. Verificado por e2e. [2026-07-02]
- Concurso: registo de DESISTENCIA + single-use reforcado (play.py / credentials.py / diplomas.py / rankings.py / Compete.jsx / AdminCredentials.jsx). Ao INICIAR o jogo cria-se logo um registo provisorio de participacao com abandoned=True (marca credencial used=True e bloqueia reutilizacao mesmo sem submeter). Ao submeter, esse registo e ATUALIZADO com o resultado real (abandoned=False). Se o aluno sai/desiste sem submeter, fica registada a desistencia. compete/start passa a bloquear se ja existe participant OU participation. Desistencias excluidas do ranking (admin, publico, diplomas, media). Tabela de credenciais e vista de resultado mostram "Desistencia". Verificado e2e via API (desistencia bloqueia replay; submit atualiza; ranking exclui desistentes). [2026-07-02]
