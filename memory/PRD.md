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

## Backlog
- P1: QR Code nos Diplomas PDF a apontar para o ranking público
- P1: Emails SMTP/SendGrid — BLOQUEADO (egress/infra do fornecedor; aguarda ação do utilizador)
- P2: Bloquear links diretos de diplomas quando indisponíveis (exceto Admin)
- P2: Área Admin para ver/exportar (CSV) subscritores da Newsletter
- P2: Tornar configuráveis limites de Health & Metrics (latência DB + submissões/min)
- P3: Refactor de server.py em routers modulares; AdminSettings.jsx demasiado grande
