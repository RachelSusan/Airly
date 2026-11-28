# Tasks and Progress: Airly

Deadline: **29 Nov 2026, 11:59 PM IST** · Submissions: at most 3 · Video mandatory

Legend: `[ ]` to do · `[x]` done · `[~]` in progress

## Day 1: 26 Nov: Foundations
- [x] Project docs (README, Agents, CLAUDE, PRD, design system, architecture, database, API, security, accessibility, code style, testing, AI prompts, impact methodology, deployment, tasks)
- [ ] Plan the extra options (to be discussed)
- [x] Repo scaffolding: `.gitignore`, `.env.example`, `requirements*.txt`, `pyproject.toml`, `LICENSE`
- [x] First commit and push to `main`
- [x] `app/config.py`, `app/main.py` with security headers and a health endpoint
- [x] Services: Open-Meteo air quality, weather, geocoding, TTL cache (checked against the live API)
- [x] Backup weather from MET Norway when Open-Meteo weather is unavailable (seen on Render)
- [x] Engine: `aqi.py`, `risk.py`, `windows.py`, `ventilation.py`, `checklist.py`, `exposure.py`, `impact.py`
- [x] Unit tests for the engine and services (120 tests, 99% coverage)
- [x] CI workflow (lint, tests with coverage gate, `pip-audit`)

## Day 2: 27 Nov: AI and UI
- [x] `app/ai`: client, prompts, schemas, tools, fallback, planner, assistant, simulator
- [x] Endpoints: `/api/air`, `/api/geocode`, `/api/plan`, `/api/chat`, `/api/scenarios`, `/api/simulate`
- [x] Rate limiting, 32 KB body limit, consistent error format
- [x] API tests (AI mocked) and static accessibility checks (181 tests, 97% coverage)
- [x] Frontend: tokens and base CSS, dashboard, planner, family profiles, checklist, chat, simulator
- [~] Accessibility pass: labels, live regions, skip link, text + icon badges, mobile reflow done; NVDA and Lighthouse checks pending
- [x] Neighbourhood air map (OpenStreetMap + modelled AQI grid), location chip on every location-based view
- [x] Light, calm, green theme; before/after COâ‚‚ chart in the simulator
- [x] Professional redesign (floating glass nav, photo hero, olive accent, Manrope); animation removed
- [x] Family: relationship, travel and school per member; personal plans per member in the Day planner
- [x] Tested the AI path live with a real `GEMINI_API_KEY`: chat (tool calls), planner and simulator all answered by Gemini; busy models fall back automatically
- [x] 12-hour times and dates everywhere (UI, AI facts, backups); week / month AQI trend
- [x] Deployed on Render: https://airly.onrender.com (Singapore, free plan, auto-deploy from main)
- [ ] **Submission 1** (baseline, all modules working)

## Day 3: 28 Nov: Polish and proof
- [x] Checked every emission factor against sources; values updated and confidence marked (`impact_methodology.md`)
- [ ] School activity planner and auto-refresh change highlights
- [ ] Security checklist (`security.md` §11) and `pip-audit`
- [ ] Coverage â‰¥ 80%; Lighthouse a11y â‰¥ 95
- [ ] README final: screenshots (small), live link, assumptions
- [x] Record the demo video: https://youtu.be/jif9sAX5RC8
- [ ] **Submission 2** with video

## Day 4: 29 Nov: Buffer
- [~] Fix anything found in review
  - [x] Rate limit could be dodged with a fake `X-Forwarded-For` header: the app now reads the visitor's IP from the right of that header, and uvicorn no longer trusts it (`security.md` §4)
  - [x] Nav links were 3.5:1 over light page content: glass darkened to 75% (now 6.7:1), with a contrast test
  - [ ] Live `/api/air` returned 503 on Render (28 Nov) while Open-Meteo answered from other networks: check the Render logs for `upstream_error`
- [ ] **Submission 3** only if it is clearly better

## Pre-submission checklist
- [ ] Repo public, single `main` branch, under 10 MB
- [ ] README covers vertical, approach and logic, how it works, assumptions
- [ ] Live URL works; fallback works without the AI
- [ ] All tests and lint pass in CI
- [x] Video link (unlisted YouTube) works in a private window
