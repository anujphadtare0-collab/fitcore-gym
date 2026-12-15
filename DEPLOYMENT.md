# Deploy the Django API and connect Vercel

The Vercel site currently contains the React frontend. Its `/api/health/` route returns the frontend HTML, which means no Django API is deployed at that address yet. The frontend already supports a production API root through `VITE_API_BASE_URL`.

## 1. Prepare a MySQL database reachable from Render

The Django settings use MySQL. The current local `.env` points to a MySQL server on the developer's computer. A Render service cannot connect to `localhost` on your computer, so use a cloud MySQL provider or another MySQL host that accepts connections from Render. Render can also run self-managed MySQL as a private service with persistent storage, which has separate service and disk costs. Obtain the database name, username, password, hostname, and port from the chosen host. Keep a backup of existing data before moving or changing databases.

Render's Blueprint below expects these values as environment variables. It does not create or migrate a replacement MySQL database. Use the existing gym schema in the cloud database, or migrate your current database there using your database provider's documented backup and restore process.

## 2. Create the Render web service

1. Push this project to the GitHub repository connected to your Vercel frontend.
2. In Render, choose **New → Blueprint** and select that repository. The Blueprint uses Render's free web-service plan for development. Free services sleep after inactivity and are not intended for production use.
3. Render will read the root `render.yaml` and prepare the `fitcore-api` web service.
4. Enter the cloud MySQL values when prompted for `DB_NAME`, `DB_USER`, `DB_PASSWORD`, `DB_HOST`, and `DB_PORT`.
5. Enter the Google **Web application Client ID** for `GOOGLE_CLIENT_ID`. The current Google Identity Services ID-token flow does not use `GOOGLE_CLIENT_SECRET`.
6. Review the generated `DJANGO_SECRET_KEY` and production settings, then create the service.
7. Wait for the deployment and health check to finish. The health check runs `GET /api/health/` and expects JSON indicating the database is connected.
8. Copy the service's public HTTPS URL. The API base URL must end in `/api`, for example `https://fitcore-api.onrender.com/api`.

The Render service runs `python manage.py migrate --noinput` before starting Gunicorn. This applies the project's pending Django migrations, including the Google identity table. Confirm the cloud MySQL database is the intended database and has a current backup before deploying.

## 3. Point Vercel at the Render API

1. Open the Vercel project that serves `fitcore-gym-juie.vercel.app`.
2. Open **Settings → Environment Variables**.
3. Add `VITE_API_BASE_URL` with the complete Render API root, including `/api`, such as `https://fitcore-api.onrender.com/api`.
4. Apply it to the Production environment, then save.
5. Redeploy the Vercel project. Vite embeds this value during the build, so existing deployments do not pick it up automatically.
6. Open `https://fitcore-gym-juie.vercel.app/api/health/` in a new tab. It should return JSON from Django rather than the FitCore HTML page.
7. Open the member login page and confirm the Google button loads.

The Vercel API variable is a public API address, not a secret. Do not put database credentials, Django secrets, or the Google client secret in Vercel's frontend variables.

## 4. Configure Google OAuth for production

In Google Cloud Console, add `https://fitcore-gym-juie.vercel.app` under the web client's **Authorized JavaScript origins**. Add any custom production frontend domain too. The current popup ID-token flow has no Google redirect URI. If the Google consent screen is in testing mode, add the Google accounts that will test the login.

The Render Blueprint configures CORS for the Vercel production origin and local development origins. If your frontend domain changes, update `CORS_ALLOWED_ORIGINS` in the Render service environment and redeploy. Render sets `RENDER_EXTERNAL_HOSTNAME`, which Django adds to `ALLOWED_HOSTS` automatically.

## 5. Local development

For local development, keep `VITE_API_BASE_URL=http://127.0.0.1:8000/api` in the local root `.env`, or leave it unset and use Vite's `/api` proxy. Start Django on port 8000 and Vite on port 5173. In Google Cloud, authorize the exact frontend origin used in the browser, either `http://localhost:5173` or `http://127.0.0.1:5173`.

## Official Render references

- [Deploy a Django app on Render](https://render.com/docs/deploy-django)
- [Render Blueprint specification](https://render.com/docs/blueprint-spec)
- [Render environment variables](https://render.com/docs/configure-environment-variables)
