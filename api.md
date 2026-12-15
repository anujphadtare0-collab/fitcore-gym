# FitCore API contract

The React browser app calls Django REST Framework directly. Set `API_BASE_URL` in `public/config.js` to the HTTPS API root ending in `/api`, for example `https://gym-api.example.com/api`, or provide the Vercel build variable `VITE_API_BASE_URL`. For Vercel, add `VITE_API_BASE_URL` in **Project Settings → Environment Variables** for Production, set it to the real deployed Django URL ending in `/api`, then redeploy. Locally, Vite runs at `http://localhost:5173` and Django at `http://127.0.0.1:8000`. All route paths below are relative to that root and use trailing slashes.

## Deployment and database behavior

- The Django app connects to the existing `gym_management` database using `DB_HOST`, `DB_PORT`, `DB_NAME`, `DB_USER`, and `DB_PASSWORD` environment variables.
- Existing gym tables are mapped with unmanaged Django models and are not recreated by Django migrations. Preserve the MySQL tables and records.
- Additive Django migrations create the contact inbox, refresh-token, workout-assignment, password-reset, and equipment-guide tables plus Django's missing admin log and session tables. Migration `0003` seeds 14 educational equipment guide entries into `gym_equipment_catalog`; it does not alter or claim the gym's physical inventory. No existing gym records are deleted or rewritten.
- Configure Django's `ALLOWED_HOSTS` for the Django server hostname. Configure `CORS_ALLOWED_ORIGINS` with the exact Vercel origin, such as `https://fitcore.example.com`; avoid `*` in production.
- Vercel serves bundled catalog photos from `/assets/equipment/`. Admin-uploaded images are stored by Django under `MEDIA_ROOT` and exposed under `MEDIA_URL`; configure persistent storage for uploads in production because ephemeral server disks can lose files. Set `MEDIA_URL` to an HTTPS URL reachable by the Vercel frontend when media is hosted separately.
- Only `Content-Type` and bearer `Authorization` headers are needed. All mutating application endpoints require a valid token and admin role, except registration, password-reset, and contact endpoints.
- Put all database, signing, and SMTP secrets in the Django hosting environment. Use `DJANGO_DEBUG=false` and a generated `DJANGO_SECRET_KEY` in production.

## Authentication

### Admin account creation

There are no frontend credentials or seeded passwords. On the Django host, run `python manage.py createsuperuser` and create an account with a strong unique password. Django stores a salted password hash. Admin login accepts the account's username or email in the `email` field and verifies that the account is active and `is_staff=true`. Existing legacy `users.role=admin` accounts can also authenticate with their existing bcrypt password hash.

### JWT lifecycle

`POST /auth/login/` accepts either a member account or administrator account:

```json
{ "email": "member@example.com", "password": "user supplied password" }
```

Successful response:

```json
{
  "access": "<signed HS256 JWT>",
  "refresh": "<signed refresh JWT>",
  "user": { "username": "member@example.com", "role": "member", "is_staff": false },
  "member_id": 12
}
```

`member_id` is included for members and omitted for administrators. Django access JWTs expire after 15 minutes by default; refresh JWTs expire after seven days. The React app stores both in `sessionStorage`, sends access tokens as `Authorization: Bearer <access>`, and refreshes expired access tokens once. Refresh tokens rotate on use and are rejected if reused or revoked. `POST /auth/logout/` requires a bearer token and accepts `{ "refresh": "..." }` to revoke the refresh token.

Registration is `POST /auth/register/`, with `{ "full_name", "email", "password", "phone?", "gender?" }`. Passwords must pass Django's validators (10 or more characters and not a common or numeric-only password). New registrations create a row in `members` and a password-hashed row in the existing `users` table in one transaction. If an active member already exists with the email and has no user account, registration links the account to that member.

Password reset routes:

- `POST /auth/password-reset/` with `{ "email": "..." }` sends a one-time link if the member exists. The same generic response is returned for unknown emails.
- `POST /auth/password-reset/confirm/` with `{ "token": "...", "password": "..." }` accepts a hashed, single-use reset token that expires after 30 minutes.

For real reset email delivery, configure Django SMTP environment variables. The local default prints the message to the Django console.

### Role enforcement

