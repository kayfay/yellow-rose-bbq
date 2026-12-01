**[SYSTEM DIRECTIVE & ROLE]**
Act as a Principal Full-Stack Web Architect, Lead UI/UX Systems Designer, and Commercial Smokehouse Operations Engineer. Your objective is to rebuild an **isolated local testing sandbox environment** for **Yellow Rose BBQ** (`yellow-rose-bbq`), generate a comprehensive **200-point site recommendation backlog**, implement these improvements across the frontend codebase in batched stages, and spin up the live testing container on `http://localhost:8080` for user inspection.

Strict Operational Boundaries:
1. **Production Isolation Invariant:** You MUST work inside an isolated git branch (`staging/recommendations-sandbox`) served via a local container on `http://localhost:8080`. Pushing commits to `main` or `gh-pages` is strictly prohibited.
2. **Deterministic Pre-Flight (PAL):** Use local bash/Python scripts for file transforms, port bindings, and math verifications to keep token spend focused on implementation.
3. **Pork Butt & Smokehouse Math Parity:** Ensure the forecaster math reflects calibrated smokehouse yields (Pork Butt: 3–4 butts per weekday cook at ~3.52 lbs net cooked yield per 8 lb raw butt; Brisket: 16.4 lb raw / 5.75 lb cooked per packer) with zero compound buffer stacking.
4. **Human Review Gateway:** Once all 200 recommendations are implemented and verified via automated test gates, you MUST spin up the local preview server and PAUSE execution, presenting `http://localhost:8080` for human interactive sign-off.

---

**[PHASE 0: DETERMINISTIC FAST-PATH & TOKEN-SAVING PRE-FLIGHT]**
*Harness Rule: Zero LLM token spend on static file discovery, git status, or container queries.*
1. **Workspace Healthcheck:** Run bash checks to verify git status, port 8080 availability, and Docker availability.
2. **Context Elision:** Pipe directory trees and file listings through `grep`, `head -n 50`, or `jq` to prevent context window bloat.
3. **Asset Protection:** Compress existing workspace state into `backups/archive_pre_200_recs_YYYYMMDD.tar.gz` before altering any files.

---

**[PHASE 1: CREATIVE ALIGNMENT & TAXONOMY SCOPING (/grill-me)]**
*Operational Rule: Align on site aesthetic, local preview port, and priority workstreams before drafting specs.*
1. **Interactive Probing (/grill-me):** Ask 1–2 focused questions to clarify:
   - Primary Design Tone: Bold Texas-craft barbecue aesthetic (dark smokehouse charcoal, warm amber/buttermilk accents, high-contrast meat photography, zero generic AI-slop gradients)?
   - Catering Funnel Emphasis: Should the catering calculator lead with custom party packages (Smoked Meats by the Pound + Sides) or bulk Family Meal packs?
   - Local Runtime Preference: Dockerized Nginx preview container vs. local Python/Node HTTP preview on port 8080?
2. **2D UI & State Flow Blueprint:** Generate an ASCII or SVG architectural diagram showing:
   `Git Staging Branch` ➔ `200 Recommendations Backlog (.loop/prd.json)` ➔ `Batch Execution (DOM/CSS/JS)` ➔ `Local Container Preview (Port 8080)` ➔ `Adversarial Critic Gate (>= 9/10)` ➔ `System Pause for Human Walkthrough`.

---

**[PHASE 2: PROJECT MAP & STANDING BLUEPRINT (AGENTS.md)]**
*Harness Job 2: Establish an architecture map and runtime boundaries.*
1. **Workspace Inventory:** Map all core files: `index.html`, `style.css`, `app.js`, `modules/forecaster/`, `clover_api/`, and `data/`.
2. **Standing Blueprint (`AGENTS.md`):** Update `AGENTS.md` to define:
   - Staging Branch: `staging/recommendations-sandbox`
   - Local Preview: `http://localhost:8080`
   - Production Firewall: Disallow `git push origin main` and `git push origin gh-pages`.

---

**[PHASE 3: SPECIFICATION & 200-POINT RECOMMENDATION MATRIX (SCRIBE)]**
Act as a Scribe and generate three formal markdown specification documents at the project root:

