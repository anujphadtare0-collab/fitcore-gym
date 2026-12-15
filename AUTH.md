# Authentication and Google Login Setup

This guide explains credentials used by FitCore and how to configure Google login. The member login page uses Google Identity Services to obtain a Google ID token. Django verifies its signature, issuer, audience, expiration, and verified email before issuing FitCore JWTs. Admin accounts continue to use the administrator password login.

The current API routes are `POST /api/auth/register/`, `POST /api/auth/login/`, `POST /api/auth/admin/login/`, `POST /api/auth/refresh/`, and `POST /api/auth/logout/`. The Django settings read the database, Django secret, CORS, and JWT lifetime variables documented below. Refresh tokens are tracked in the database and the frontend currently keeps token values in `sessionStorage`.

## 1. Google Cloud Console setup

The Google OAuth web client is used by the Google Identity Services popup flow. Google’s console labels can change over time, but the general process is the same.

1. Open the [Google Cloud Console](https://console.cloud.google.com/).
2. Sign in with the Google account that will own or manage the project.
3. Use the project selector near the top of the page. Choose an existing project, or select **New Project**, enter a name, and create it. Keep track of which project you selected.
4. Open [Google Auth Platform](https://console.cloud.google.com/auth/overview). If prompted, begin configuring it for the selected project.
5. Configure the consent screen and branding. Enter the application name, a support email, and the required developer contact email. Add the homepage, privacy policy, and terms URLs when Google requests them for your publishing setup. Use real URLs for production.
6. Configure **Audience**. Select the audience type appropriate for the app. For an external app in testing mode, add each Google account that should be allowed to sign in under **Test users**. An internal audience is only suitable for an eligible Google Workspace organization.
7. Open **Clients** in Google Auth Platform. If your console presents the older layout, the equivalent controls may appear under **APIs & Services → Credentials**.
8. Select **Create client**.
9. Set the application type to **Web application** and give the client a recognizable name, such as `FitCore local`.
10. In **Authorized JavaScript origins**, add the origins from which the browser will run the frontend. For local development, add `http://localhost:5173` and, if used, `http://127.0.0.1:5173`. For production, add `https://your-domain.com` and any other actual frontend origin. An origin contains the scheme, hostname, and optional port. Do not add a path.
11. This FitCore flow uses the Google JavaScript callback (popup) and then posts the ID token to Django at `POST /api/auth/google/`. It has no Google redirect/callback URI, so leave **Authorized redirect URIs** empty for this flow. The Django endpoint is an API request destination, not a Google OAuth redirect URI.
12. Save or create the client. Copy its **Client ID** for the application configuration. If Google displays a client secret, treat it as private and only use it on a server for a flow that actually needs it. Never put it in frontend JavaScript or a public Vite variable.

Official references include [Get your Google API client ID](https://developers.google.com/identity/gsi/web/guides/get-google-api-clientid), [Sign in with Google integration](https://developers.google.com/identity/gsi/web/guides/integrate), and [Google Identity Services JavaScript reference](https://developers.google.com/identity/gsi/web/reference/js-reference).

## 2. Origins, redirect URLs, and environments

An **authorized JavaScript origin** is the browser site's origin that is allowed to use a Google web client. It consists of the scheme, host, and port when present. For example, `http://localhost:5173` is an origin. `http://localhost:5173/login` is not an origin because it includes a path.

An **authorized redirect URI** is a full URL, including its path, where Google may send a redirect response. It must match exactly, including scheme, hostname, port, and path. Only configure it when the selected OAuth flow uses a redirect callback. Popup-based Google Identity Services credential callbacks do not require a backend OAuth callback URL by default.

The frontend origin and backend URL serve different purposes. The frontend origin is where the browser page runs and belongs in JavaScript origins. The backend URL hosts API routes. In the current local Vite setup, API requests use Vite's proxy to `http://127.0.0.1:8000`. The Google button receives an ID token in its JavaScript callback and posts it to Django's `/api/auth/google/` API. This is not a redirect, so the API address does not go in **Authorized redirect URIs**.

These are examples only. Use the actual URLs where the app is hosted.

| Environment | Frontend origin | Backend API origin |
| --- | --- | --- |
| Development | `http://localhost:5173` | `http://localhost:8000` |
| Production | `https://your-domain.com` | `https://api.your-domain.com` |

Use separate Google OAuth clients for development and production when practical. Register each frontend origin in the matching client. Add the production domain only after it is available over HTTPS. Keep local and production `.env` files and credentials separate. Never ship a Django `.env` file with the frontend build.

For `redirect_uri_mismatch`, compare the callback URL sent by the app with the Console entry character by character. Check scheme, domain, port, path, trailing slash, and that the client belongs to the correct Cloud project. For `origin_mismatch`, register the exact browser origin including its scheme and port, without a path. Restart or reload the app after changing its configuration.

## 3. Credentials and where they belong

| Variable or credential | Purpose | Where to obtain it | Current status |
| --- | --- | --- | --- |
| `GOOGLE_CLIENT_ID` | Identifies the Google web client and is used by the frontend button and server-side ID-token verification. | Google Cloud Console → Google Auth Platform → Clients → your Web application client | Required for Google login. Set it in the backend `.env`. It is an identifier, not a secret. |
| `GOOGLE_CLIENT_SECRET` | Used by some authorization-code exchange flows. | Shown with the OAuth client in Google Cloud Console | Not used by the current ID-token flow. Keep it private and do not expose it to the frontend. |
| `DJANGO_SECRET_KEY` | Signs Django security data and this project's JWTs. | Generate a unique random value for each environment. | Django has a development fallback, so it is not required to start local development. Set a strong private value for production. |
| `DB_NAME` | MySQL database name. | Your local MySQL setup or database provider. | Required for the intended database. The code defaults to `gym_management` if omitted. |
| `DB_USER` | MySQL account name. | Create or obtain from your database administrator/provider. | Required for the intended database. The code defaults to `root` if omitted. |
| `DB_PASSWORD` | Password for the MySQL account. | Set or obtain from your database administrator/provider. | Required when the chosen MySQL account has a password. The default is blank. |
| `DB_HOST` | MySQL server hostname or IP address. | Local setup or database provider. | Required for the intended database. The code defaults to `localhost`. |
| `DB_PORT` | MySQL server port. | Local setup or database provider. | Optional in configuration. Defaults to `3306`. |

Database settings are needed for the existing backend and its application data. The Google variables do not enable Google authentication until the application code is updated to read and use them.

## 4. Configure the root `.env` file

The project loads `.env` from the project root. A second file at `django_backend/.env` is also read as a fallback. Use the root file for local development. `.env` is already excluded by the project's `.gitignore`.

The following example follows the variable names in the current `.env.example`. Replace placeholders with your own values. It contains no working credentials.

```dotenv
# MySQL
DB_HOST=localhost
DB_USER=your_mysql_user
DB_PASSWORD=replace_with_your_mysql_password
DB_NAME=gym_management
DB_PORT=3306
DB_CONN_MAX_AGE=0

# Django
DJANGO_SECRET_KEY=generate_a_unique_random_value_for_this_environment
DJANGO_DEBUG=true
DJANGO_ALLOWED_HOSTS=localhost,127.0.0.1

# Browser origins allowed to call Django
CORS_ALLOWED_ORIGINS=http://localhost:5173,http://127.0.0.1:5173

# Current project JWT lifetimes
JWT_ACCESS_MINUTES=15
JWT_REFRESH_DAYS=7
GOOGLE_CLIENT_ID=your-web-client-id.apps.googleusercontent.com
TIME_ZONE=Asia/Kolkata

# Optional email delivery for contact messages
EMAIL_BACKEND=django.core.mail.backends.smtp.EmailBackend
DEFAULT_FROM_EMAIL=FitCore <your-sender-address@example.com>
SMTP_HOST=smtp.gmail.com
SMTP_PORT=587
SMTP_USER=your-sender-address@example.com
SMTP_PASS=your_email_provider_app_password
CONTACT_RECEIVER_EMAIL=your-recipient-address@example.com
SMTP_USE_TLS=true
SMTP_USE_SSL=false

# GOOGLE_CLIENT_SECRET is not used by the current Google ID-token flow
```

Use one `NAME=value` entry per line. Do not add spaces around the equals sign. Avoid wrapping values in quotes unless a value genuinely requires them, since the project reads `.env` through `python-dotenv`. Use the email provider's app password where required, not your ordinary email account password.

Keep `.env` private. Do not commit it, paste it into issue reports, or place secrets in `public/config.js`, frontend source, or variables prefixed with `VITE_`. Commit only `.env.example` with placeholders. Use separate secret values for development and production. In production, set `DJANGO_DEBUG=false`, use a unique `DJANGO_SECRET_KEY`, set the real `DJANGO_ALLOWED_HOSTS` and `CORS_ALLOWED_ORIGINS`, and provide the production database credentials through the hosting provider's secret/environment-variable settings.

After changing environment variables, stop and restart Django so it reads the new values. For the current shell, start the backend from `django_backend` with `python manage.py runserver 127.0.0.1:8000`.

To generate a Django secret locally, run `python -c "from secrets import token_urlsafe; print(token_urlsafe(50))"` and place the output in your private `.env`. Do not use the example text as a real secret.

## 5. Google sign-in and FitCore JWT flow

The current frontend posts username/password data to `/api/auth/login/` or `/api/auth/admin/login/`. Registration uses `/api/auth/register/`. Django issues project-specific access and refresh JWTs, refreshes them through `/api/auth/refresh/`, and accepts logout at `/api/auth/logout/`. Authenticated API requests use `Authorization: Bearer ACCESS_TOKEN`.

The member login page loads Google Identity Services and renders its button. On success, the browser posts the returned ID token as `credential` to `POST /api/auth/google/`. Django validates the token against `GOOGLE_CLIENT_ID`, requires a verified Google email, and looks up the linked Google account by Google's stable `sub` claim. On first sign-in, Django associates that verified email with an existing active member account or creates a member and Google identity record. Administrator accounts cannot sign in through Google. Django then returns the existing FitCore access and refresh JWT pair. The frontend saves that pair and opens the member dashboard.

`GET /api/auth/google/config/` exposes only the public client ID to the frontend. `GOOGLE_CLIENT_SECRET` is not used by this ID-token flow. The project stores the Google `sub` and email mapping in the managed `gym_google_identities` table, created by migration `0017_googleidentity`. Apply migrations before the first Google sign-in.

## 6. Google Login activation checklist

Complete the remaining project and environment checks before using Google login.

- [ ] Google Cloud project created or selected.
- [ ] Google Auth Platform configured.
- [ ] OAuth consent screen and branding configured.
- [ ] Test users added if the project is in testing mode.
- [ ] Web OAuth Client ID generated.
- [ ] Authorized JavaScript origins configured for the actual frontend URLs.
- [ ] Redirect URI configured only if the implemented flow requires one.
- [ ] `GOOGLE_CLIENT_ID` added to backend `.env` and Django restarted.
- [ ] `GOOGLE_CLIENT_SECRET` kept out of the app unless another OAuth flow requires it.
- [ ] MySQL credentials configured in the private `.env` or hosting environment.
- [ ] Django database connectivity verified with `python manage.py check --database default`.
- [ ] Current username/password login tested on localhost.
- [ ] Google login tested on localhost.
- [ ] Google login tested on the production domain over HTTPS.
- [ ] FitCore JWT access, refresh, and logout behavior verified.

## 7. Troubleshooting

### Error 400: `redirect_uri_mismatch`

The current popup flow does not use a Google redirect URI. If Google reports this error, check that the button is using a Web application client and not a different OAuth flow or client. If a redirect flow is later introduced, register its exact callback URL including scheme, hostname, port, and path.

### Error `origin_mismatch`

Add the exact frontend origin under **Authorized JavaScript origins**. For local Vite use the actual host and port, such as `http://localhost:5173`. Do not enter a path. `localhost` and `127.0.0.1` are different hostnames and may both need entries if you use both.

### Error 403: `access_denied`, app in testing mode, or test user missing

Check the OAuth consent screen's audience and publishing status. When the app is in testing mode, add the signing-in Google account to **Test users** and retry with that account. For a public production app, complete any applicable Google verification and publishing requirements for the requested scopes.

### Invalid Google Client ID

Copy the Web application client ID from the same Cloud project whose origin and consent settings you configured. Set it as `GOOGLE_CLIENT_ID` in the root `.env`, restart Django, and reload the login page. Check for whitespace or truncation.

### OAuth consent screen not configured

Open Google Auth Platform for the correct Cloud project and complete branding, audience, and contact details. Save the changes, then confirm that the OAuth client is in that same project.

### Invalid or expired Google ID token

Tokens expire. Retry Google sign-in to receive a fresh ID token. Django verifies its signature, issuer, audience, expiration, and email verification. Do not treat a browser-supplied email or profile as proof of identity. Confirm the system clock is correct and the backend can reach Google's signing-key endpoint.

### CORS errors

Set `CORS_ALLOWED_ORIGINS` to the exact frontend origins, separated by commas, with no path. Include scheme and port where needed. Restart Django after changing `.env`. CORS controls browser API access and does not replace Google's authorized JavaScript origin configuration.

### Django database connection errors

Check that MySQL is running and that `DB_NAME`, `DB_USER`, `DB_PASSWORD`, `DB_HOST`, and `DB_PORT` match the database provider's values. Confirm the database exists and the account can connect from the backend host. Run `python manage.py check --database default` from `django_backend`. Do not share the password in logs or support requests.

### FitCore JWT authentication failures

Use the FitCore access token in the `Authorization: Bearer ...` header. If it expired, call `/api/auth/refresh/` with the refresh token and use the returned token pair. If refresh fails or the session was logged out, sign in again. Google ID tokens and FitCore access tokens are different credentials and cannot be substituted for one another. Never post a refresh token to an endpoint other than the trusted application backend.

## Credentials I Need to Configure Manually

| `.env` variable | Obtain it from | Mandatory? |
| --- | --- | --- |
| `DB_NAME` | Your MySQL server/provider. Current default is `gym_management`. | Yes for the intended MySQL database. |
| `DB_USER` | Your MySQL server/provider. Current default is `root`. | Yes for the intended MySQL database. |
| `DB_PASSWORD` | The password set for that MySQL account. | Yes when the account requires a password. |
| `DB_HOST` | Your local MySQL host or database provider. Current default is `localhost`. | Yes for the intended MySQL database. |
| `DB_PORT` | Your MySQL server/provider. Current default is `3306`. | No, unless the server uses a non-default port. |
| `DJANGO_SECRET_KEY` | Generate a unique random secret locally or through your hosting provider. | Required for production. Local development currently has a fallback. |
| `GOOGLE_CLIENT_ID` | Google Cloud Console → Google Auth Platform → Clients → your Web application client. | Required for Google login. |
| `GOOGLE_CLIENT_SECRET` | Google Cloud Console OAuth web client. | No. Not used by the current ID-token flow. |

`SMTP_USER`, `SMTP_PASS`, and `CONTACT_RECEIVER_EMAIL` are also placeholders in `.env.example` for optional email delivery. They are not Google sign-in credentials.