Every `/member/*` route requires a member JWT and filters by the authenticated member's own `member_id`. Admin CRUD, stats, assignments, and report endpoints require an active Django staff/superuser or a legacy row whose database role is `admin`. A client-side role check only controls navigation; DRF verifies the token and role on every request.

## Routes

### Public and account routes

| Method | Path | Description |
| --- | --- | --- |
| GET | `/health/` | Database health check |
| POST | `/auth/register/` | Register or claim an active member record |
| POST | `/auth/login/` | Member or admin login |
| POST | `/auth/refresh/` | Rotate a refresh token and issue a new pair |
| POST | `/auth/logout/` | Revoke the supplied refresh token |
| POST | `/auth/password-reset/` | Request a reset email (generic response) |
| POST | `/auth/password-reset/confirm/` | Set password with a single-use reset token |
| POST | `/contact/` | Validate, save, and email a contact inquiry; requires a unique `submission_id` |

### Admin routes

All admin routes below require an admin bearer token. Collection GETs support DRF page-number pagination and the `search` query parameter where defined. Creates return `201`, deletes return `204`, and validation errors use DRF's JSON field-error format.

| Method | Path | Description |
| --- | --- | --- |
| GET | `/dashboard/` | Live member/trainer/revenue/attendance, open check-ins, equipment-maintenance, and plan-assignment totals |
| GET | `/member-plan-reminders/` | Active members whose current Week 1 starter diet or workout plan was assigned at least seven days ago and is ready for admin review |
| GET | `/member-profiles/` | Admin-only member wellness and coaching profile list |
| GET, PUT, PATCH | `/member-profiles/{member_id}/` | Admin-only profile details for coaching/nutrition review |
| GET, POST | `/members/` | List/search and create members |
| GET, PUT, PATCH, DELETE | `/members/{member_id}/` | Retrieve/update/delete a member |
| GET, PUT | `/members/{member_id}/plans/` | Admin reads or replaces a member's current diet and workout plans; replaced assignments are retained with end dates |
| POST | `/members/{member_id}/assign-membership/` | Assign active plan and update membership expiry |
| GET, POST | `/trainers/` | List/search and create trainers |
| GET, PUT, PATCH, DELETE | `/trainers/{trainer_id}/` | Retrieve/update/delete a trainer |
| GET, POST | `/workouts/` | List/search and create workout plans |
| GET, PUT, PATCH, DELETE | `/workouts/{workout_plan_id}/` | Retrieve/update/delete a workout plan |
| GET (admin) | `/attendance/` | Read attendance; filters include `member_id`, `visit_date`, `month=YYYY-MM`, and member `?search=` |
| GET (admin) | `/attendance/{attendance_id}/` | Retrieve one attendance record; timestamps are read-only |
| GET (admin) | `/attendance/export/` | Download CSV; optional `member_id`, `date=YYYY-MM-DD`, and `month=YYYY-MM` filters |
| POST (member) | `/attendance/check-in/` | Server records the member's check-in timestamp; a second open check-in returns `409` |
| POST (member) | `/attendance/check-out/` | Server closes the member's open check-in and returns visit duration; invalid check-outs return `409` |
| GET (public), POST (admin) | `/memberships/` | List active plans publicly and create plans as an administrator |
| GET (public), PUT, PATCH, DELETE (admin) | `/memberships/{id}/` | Retrieve an active plan publicly; administrators can retrieve/update/delete plans |
| GET, POST | `/payments/` | View/search and record payments |
| GET, PUT, PATCH, DELETE | `/payments/{id}/` | Retrieve/update/delete payment records |
| GET, POST | `/diets/` | Admin-only diet plan CRUD; includes an optional admin-entered `daily_calories` target (1–10000 kcal) and meal guidance |
| GET, PUT, PATCH, DELETE | `/diets/{diet_plan_id}/` | Retrieve/update/delete a diet plan |
| GET, POST | `/memberDiets/` | Admin-only diet assignments with start/end dates and professional notes |
| GET, PUT, PATCH, DELETE | `/memberDiets/{member_diet_id}/` | Retrieve/update/delete a diet assignment |
| GET (public), POST (admin) | `/equipment/` | View actual gym inventory/condition; admin can add equipment and upload a JPEG/PNG/WebP image |
| GET, PUT, PATCH, DELETE (admin for writes) | `/equipment/{equipment_id}/` | Retrieve/update/delete inventory, maintenance dates, image, and condition |
| GET (public) | `/equipment-catalog/` | Paginated guide records, including optional `video_url` and `video_credit`; accepts DRF `?search=` and `?category=` filters |
| GET (public) | `/equipment-catalog/{slug}/` | Full guide details and image metadata |
| POST (admin) | `/equipment-catalog/` | Add a guide as JSON or multipart data; optional JPEG/PNG/WebP `image` (max 8 MB) and public YouTube watch URL |
| PUT, PATCH, DELETE (admin) | `/equipment-catalog/{slug}/` | Update guide, photo, or YouTube video details, or delete a guide |
| GET, POST | `/schedules/` | List and create trainer schedules |
| GET, PUT, PATCH, DELETE | `/schedules/{schedule_id}/` | Retrieve/update/delete schedules |
| GET | `/contact-messages/` | Admin-only inbox of saved contact inquiries |
| PATCH | `/contact-messages/{id}/` | Set `status` to `Unread`, `Read`, or `Replied` |
| DELETE | `/contact-messages/{id}/` | Delete a contact inquiry |
| POST | `/workout-assignments/` | Admin assigns a workout with `{ "member_id", "workout_plan_id", "start_date?", "notes?" }` |
| DELETE | `/workout-assignments/{id}/` | Remove a workout assignment |
| GET | `/reports/revenue/` | Monthly paid revenue totals |
| GET | `/reports/members/` | Member status, attendance count, and paid total |
| GET | `/reports/attendance/` | Attendance grouped by date/status; optional `start` and `end` ISO dates |