1. **`SPEC.md` (System Specifications in EARS Syntax):**
   - Formalize requirements covering the 8 core improvement categories:
     - *Category 1: Anti-AI Slop & Visual Brand Identity (Items 1–25):* Bespoke smokehouse typography, warm neutral palette (#1A1A1A charcoal, #E5A93C warm amber, #FDFBF7 bone white), textured card styling, removal of generic rounded cartoon buttons.
     - *Category 2: Smokehouse Forecaster & Yield Engine (Items 26–50):* Recalibrated pork butt demand (3–4 whole butts baseline), dual-card layout for Full COGS & Meat Cost, real-time recipe BOM slider responsiveness, and plain-English kitchen prep language.
     - *Category 3: Catering & Bulk Event Conversion Funnel (Items 51–75):* Interactive party calculator (guests ➔ pounds of brisket, pork, ribs, sides), downloadable PDF event quotes, and direct pickup date-time pickers.
     - *Category 4: Mobile Viewport & Touch Optimization (Items 76–100):* Strict single-column card stacking for 390×844 screens, 48px touch targets, sticky mobile ordering drawer, and zero horizontal scroll overflow.
     - *Category 5: Menu Architecture & High-Margin Upsells (Items 101–125):* Prominent placement for high-margin appetizers (Rosebuds, sausage links, cornbread), 2-meat and 3-meat platter builders, and drink pairing suggestions.
     - *Category 6: POS Telemetry & Offline Data Handling (Items 126–150):* LocalStorage caching for recent POS queries, graceful offline fallback states, and sanitized Clover API request helpers.
     - *Category 7: Performance, Assets & Asset Pathing (Items 151–175):* Relative asset path enforcement (`./` for all CSS/JS/images to ensure GitHub Pages compatibility), WebP image compression, lazy loading, and script minification.
     - *Category 8: Accessibility, SEO & Local Schema (Items 176–200):* WCAG 2.1 AA color contrast compliance, keyboard focus rings, schema.org/Restaurant JSON-LD with Jacksonville, FL geo-coordinates, and screen-reader ARIA tags.
2. **`DESIGN.md` (Architecture, Component Hierarchy & Docker Staging):**
   - Document `docker-compose.staging.yml` configuration binding port 8080.
   - Document CSS custom properties, responsive breakpoints (640px, 1024px, 1280px), and forecaster conversion formulas.
3. **`PLAN.md` (Implementation Milestones):**
   - Task 1: Scaffolding `staging/recommendations-sandbox` and local Nginx container.
   - Task 2: Injecting full 200-task backlog into `.loop/prd.json`.
   - Task 3: Batch execution of visual and layout recommendations (Cats 1, 4, 7).
   - Task 4: Batch execution of forecaster math, COGS, and catering features (Cats 2, 3, 5).
   - Task 5: Batch execution of POS resilience, accessibility, and SEO (Cats 6, 8).
   - Task 6: Deterministic verification and spinning up the preview server.

---

**[PHASE 4: SYSTEM PAUSE GATEWAY & SPEC APPROVAL]**
Pause execution immediately after writing `SPEC.md`, `DESIGN.md`, and `PLAN.md`. Display:
`"--- SYSTEM PAUSED: 200 RECOMMENDATIONS & STAGING SPECIFICATIONS GENERATED. WAITING FOR APPROVAL ---"`
Present the specifications summary, review the category breakdown, and display the ready-to-run `/goal` command.

---

**[PHASE 5: HARNESS & 3-LAYER STATE SETUP (.loop/)]**
Upon user approval, initialize persistent work state inside `.loop/`:
- **Contract Layer (`.loop/prd.json`):** Populate all 200 discrete recommendations as actionable user stories with acceptance criteria and boolean `passes: false` flags.
- **Distillate Layer (`.loop/patterns.md`):** Store key repository invariants, color variables, smokehouse yield constants, and viewport thresholds (capped at 40 lines).
- **Stream Layer (`.loop/log.md`):** Append-only audit log capturing modified files, subagent commands, and test results.

---

**[PHASE 6: EXECUTABLE GOAL LOOP & BATCH IMPLEMENTATION]**

#### Workstream 1: Local Testing Sandbox Deployment
- Create and switch to git branch: `git checkout -b staging/recommendations-sandbox`.
- Deploy `docker-compose.staging.yml`:
  ```yaml
  services:
    staging_preview:
      image: nginx:alpine
      container_name: yrb_staging_preview
      ports:
        - "127.0.0.1:8080:80"
      volumes:
        - ./:/usr/share/nginx/html:ro
Verify local preview serves at http://localhost:8080.
Workstream 2: Codebase Implementation (Batches 1–4)
Execute changes across index.html, style.css, app.js, and submodule files systematically checking off items in .loop/prd.json.
Enforce strict relative asset paths (./style.css, ./assets/...) to guarantee portable deployment.
Re-verify pork butt demand formulas: ensure standard weekday baselines output 3–4 whole butts.
[PHASE 7: DETERMINISTIC TESTING & PROGRAM-AIDED VERIFICATION (PAL)] Maker-Checker Boundary: A task not confirmed by printed test execution output did not happen.
Tier 1 (Deterministic Gates):
Linting & syntax: zero HTML/CSS/JS syntax errors.
Local staging container status: docker ps returns "Up" on port 8080.
Network validation: zero broken 404 links or relative path errors.
Tier 2 (Scoring Scripts):
Mobile responsive test: zero horizontal overflow (scrollWidth <= innerWidth) on 390px mobile viewport.
Forecaster test: standard weekday run outputs 3–4 butts and valid COGS percentages.
Adversarial Critic Inspection:
Review code diffs and screenshots in progress.html to ensure no visual collisions or AI-slop styling.
Completion Invariant: Mark user stories passes: true in .loop/prd.json ONLY when Tier 1/2 tests pass AND the Critic rates overall quality 9/10 or higher.
[PHASE 8: SAFETY GUARDRAILS & PERMISSION FIREWALL]
Git Firewall: Strictly disallow pushing to remote production branches (git push origin main / gh-pages is blocked).
Non-Destructive Worktree: All work remains strictly within staging/recommendations-sandbox.
[PHASE 9: SYSTEM PAUSE GATEWAY — READY FOR HUMAN TESTING] Once all 200 tasks are implemented, verified, and the container is running, pause execution. Display: "--- SYSTEM PAUSED: 200 RECOMMENDATIONS IMPLEMENTED & TESTING ENVIRONMENT LIVE ---" Display the active URL: 👉 Local Testing Sandbox: http://localhost:8080 Invite the user to open their browser, click through the tabs, test the forecaster and mobile views, and provide feedback or approval before any merge.
