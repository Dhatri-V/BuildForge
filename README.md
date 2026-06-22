# BuildForge

BuildForge is a React + Flask application that helps students find project teammates and personalized open-source opportunities. SQLite is the zero-configuration default; MySQL remains supported through `DATABASE_URL`.

It includes project collaboration workspaces, owner applicant review, accepted project members, task boards, notifications, saved open-source opportunities, and a simple portfolio builder.

## Stack

- Frontend: React + Vite
- Backend: Flask + Flask-SQLAlchemy
- Database: SQLite by default, or MySQL through PyMySQL
- Recommendations: simple skill, interest, and availability scoring

## Project Structure

```text
BuildForge/
  backend/
    app.py
    seed.py
    requirements.txt
    .env.example
  frontend/
    index.html
    package.json
    vite.config.js
    .env.example
    src/
      main.jsx
      styles.css
  database/
    schema.sql
    seed.sql
  README.md
```

## Quick Start

Create and seed the backend:

```bash
cd backend
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
python seed.py
python app.py
```

In a second terminal, start the frontend:

```bash
cd frontend
npm install
npm run dev
```

Open `http://127.0.0.1:5173`. Demo accounts such as `anya@buildforge.dev` use:

```text
password123
```

## Optional MySQL Setup

### Create the MySQL database

From the repository root:

```bash
mysql -u root -p -e "CREATE DATABASE IF NOT EXISTS buildforge CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;"
```

Optional SQL schema and sample data:

```bash
mysql -u root -p buildforge < database/schema.sql
mysql -u root -p buildforge < database/seed.sql
```

Demo seeded accounts use:

```text
password123
```

## Data Flow

BuildForge project data comes from the configured SQL database. The frontend does not generate marketplace projects.

1. `python seed.py` creates sample users, profiles, skills, projects, applications, and open-source opportunities.
2. Flask-SQLAlchemy writes that data into SQLite or MySQL tables.
3. React calls Flask API routes such as `/api/projects`, `/api/projects/<id>`, and `/api/dashboard`.
4. Flask reads the database, calculates recommendation scores, and returns JSON.
5. React renders cards, project details, application status, and recommendation lists from that JSON.

Main tables:

- `users`: login accounts and password hashes.
- `profiles`: builder profile fields such as name, stack, interests, level, availability, GitHub, and LinkedIn.
- `skills`: reusable skill names.
- `user_skills`: many-to-many user skill links.
- `projects`: project posts with title, description, domain, roles, duration, difficulty, owner, and status.
- `project_required_skills`: many-to-many project skill links.
- `applications`: join requests with applicant, project, message, and status.
- `project_members`: accepted teammates for projects.
- `tasks`: workspace task board items.
- `notifications`: in-app application and project activity notifications.
- `open_source_opportunities`: seeded open-source issue recommendations.
- `saved_opportunities`: saved opportunity links for users.

## ML Recommendations

BuildForge uses [backend/ml_recommender.py](backend/ml_recommender.py) for simple ML ranking.

- It builds a text profile from user skills, interests, tech stack, and experience level.
- It builds text records for projects and open-source opportunities.
- It uses a lightweight TF-IDF vectorizer and cosine similarity scorer implemented in Python.
- API responses include `match_score` as a percentage and `why_it_matches` as a short reason.
- If scikit-learn is unavailable or there is not enough text, the backend falls back to skill/domain matching.

## Project And Application Data

- Seed projects come from `backend/seed.py` when you run `python seed.py`.
- Created projects come from the Create Project form in the React Marketplace.
- Both seeded and user-created projects are stored in the MySQL `projects` table.
- Project skill links are stored in `project_required_skills`.
- Applications are stored in the MySQL `applications` table.
- Accepted applicants are stored in `project_members`.
- Workspace tasks are stored in `tasks`.
- Notifications are stored in `notifications`.
- `Pending` means the applicant has applied, but the project owner has not accepted or rejected the application yet.
- Application rows also store role applied for, message, and relevant link.
- Project owners review applicants from Dashboard → Created projects. They can Accept or Reject each applicant.
- Applicants see their updated application status in Dashboard → Your applications.

## Install Backend Dependencies

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

SQLite requires no `.env`. To use MySQL, set:

```text
DATABASE_URL=mysql+pymysql://root:password@localhost:3306/buildforge
FRONTEND_ORIGINS=http://localhost:5173,http://127.0.0.1:5173
```

If your MySQL has TCP enabled on port `3306`, `MYSQL_UNIX_SOCKET` can be removed. Homebrew MySQL on this machine is currently running with `skip_networking=ON`, so Flask uses `/tmp/mysql.sock`.

## Create Tables With Flask

Run this after the `buildforge` database exists:

```bash
cd backend
source .venv/bin/activate
flask --app app init-db
python seed.py
python app.py
```

## Start Backend

```bash
cd backend
source .venv/bin/activate
python app.py
```

Health checks:

```bash
curl http://127.0.0.1:5000/
curl http://127.0.0.1:5000/api/health
```

Optional admin panel:

```text
http://127.0.0.1:5000/admin
```

Set `ADMIN_ENABLED=true` to register the Flask-Admin panel. It is disabled by default and should not be exposed publicly without an authentication layer.

## Start Frontend

In a new terminal:

```bash
cd frontend
npm install
cp .env.example .env
npm run dev
```

Ensure `frontend/.env` contains:

```text
VITE_API_URL=/api
```

Open:

```text
http://127.0.0.1:5173
```

`http://localhost:5173` also works. In local development Vite proxies `/api` to Flask, so session cookies stay on the same browser origin and protected routes do not lose authentication.

## Signup Test

1. Open `http://127.0.0.1:5173`.
2. Click `Need an account? Sign up`.
3. Enter a new email, for example `test1@buildforge.dev`.
4. Enter any password with at least one character.
5. Submit the form.
6. You should land on the dashboard and see recommendations, applications, and projects.

If signup fails, check:

- Flask is running at `http://127.0.0.1:5000`.
- `curl http://127.0.0.1:5000/api/health` returns `{"status":"ok"}`.
- MySQL is running and `buildforge` exists.
- `backend/.env` has `DATABASE_URL=mysql+pymysql://root:password@localhost:3306/buildforge`.
- If MySQL has `skip_networking=ON`, `backend/.env` also has `MYSQL_UNIX_SOCKET=/tmp/mysql.sock`.
- `frontend/.env` has `VITE_API_URL=/api`, or no `frontend/.env` exists so the default `/api` proxy is used.
