# FitCore Gym Management System

## Technology
- Frontend: HTML, CSS, vanilla JavaScript
- Backend: Node.js + Express
- Database: MySQL

## 1. Requirements
Install Node.js (LTS) and MySQL. Open this folder in VS Code.

## 2. Create database
Open MySQL Workbench and run all commands from `database.sql`.
This creates the `gym_management` database and the tables used by this project.

If your team already has tables, compare their names and columns with `database.sql` before running it. Do not drop your existing database. Adjust the SQL/API field mappings if your existing column names differ.

## 3. Configure database connection
Copy `.env.example` to `.env` and set your MySQL password:
```
DB_HOST=localhost
DB_USER=root
DB_PASSWORD=YOUR_MYSQL_PASSWORD
DB_NAME=gym_management
PORT=5000
```

## 4. Install and start
In the VS Code terminal:
```
npm install
npm start
```
Open: http://localhost:5000

## API endpoints
All endpoints return JSON. Base URL: `http://localhost:5000/api`

| Method | Endpoint | Purpose |
|---|---|---|
| GET | /health | Check API/database |
| GET | /dashboard | Dashboard totals and recent attendance |
| GET, POST | /members | List/create members |
| PUT, DELETE | /members/:id | Update/delete member |
| GET, POST | /trainers | List/create trainers |
| PUT, DELETE | /trainers/:id | Update/delete trainer |
| GET, POST | /workouts | List/create workout plans |
| PUT, DELETE | /workouts/:id | Update/delete workout |
| GET, POST | /attendance | List/create attendance |
| PUT, DELETE | /attendance/:id | Update/delete attendance |
| GET, POST | /diets | List/create diet plans |
| PUT, DELETE | /diets/:id | Update/delete diet plan |
| GET, POST | /memberDiets | List/create member diet assignments |
| PUT, DELETE | /memberDiets/:id | Update/delete assignment |
| GET, POST | /equipment | List/create equipment |
| PUT, DELETE | /equipment/:id | Update/delete equipment |
| GET, POST | /schedules | List/create trainer schedules |
| PUT, DELETE | /schedules/:id | Update/delete schedule |

## Important
- This is a starter admin system, not a production-ready secure application.
- It does not yet include login/authentication, role permissions, payment processing, or revenue reports.
- The current forms use numeric foreign-key IDs for member/trainer/diet links. For a production version, replace these with dropdowns.
- If your actual database has different column names, update `resources` in `backend/server.js` and the matching frontend `configs` in `public/app.js`.
