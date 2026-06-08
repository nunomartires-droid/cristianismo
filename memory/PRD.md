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

## Backlog
### P1 (next iteration)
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
