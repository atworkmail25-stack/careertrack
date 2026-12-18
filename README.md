# CareerTrack — Job Application Tracker

CareerTrack is a Flask web app for tracking a personal job search. Users can create an account, save job applications, update progress, search/filter records and view a status chart.

## Features
- User registration and login
- Password hashing with Werkzeug
- Per-user application records
- Create, read, update and delete job applications
- Search by company, role or location
- Filter by application status
- Dashboard metrics and a Chart.js doughnut chart
- CSRF protection using Flask-WTF
- SQLite database and responsive layout

## Tech stack
Python 3.10+, Flask, Flask-WTF, SQLite, HTML, CSS, Chart.js.

## Run locally

### 1. Clone or download
```bash
git clone https://github.com/YOUR-USERNAME/careertrack.git
cd careertrack
```

### 2. Create and activate a virtual environment
```bash
python -m venv .venv
# Windows PowerShell:
.venv\Scripts\Activate.ps1
# macOS/Linux:
source .venv/bin/activate
```

### 3. Install dependencies
```bash
pip install -r requirements.txt
```

### 4. Set a secret key
For a quick local learning run, the app has a development fallback. For better local practice, set an environment variable:
```bash
# macOS/Linux
export SECRET_KEY="use-a-long-random-value"
# Windows PowerShell
$env:SECRET_KEY="use-a-long-random-value"
```

### 5. Start the app
```bash
python app.py
```
Open http://127.0.0.1:5000 and register a new account. The SQLite database is created automatically.

## Project structure
```text
careertrack/
├── app.py
├── requirements.txt
├── README.md
├── .env.example
├── .gitignore
├── templates/
│   ├── base.html
│   ├── login.html
│   ├── register.html
│   ├── dashboard.html
│   └── application_form.html
└── static/
    └── style.css
```

## Database design
- `users`: one record per account, with a hashed password
- `applications`: job records linked to a user through `user_id`
- Foreign key cascade deletes a user's applications if the user is deleted
- SQL queries use placeholders to avoid SQL injection

## Manual test checklist
- [ ] Register with a new email
- [ ] Log out and log in again
- [ ] Add an application
- [ ] Edit its details and status
- [ ] Search for a company or role
- [ ] Filter by status
- [ ] Delete an application
- [ ] Register a second account and confirm it cannot see the first account's records

## Security and deployment notes
This is a learning project, not a production-hardened service. Before public deployment:
- Set a strong, private `SECRET_KEY` using your hosting provider's environment settings.
- Set `COOKIE_SECURE=1` when deployed behind HTTPS.
- Keep debug mode off.
- Use a production WSGI server such as Gunicorn where supported.
- Consider rate limiting login attempts, password reset, email verification, backups and managed database hosting.
- Never commit `.env`, secrets, personal data or your local database.

Chart.js and Google Fonts are loaded from external CDNs, so those visual assets need an internet connection.

## Ideas for version 2
- CSV export
- Follow-up reminders
- Calendar view
- Pagination
- Unit tests with pytest
- PostgreSQL deployment

## Resume bullet template
Built CareerTrack, a multi-user job application management web app using Python, Flask and SQLite, with password hashing, CRUD workflows, search/filter functionality, CSRF protection and interactive status analytics.

Only list features on your resume after you have run, tested and understood them.
