# Vercel deployment

## Architecture

This repository contains two applications and no Node.js API:

- The React/Vite app builds to `dist/` and serves the existing public site and dashboards.
- Django REST Framework serves the existing `/api/` routes, including member/admin authentication and all CRUD endpoints.
- Django maps the existing gym tables with unmanaged models and uses additive migrations for Django-managed feature tables.
- MySQL remains the application database. Vercel functions need a reachable, production MySQL endpoint; `localhost` in the developer `.env` cannot be used in production.
- Vercel function files are ephemeral. Django media uploads therefore use the configured private S3-compatible bucket; Django streams `/media/...` from that bucket so existing media URLs stay the same.

The root `vercel.json` defines a Vercel Services project. The frontend and Django backend build as separate services but share one Vercel deployment and domain. Requests under `/api/`, `/admin/`, `/media/`, and `/static/` go to Django. Other routes go to the existing Vite app and its SPA entry point. The browser uses same-origin `/api` requests; there is no production `localhost` URL and no separate Node backend.

Vercel currently offers Services in beta on all plans. In the Vercel project settings, choose **Services** as the framework preset before deploying this configuration. See [Vercel Services setup](https://vercel.com/kb/guide/vercel-services) and [Django on Vercel](https://vercel.com/i/flask-vs-django).

## 1. Prepare production data services

1. Choose a managed MySQL database reachable from Vercel. The database must contain the existing FitCore schema and records. Do not point production at the developer machine's `localhost` database, create an empty replacement, or import `database.sql` over existing tables.
2. Make a provider backup of the existing database before deployment. Confirm the provider allows connections from Vercel. If it requires fixed source IPs, configure an appropriate Vercel static egress IP or networking option.
3. Choose an S3-compatible object storage bucket for equipment and diet image uploads. These validated equipment/meal images are displayed publicly in the existing UI, so configure a public read-only CDN/base URL while keeping write credentials private. Grant the credentials only bucket list, get, put, and delete permissions.
4. If there are existing uploaded files in `django_backend/media/`, copy them into the bucket before switching production traffic, preserving their relative paths. For AWS S3, for example, use `aws s3 sync django_backend/media/ s3://YOUR_BUCKET/`. This repository ignores that local media directory, so confirm its contents on the source machine before deploying.

## 2. Configure the Vercel project

1. Push the repository to the Git provider connected to Vercel and import it as one project. Set the root directory to the repository root.
2. In **Settings → Build and Deployment → Framework Preset**, select **Services**. The root `vercel.json` declares the Vite frontend service and the Django service under `django_backend/`.
3. Add the following server-side environment variables for the **Production** environment. Use a separate staging database and credentials for Preview deployments if you enable Preview API access.

   Django reads `DB_NAME`, `DB_USER`, `DB_PASSWORD`, `DB_HOST`, `DB_PORT`, and optionally `DB_CONN_MAX_AGE` for MySQL. The first five have local development fallbacks in debug mode, but production requires the database values to be configured; `DB_HOST` has no production fallback and localhost addresses are rejected when `DJANGO_DEBUG=false`.

   | Variable | Value |
   | --- | --- |
   | `DJANGO_DEBUG` | `false` |
   | `DJANGO_SECRET_KEY` | A newly generated, unique secret. Do not reuse the local development key. |
   | `DJANGO_ALLOWED_HOSTS` | `localhost,127.0.0.1` plus your exact Vercel/custom production hostnames. Vercel deployment hostnames are also added at runtime. |
   | `CORS_ALLOWED_ORIGINS` | Exact HTTPS production origins, comma separated. Same-origin API requests do not require CORS, but this setting supports any separately hosted trusted frontend. |
   | `DB_NAME` | Name of the existing production FitCore database. |
   | `DB_USER` | Production MySQL user. |
   | `DB_PASSWORD` | Production MySQL password. |
   | `DB_HOST` | Remote hostname supplied by the managed cloud MySQL provider. Do not enter `localhost`, `127.0.0.1`, or `::1`. |
   | `DB_PORT` | Production MySQL port, commonly `3306`. |
   | `DB_CONN_MAX_AGE` | `0` for serverless requests. |
   | `GOOGLE_CLIENT_ID` | Google OAuth **Web application** Client ID. |
   | `AWS_STORAGE_BUCKET_NAME` | Private S3-compatible bucket name. |
   | `AWS_ACCESS_KEY_ID` | Restricted bucket access key. |
   | `AWS_SECRET_ACCESS_KEY` | Restricted bucket secret. |
   | `AWS_S3_REGION_NAME` | Bucket region. |
   | `AWS_S3_ENDPOINT_URL` | Optional S3-compatible endpoint; leave unset for AWS S3. |
| `MEDIA_URL` | Public HTTPS CDN/base URL for uploaded objects, ending in `/`, for example `https://media.example.com/`. |
   | `VERCEL_SUPPORT_LARGE_REQUEST_BODY` | `1` if your plan supports the 20 MiB request-body beta and you need the existing 8 MB image upload limit. |

   Obtain the database values from your chosen managed MySQL provider's connection details: database/schema name, username, password, hostname/endpoint, and port. Configure those exact values as Vercel Production environment variables, then redeploy. This repository does not contain or create a production database, so the database is not connected until you provide a reachable endpoint and valid credentials. The Django health endpoint returns a generic 503 message on connection failure; detailed diagnostics stay in server logs and do not include configured credentials.

Vercel environment variables are available to both services. Do not prefix secrets with `VITE_`; Vite variables are bundled into browser code. Do not set `VITE_API_BASE_URL` for this same-domain setup. `public/config.js` may keep its empty `API_BASE_URL` and demo/contact values. `MEDIA_URL` is public and can be sent to the frontend; bucket credentials cannot.

4. Set the project’s production domain in **Settings → Domains**. Add the exact domain to `DJANGO_ALLOWED_HOSTS` and `CORS_ALLOWED_ORIGINS` if it is a custom domain. The runtime also adds `VERCEL_URL` and `VERCEL_PROJECT_PRODUCTION_URL` to Django’s allowed hosts and trusted HTTPS origins.
5. Equipment and diet image uploads currently allow up to 8 MB, while Vercel Functions have a default 4.5 MB request-body limit. For the existing limit, use an eligible Vercel plan with Performance 4 GB memory and set `VERCEL_SUPPORT_LARGE_REQUEST_BODY=1` in the environment; this larger body support is currently a Vercel beta. Verify the setting on a Preview deployment before enabling it in Production. Without that capability, large uploads will be rejected by Vercel before Django receives them.
6. Deploy a Preview first using staging data services. Confirm the service graph shows both frontend and backend and that `/api/health/` returns Django JSON. Then promote/deploy Production.

The build does not run database migrations. This is intentional: preview builds must not modify production data, and production schema changes should be reviewed against a backup. The media CDN URL keeps image responses out of Django function responses, which are also size limited.

## 3. Apply Django migrations to the existing database

From `django_backend/`, load the production DB variables into a secure local shell or a temporary untracked environment file. Then review and apply the pending additive migrations:

```powershell
python manage.py check --database default
python manage.py migrate --plan
python manage.py migrate
```

Confirm that the database target is the intended existing production database before the last command. The original gym tables remain unmanaged; migrations add/update only Django-managed support and feature tables. Do not run destructive schema resets or import `database.sql` over production data.

## 4. Configure Google sign-in

The existing member Google login uses Google Identity Services' popup and posts a signed ID token to Django. For this flow:

- Add the production website origin, such as `https://YOUR-PRODUCTION-DOMAIN`, under the Google Web OAuth client's **Authorized JavaScript origins**. An origin contains only scheme and host, with no path or trailing slash.
- Add `http://localhost:5173` and/or `http://127.0.0.1:5173` for local testing if those are used.
- Add test accounts to the OAuth consent screen if the app is in testing mode.
- Set the matching web-client ID as `GOOGLE_CLIENT_ID` in Vercel's backend environment and redeploy.
- This popup ID-token flow does **not** use `GOOGLE_CLIENT_SECRET` and does **not** use an OAuth redirect URI. Do not expose a client secret to the frontend or configure an unused redirect URL. Redirect URIs are needed only if the app is later changed to an authorization-code redirect flow.

Vercel preview domains are different origins. If you need Google login on previews, add the exact preview origin to the Google client or use a stable preview domain that is registered there.

## 5. Production verification

After deployment and migration, verify all of the following on the actual production domain before calling the deployment complete:

1. `/` and direct React routes such as `/login/member` and `/login/admin` load the unchanged Vite UI and assets.
2. `/api/health/` returns Django JSON and reports database connectivity.
3. `/api/auth/google/config/` returns JSON with the configured public Client ID.
4. Test member registration and email/password login with a dedicated test account; verify JWT refresh and logout.
5. Test administrator login with a real staff account.
6. Complete Google sign-in with an allowed real Google test account and verify the resulting member session.
7. Exercise representative create, read, update, and delete operations for members, trainers, payments, diet/workout plans, schedules, and notifications using a staging account/database first.
8. Upload and read back equipment and diet images to confirm S3 persistence across a new function invocation.
9. Review Vercel function logs and database records for errors, then verify existing production records remain intact.

Do not treat a successful build or health endpoint as proof that all authentication and CRUD operations work. Verify production behavior before announcing the site as ready.

## Local development

Install the root Node dependencies and Django requirements. From the repository root, run `npm run dev` for Vite and `npm run dev:backend` for Django. Vite proxies `/api` and `/media` to `127.0.0.1:8000`; the production API root also defaults to same-origin `/api`.
