# Spotter Infrastructure Overview

> **Your team, in sync.** — Architecture, multi-gym isolation, and Git deployment guide.

---

## 1. How Code Moves From Your Computers to Live Users

```mermaid
flowchart LR
    Partner["1. Partner's Computer (bay-fore branch, local SQLite)"] -->|"git push origin bay-fore"| GH_BF["2. GitHub: bay-fore branch (NOT live yet)"]
    GH_BF -->|"git fetch & merge origin/bay-fore"| You["3. Your Computer (Reviews locally)"]
    You -->|"git push origin main"| GH_Main["4. GitHub: main branch"]
    GH_Main -->|"Auto-deploys on push"| Railway["5. Railway Server (Live App)"]
    Railway <-->|"Reads & saves live data"| PG[("PostgreSQL Database (F45 + Bay Fore)")]
```

### Example Workflow: Partner Updates Bay Fore → You Push It Live

#### Step A — Your Partner Edits & Pushes to `bay-fore` (Safe Sandbox)
1. Your partner edits a Bay Fore template (for example, `SchedulerTool/templates/bay_fore/schedule/owner_home.html`).
2. He tests locally on `http://127.0.0.1:8000` using his local SQLite database (`db.sqlite3`), which never affects live users.
3. He commits and pushes to his `bay-fore` branch:
   ```bash
   git add SchedulerTool/templates/bay_fore/
   git commit -m "New Bay Fore home layout"
   git push origin bay-fore
   ```
   - This saves his work on GitHub **without** deploying to Railway or changing anything on F45 Oak & Broadway.

#### Step B — You Pull, Review, and Push to `main` (Goes Live)
1. You pull his changes onto your computer to preview them locally:
   ```bash
   git fetch origin
   git checkout main
   git merge origin/bay-fore
   ```
2. Once you've reviewed and are ready to deploy live:
   ```bash
   git push origin main
   ```
   - Railway automatically detects the push to `main`, rebuilds the app, runs any new migrations (`manage.py migrate`), and deploys to your live URL.

---

## 2. How One App Runs Two Completely Separate Gyms

```mermaid
flowchart TD
    User["User Logs In (e.g. Eric or Kevin)"] --> MW["TenantContextMiddleware (gyms/tenancy.py)"]
    MW -->|"f45-oak-and-broadway"| F45["F45 Oak & Broadway: Own data (gym_id) + Root templates (templates/)"]
    MW -->|"bay-fore"| BF["Bay Fore: Own data (gym_id) + Dedicated templates (templates/bay_fore/)"]
```

- **Django Modules (`SchedulerTool/`)**:
  - `accounts/` — Sign-in, sign-up, passwords, and user profiles.
  - `gyms/` — Multi-gym isolation (`TenantContextMiddleware`, `render_for_gym`), Studio Setup, Coach Management, and Vacations.
  - `schedule/` — Weekly Schedule, My Classes, Open Shifts, Past Weeks, Owner Home, and Spotter AI Assistant.
  - `platform_dashboard/` — Super-admin **Platform Owner Console** (`/platform/`) to view and onboard gyms.
- **Data Isolation**: Every class, template, vacation, membership, and audit log is tagged with a `gym_id`. F45 Oak & Broadway and Bay Fore can never see each other's data.
- **UI Isolation**: `render_for_gym` routes **Bay Fore** to `SchedulerTool/templates/bay_fore/` and **F45 Oak & Broadway** to `SchedulerTool/templates/`, so editing files inside `templates/bay_fore/` never changes F45 Oak & Broadway.

---

## 3. External Services & Marketing Website

```mermaid
flowchart LR
    Mkt["Spotter Marketing Site (spotter-marketing/ Next.js)"] -->|"Login links to"| App["Spotter Django App (Railway)"]
    App -->|"Emails & login links"| Resend["Resend"]
    App -->|"SMS alerts & coach invites"| Twilio["Twilio"]
    App -->|"AI Schedule Assistant (behind feature flag)"| OpenAI["OpenAI (gpt-4o-mini)"]
```

- **Resend**: Sends email notifications when shifts are released or claimed.
- **Twilio**: Sends SMS coverage alerts and **Invite a Coach** text messages.
- **OpenAI (`gpt-4o-mini`)**: Powers the **Spotter AI Assistant** (currently hidden behind `ENABLE_SPOTTER_AI=False`).
- **Marketing Website (`spotter-marketing/`)**: A standalone Next.js/Tailwind site deployed on its own Railway service whose **Login** button links to your main Spotter app.

---

## 4. Quick Reference

- **Run local dev server**:
  ```bash
  cd SchedulerTool
  python manage.py runserver
  ```
- **Run automated test suite**:
  ```bash
  cd SchedulerTool
  python manage.py test schedule accounts gyms platform_dashboard
  ```
- **Railway Environment Variables** (never stored in Git):
  - `DATABASE_URL`, `DJANGO_SECRET_KEY`, `DJANGO_ALLOWED_HOSTS`, `DJANGO_CSRF_TRUSTED_ORIGINS`
  - `RESEND_API_KEY`, `TWILIO_ACCOUNT_SID`, `TWILIO_AUTH_TOKEN`, `TWILIO_FROM_NUMBER`
  - `ENABLE_SPOTTER_AI`, `OPENAI_API_KEY`
