# FitCore – Gym Management System

**A Complete Gym Management Platform**

FitCore is a modern Gym Management System built using **React, Django REST Framework (DRF), and MySQL**. It provides separate experiences for gym administrators and members, with features for membership management, attendance tracking, payments, workout plans, diet plans, equipment management, and reporting.

---

## 1. Technology Stack

| Component | Technology |
|---|---|
| Frontend | React, Vite, HTML, CSS, JavaScript |
| Backend | Python, Django |
| API | Django REST Framework |
| Database | MySQL |
| Authentication | Django Authentication, Token Management |
| Deployment | Vercel + Django Hosting |
| Version Control | Git & GitHub |

## 2. Project Architecture

The project has been migrated from the previous Express/PHP implementation to a React frontend and Django REST Framework backend.

The existing MySQL database `gym_management` is retained.

### Database Migration Approach

- Existing gym tables are mapped using Django models with `managed = False`.
- Existing records are preserved.
- Django migrations are additive.
- Only missing feature tables and required Django support tables are added.
- Existing member accounts using bcrypt passwords remain supported.
- After a successful login, member password hashes are upgraded to Django's password hashing system.
- Existing legacy admin records remain usable.
- New administrators use Django staff/superuser accounts.

**Important:** Do not reset, recreate, or replace the existing production database using the older `database.sql` file.

## 3. Project Structure

```text
gym-management-system/
│
├── src/
│   ├── React components
│   ├── Pages
│   ├── Member Dashboard
│   ├── Admin Dashboard
│   └── Styles
│
├── public/
│   └── config.js
│
├── django_backend/
│   ├── config/
│   │   ├── settings.py
│   │   ├── urls.py
│   │   ├── asgi.py
│   │   └── wsgi.py
│   │
│   ├── gym/
│   │   ├── models.py
│   │   ├── views.py
│   │   ├── serializers.py
│   │   ├── migrations/
│   │   └── tests/
│   │
│   ├── manage.py
│   └── requirements.txt
│
├── database.sql
├── vercel.json
├── .env.example
├── package.json
└── README.md
```

## 4. Prerequisites

Install the following software before running the project:

1. Node.js and npm
2. Python
3. MySQL Server
4. MySQL Workbench
5. Visual Studio Code
6. Git (optional)

## 5. Local Installation and Setup

### Step 1: Open the Project

Extract the project ZIP file and open the project folder in Visual Studio Code.

### Step 2: Configure Environment Variables

Copy `.env.example` and create `.env` in the project root or `django_backend/`.

Configure your actual MySQL credentials:

```env
DB_NAME=gym_management
DB_HOST=localhost
DB_USER=root
DB_PASSWORD=your_mysql_password
```

Use the actual environment variable names expected by your Django settings.

**Security:** Never upload `.env` or database passwords to GitHub.

### Step 3: Install Frontend Dependencies

Open the terminal in the project root:

```powershell
npm install
```

Start the React development server:

```powershell
npm run dev
```

### Step 4: Set Up Django Backend

Open a second terminal:

```powershell
cd django_backend
```

Create a Python virtual environment:

```powershell
python -m venv .venv
```

Activate it:

```powershell
.\.venv\Scripts\Activate.ps1
```

Install dependencies:

```powershell
python -m pip install -r requirements.txt
```

### Step 5: Verify Django Configuration

```powershell
python manage.py check
```

### Step 6: Run Database Migrations

```powershell
python manage.py migrate
```

These migrations add missing application features without recreating the existing unmanaged gym tables.

**Do not execute the old database.sql as a database reset operation.**

### Step 7: Create Admin Account

Create the first Django administrator:

```powershell
python manage.py createsuperuser
```

Follow the interactive instructions to enter the username, email, and password.

Django securely hashes the administrator password.

### Step 8: Start Django Server

```powershell
python manage.py runserver 0.0.0.0:8000
```

The backend API will be available at:

`http://127.0.0.1:8000`

### Step 9: Configure Frontend API URL

Open `public/config.js` and configure:

```javascript
window.APP_CONFIG = {
    API_BASE_URL: "http://127.0.0.1:8000/api",
    DEMO_VIDEO_URL: ""
};
```

### Step 10: Open the Application

Open the frontend in your browser:

`http://localhost:5173`

Keep both frontend and backend terminals running.

---

## 6. Demo Data and Starter Programs

The project includes optional management commands for adding sample data.

### Add Demo Records

```powershell
python manage.py seed_demo_data
```

- Adds synthetic demonstration records.
- Adds only missing records.
- Does not create login accounts.
- Does not send inquiry emails.
- Uses reserved `example.test` email addresses.

### Add Starter Templates

```powershell
python manage.py seed_starter_templates
```

Adds reusable starter diet and workout templates without creating members or assigning plans.

### Add Week One Member Program

```powershell
python manage.py seed_week_one_program
```

This command:

- Creates Week 1 diet and workout templates.
- Assigns missing current plan types to active members.
- Uses today's date as the start date.
- Adds missing bench and exercise-mat usage guides.
- Does not replace existing plans.
- Does not add physical inventory or attendance records.

New member registrations receive plans they do not already have, dated from their joining date.

After seven days, the Admin Overview reminds staff to review the Week 1 plans.

Plans can be replaced through:

**Diet Plan Management → Assignments**

---

## 7. Main Features

### Public Website

- Home Page
- About Page
- Features Page
- Contact Page
- Demo Page
- Responsive mobile navigation
- Smooth transitions and scroll animations

### Admin Dashboard

