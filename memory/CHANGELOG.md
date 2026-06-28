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