Deleting a member with payment history returns `409 Conflict` so financial records are retained. Existing foreign-key cascades for attendance, user accounts, and workout assignments follow the database relationships.

### Member routes

All member routes require a member bearer token and return only the authenticated member's own information.

| Method | Path | Description |
| --- | --- | --- |
| GET | `/member/me/` | Profile, current membership, and matching plan details |
| GET | `/member/attendance/` | Attendance history |
| POST | `/attendance/check-in/` | Check in using the authenticated member account |
| POST | `/attendance/check-out/` | Check out from the authenticated member's active visit |
| GET | `/member/profile-details/` | View the authenticated member's own coaching/wellness profile |
| PATCH | `/member/profile-details/` | Update the authenticated member's own age, height, weight, goals, experience, limitations, food preferences, allergies, and dietary restrictions |
| GET | `/member/diet-plans/` | View only this member's current diet plan assignments |
| GET | `/equipment/` | View gym equipment condition, availability, and usage guide |
| GET | `/member/payments/` | Payment history |
| GET | `/member/workouts/` | Current workout plans assigned to this member, including effective dates |

Members cannot write attendance timestamps, equipment records, plans, or plan assignments. Diet/workout assignment and management endpoints require the existing administrator role. New member registrations receive a Week 1 diet/workout assignment only for plan types they do not already have; existing plans are never replaced automatically.

### Fitness, attendance, and equipment records

Migration `0005` adds equipment next-maintenance date and image path, diet-assignment end date, member profile data, and structured diet/workout plan-content tables. Migration `0006` adds nullable full server check-in/check-out timestamps while retaining the existing attendance date and time columns. These migrations are additive and preserve existing rows. Existing legacy equipment condition strings are mapped to readable condition labels in API responses.

Admin workout plans accept `duration_days`, `weekly_schedule` JSON, and `trainer_instructions`. A weekly schedule is keyed by Monday through Sunday; exercise objects may include `name`, `equipment`, `description`, `sets`, `reps_or_duration`, `rest`, and `trainer_instructions`. Diet plans accept `daily_calories` (an optional admin-entered target), `meals` JSON (`breakfast`, `morning_snack`, `lunch`, `evening_snack`, `dinner`), `hydration_guidance`, and `additional_notes`. Members see the calorie target only when one is entered on their assigned plan. The application does not calculate diets from height/weight or generate calorie/weight-loss prescriptions. Member background data is available only to the member and admins.

### Contact form

`POST /contact/` accepts `name`, `email`, `phone`, `subject`, `message`, `submission_id` (UUID), and an empty `website` honeypot field. All user fields are validated. Requests are limited to 5 per source IP per hour. The submission UUID makes retries idempotent: a request already emailed returns success without sending a duplicate; an earlier email failure can be retried with the same UUID. The inquiry is saved in MySQL before notification delivery. The API returns a success response only after SMTP reports one delivered message; missing SMTP configuration returns `503`, and delivery errors return `502` while preserving the inquiry for admin follow-up.