- Total, active, and inactive member statistics
- Trainer management
- Membership management
- Payment tracking
- Pending payments
- Upcoming membership expiry
- Attendance statistics
- Equipment management
- Monthly revenue reports

### Member Dashboard

- Member profile
- Membership information
- Membership expiry
- Attendance history
- Payment records
- Current diet plan
- Current workout plan
- Wellness profile

### Member Management

- Member registration
- Email and password login
- Logout
- Profile management
- Membership assignment
- Member search and CRUD operations

### Attendance Management

- Attendance records
- Visit history
- Attendance status
- Attendance reports

### Diet and Workout Management

- Diet plan creation
- Workout plan creation
- Member plan assignments
- Calorie targets
- Automatic first-week starter plans
- Seven-day plan review reminders

### Equipment Management

- Equipment inventory
- Equipment condition tracking
- Usage and safety guides
- Optional embedded YouTube tutorials
- Admin equipment guide management

### Payment Management

- Payment records
- Paid and pending payment tracking
- Monthly revenue reports
- Membership-related payment management

### Contact Management

- Contact form submission
- MySQL inquiry storage
- Admin contact message management
- Mark and delete messages
- SMTP email integration
- Form validation
- Spam protection
- Five submissions per hour per IP
- UUID-based duplicate prevention

---

## 8. Authentication and Security

The system supports separate member and administrator authentication.

### Member Authentication

- Member registration
- Email/password login
- Logout
- Password reset
- Existing bcrypt account verification
- Password hash upgrade after successful login

### Admin Authentication

- Django superuser creation
- Staff-role verification
- Protected admin APIs
- Refresh-token rotation
- Logout token revocation

### Security Recommendations

- Use HTTPS in production.
- Keep `DJANGO_DEBUG=false`.
- Generate a unique `DJANGO_SECRET_KEY`.
- Never expose database credentials.
- Configure allowed hosts and CORS correctly.
- Use environment variables for SMTP credentials.

---

## 9. Contact Email Configuration

Contact messages are stored in MySQL.

For actual email delivery, configure SMTP environment variables in Django.

Local placeholder credentials intentionally return an email configuration error instead of showing a false success message.

Password reset emails can use Django's console backend during local development.

---

## 10. Vercel Deployment

### Frontend Deployment

1. Push the project to GitHub.
2. Open Vercel.
3. Import the GitHub repository.
4. Configure the build settings.

| Setting | Value |
|---|---|
| Framework | Vite |
| Build Command | `npm run build` |
| Output Directory | `dist` |
| Install Command | `npm install` |

The existing `vercel.json` handles React client-side route fallback.

### Backend Deployment

Django must be hosted separately from Vercel.

Use a Python-compatible hosting provider with access to your MySQL database.

Production process command:

```bash
gunicorn config.wsgi:application
```

Run this command from the `django_backend/` directory.

### Production Configuration

Set the following Django settings:

```env
DJANGO_DEBUG=false
DJANGO_SECRET_KEY=your_unique_secret_key
DJANGO_ALLOWED_HOSTS=your-backend-domain.com
CORS_ALLOWED_ORIGINS=https://your-vercel-domain.vercel.app
```

Also configure:

- MySQL database credentials
- SMTP credentials
- Production API URL
- HTTPS
- Allowed frontend origin

Update `public/config.js` with the deployed Django API URL:

```javascript
window.APP_CONFIG = {
    API_BASE_URL: "https://your-backend-domain.com/api",
    DEMO_VIDEO_URL: ""
};
```

**Important:** Put the production Vercel origin first in `CORS_ALLOWED_ORIGINS`, because the password reset email link uses the first configured CORS origin.

---

## 11. Demo Video Configuration

The project does not include a demo video by default.

To enable the demo video:

1. Add your own MP4 video inside the `public/` folder.
2. Update `DEMO_VIDEO_URL` in `public/config.js`.

Example:

```javascript
window.APP_CONFIG = {
    API_BASE_URL: "https://your-backend-domain.com/api",
    DEMO_VIDEO_URL: "/demo.mp4"
};
```

The Demo page uses native video controls when a video URL is configured.

---

## 12. Testing and Verification

Run the following commands inside `django_backend/`.

### Django Configuration Check

```powershell
python manage.py check
```

### Check Migration Changes

```powershell
python manage.py makemigrations --check --dry-run
```

### Run Backend Tests

```powershell
python manage.py test
```

Verify the following:

- Member registration and login
- Existing member account login
- Admin authentication
- Membership management
- Attendance management
- Payment management
- Diet and workout assignments
- Equipment management
- Contact form submission
- Password reset
- Dashboard statistics
- API connectivity

---

## 13. API Documentation

Refer to `api.md` for:

- Complete API endpoint list
- Request and response formats
- Authentication behavior
- Data contracts
- Deployment configuration

---

## 14. Important Database Warning

The existing MySQL database `gym_management` contains important original gym records and existing application tables.

The older `database.sql` is only a starter schema reference.

**Never use it to reset or replace the existing live database.**

Django uses unmanaged models for the original gym tables and additive migrations for new features.

---

## 15. Project Summary

FitCore is designed to simplify gym operations by bringing members, administrators, trainers, attendance, payments, diet plans, workout plans, and equipment management into one platform.

**Frontend:** React + Vite

**Backend:** Django REST Framework

**Database:** MySQL

**Deployment:** Vercel + Separate Django Hosting

**Project:** FitCore Gym Management System

#   f i t c o r e - g y m  
 #   f i t c o r e - g y m  
 