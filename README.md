# FitCore Gym Management

FitCore is migrated to a React frontend, Django REST Framework API, and the existing MySQL database `gym_management`. The old Express and PHP connection code has been removed. Django maps the gym's existing tables in place and uses additive migrations only for the features the schema did not yet contain.

## Existing database inspection

The live database was inspected read-only before migrations. It contains the original gym tables (`members`, `trainers`, `workout_plans`, `attendance`, `diet_plans`, `member_diet`, `equipment`, and `trainer_schedule`) plus existing `users`, `membership_plans`, `payments`, and Django auth tables. The custom `users` rows use bcrypt hashes and roles; Django preserves and verifies those member accounts, upgrading a member's hash to Django's password hasher after a successful login. Existing legacy admin rows remain usable. New admins use Django's built-in staff/superuser account model.

The Django models for existing gym tables use `managed = False`: `migrate` does not recreate, rename, truncate, or delete those tables or their records. The `gym` migration adds only reset-token, refresh-token, contact-inquiry, and member-workout-assignment tables, along with any missing Django admin/session support tables. `database.sql` is the older base schema and does not describe every table currently in MySQL; do not use it to reset or replace this live database.

## Project layout

```text
src/                    React pages and dashboards
public/config.js        Runtime Django API URL and optional demo video URL
django_backend/config/  Django settings, ASGI and WSGI entry points
django_backend/gym/     DRF endpoints, auth, serializers, models, migration and tests
database.sql            Legacy starter schema reference
vercel.json             Vercel static build and client-route fallback
```

## Local setup

Use Node.js and Python, then configure the existing database connection in `.env` at the project root or `django_backend/.env`. Copy `.env.example` as a template and set the actual MySQL host, username, password, and database name. Do not commit `.env`.

In the project root, install and start the React/Vite frontend:

```powershell
npm install
npm run dev
```

In a second terminal, install Django dependencies, verify the schema mapping, and run the additive migrations:

```powershell
cd django_backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python manage.py check
python manage.py migrate
```

To populate the database with synthetic demo records after migrations, run:

```powershell
python manage.py seed_demo_data
```

The command is repeatable, adds only missing records, and does not create login accounts or send inquiry emails. Demo records are labeled and use reserved `example.test` email addresses.

To add reusable starter diet and workout templates without creating members or assigning plans, run:

```powershell
python manage.py seed_starter_templates
```

For the first-week member program, run:

```powershell
python manage.py seed_week_one_program
```

This repeatable command creates the Week 1 diet/workout templates, assigns only missing current plan types to active members (using today as their start date), and adds missing bench and exercise-mat usage guides. It does not replace existing plans or add physical inventory or attendance records. New member registrations receive the plans they do not already have, dated from their join date. After seven days, the Admin Overview reminds staff to review the Week 1 plans; nothing is changed automatically. Replace plans from **Diet Plan Management → Assignments**.

Create the first Django admin interactively. Django hashes the password; no default password is shipped:

```powershell
python manage.py createsuperuser
```

Run the API locally:

```powershell
python manage.py runserver 0.0.0.0:8000
```

Set the frontend API URL in `public/config.js` for local development if needed:

```js
window.APP_CONFIG = {
  API_BASE_URL: "http://127.0.0.1:8000/api",
  DEMO_VIDEO_URL: ""
};
```

Open `http://localhost:5173` after `npm run dev`. Keep Django running in a second terminal at `http://127.0.0.1:8000`; the frontend uses that as its local API by default. Do not open port 8000 or the old Node URL expecting the API server to serve the React site. Member accounts can register from **Member Login → Create your member account**. Members that an administrator added with an email can claim that active member record by registering with the same email.

## Available features

- Separate responsive Home, About, Features, Contact, and Demo pages with mobile navigation, smooth transitions, and scroll reveals.
- Public membership pricing reads active plans from Django. If no plans exist, the landing page shows clearly labeled sample rates from `public/config.js`; update those sample amounts before publishing. Configure `CONTACT_EMAIL`, `CONTACT_PHONE`, `CONTACT_ADDRESS`, and `CONTACT_HOURS` in that same file to show the gym's real contact details.
- The contact form stores submissions in the existing MySQL inquiry table and emails them through Django SMTP with the sender set as `Reply-To`. It includes validation, an empty-field spam trap, five submissions per hour per IP, and UUID-based duplicate prevention. Admins can read, mark, and delete messages from **Contact Messages**.
- Member registration, email/password login, logout, one-time password reset, and a personal dashboard with profile, membership, expiry, attendance, payments, and current assigned diet/workout plans.
- Django admin login with `createsuperuser`, staff-role checks, protected admin APIs, refresh-token rotation, and logout revocation.
- Admin dashboard statistics for total/active/inactive members, trainers, paid revenue, pending payments, upcoming expiry, attendance, and equipment.
- Search and CRUD for members, trainers, memberships, attendance, payments, workouts, diets, diet assignments, equipment, and trainer schedules.
- The member Equipment tab displays inventory condition and usage/safety guides, with optional privacy-enhanced embedded YouTube tutorials. Admins can add a public YouTube watch link and publisher in Equipment Guide management.
- Membership and workout assignment, plus monthly revenue, member, and attendance reports.
- Member-editable wellness profiles, admin-entered calorie targets on diet plans, automatic first-week starter plans when a member lacks a plan, and seven-day plan-review reminders.
- Contact messages are stored in MySQL. Contact email delivery requires SMTP environment variables; local placeholders intentionally return an email configuration error instead of a false success. Password reset may use the console backend locally.
- The project contains no demo video. The Demo page clearly shows a placeholder; add your own MP4 under `public/` and set `DEMO_VIDEO_URL` in `public/config.js` to enable the native video controls.

## Vercel and Django deployment

Import the repository into Vercel. The build command is `npm run build`, output is `dist`, and client routes fall back to the React entry point. Set `API_BASE_URL` in `public/config.js` to the separately hosted Django `/api` URL. Configure Django `DJANGO_ALLOWED_HOSTS` and `CORS_ALLOWED_ORIGINS` with the deployed Django host and exact Vercel site origin. Use HTTPS, `DJANGO_DEBUG=false`, a unique random `DJANGO_SECRET_KEY`, and environment-managed database and SMTP credentials in production.

Example production Django process command from `django_backend/`:

```text
gunicorn config.wsgi:application
```

The reset-email link uses the first configured CORS origin, so put the production Vercel origin first in `CORS_ALLOWED_ORIGINS`. Configure SMTP variables in the hosting environment for real email delivery.

## Tests and API reference

```powershell
cd django_backend
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py test
```

See [api.md](api.md) for the full endpoint list, data contract, authentication behavior, and deployment configuration.
#   g y m - m a n a g e m e n t - s y s t e m  
 