Configure these variables in the Django environment (never in `public/config.js`): `SMTP_HOST`, `SMTP_PORT`, `SMTP_USER`, `SMTP_PASS`, and `CONTACT_RECEIVER_EMAIL`. Gmail requires an App Password with SMTP enabled. The notification includes the full form submission and sets the sender's email as `Reply-To`. The receiver address maps to the `CONTACT_RECEIVER_EMAIL` environment variable.

The existing `gym_contactinquiry` table is migrated in place to `contact_messages`, preserving its rows while adding phone, status, submission UUID, and delivery timestamp fields. Status values are `Unread`, `Read`, and `Replied`.

## Equipment guide

The public `/equipment` page reads from the Django equipment-catalog API. Details are at `/equipment/{slug}/`. Each record stores its name, category (`Cardio`, `Strength`, `Free Weights`, or `Accessories`), purpose, muscles, operation, use and safety instructions, benefits, trainer guidance, image path, attribution, source, license, and optional YouTube video URL/credit in `gym_equipment_catalog`. The member dashboard displays inventory condition and matching usage guides, and embeds a YouTube player only after the member opens “Watch how to use it.” Only HTTPS YouTube watch, short, or embed links are accepted.

`GET` is public. Create, update, upload, and delete operations require the existing administrator bearer token. Uploads use `multipart/form-data`; the browser sets its boundary. Django validates file signatures and size, stores uploaded files below `MEDIA_ROOT/equipment/`, and removes replaced/deleted uploaded files. The original catalog photos remain bundled in Vercel static assets. Photo credits and source links appear on guide cards and details; full source/license notes are in `public/assets/equipment/ATTRIBUTION.md`.

## Existing table fields

The API uses the current MySQL columns and primary keys:

| Table | Primary key | Main fields |
| --- | --- | --- |
| `members` | `member_id` | `full_name`, `email`, `phone`, `gender`, `join_date`, `membership_type`, `membership_end`, `status` |
| `trainers` | `trainer_id` | `trainer_name`, `email`, `phone`, `specialization`, `experience`, `status` |
| `workout_plans` | `workout_plan_id` | `trainer_id`, `title`, `goal`, `difficulty_level`, `description` plus managed `gym_workout_plan_content` |
| `attendance` | `attendance_id` | `member_id`, `visit_date`, `in_time`, `out_time`, `check_in_at`, `check_out_at`, `status` |
| `diet_plans` | `diet_plan_id` | `plan_name`, `goal`, `daily_calories`, `description` |
| `member_diet` | `member_diet_id` | `member_id`, `diet_plan_id`, `start_date`, `end_date`, `notes` |
| `equipment` | `equipment_id` | `equipment_name`, `category`, `purchase_date`, `last_maintenance_date`, `next_maintenance_date`, `condition_status`, `notes`, `image_path` |
| `gym_member_wellness_profiles` | `member_id` | age, height/weight background, preferences/allergies/restrictions, goals/limitations, assigned trainer |
| `gym_diet_plan_content` | `diet_plan_id` | meals JSON, hydration guidance, nutrition-professional notes |
| `gym_workout_plan_content` | `workout_plan_id` | duration, weekly schedule JSON, trainer instructions |
| `gym_equipment_catalog` | `id` | `slug`, `name`, `category`, `purpose`, `muscles_involved`, `how_it_works`, `usage_instructions`, `safety_precautions`, `benefits`, `trainer_guidance`, `image_path`, `image_credit`, `image_source`, `image_license` |
| `trainer_schedule` | `schedule_id` | `trainer_id`, `schedule_date`, `start_time`, `end_time`, `activity` |
| `membership_plans` | `id` | `name`, `duration_days`, `price`, `description`, `is_active` |
| `payments` | `id` | `member_id`, `amount`, `payment_date`, `method`, `reference`, `status` |
| `users` | `user_id` | `email`, `password_hash`, `role`, `member_id` |

New tables added by migration are prefixed `gym_` or use the Django app's default table naming. Do not run `DROP`, reset, or import a replacement schema over the existing database.


