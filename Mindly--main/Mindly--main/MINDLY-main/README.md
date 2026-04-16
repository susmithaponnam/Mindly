# Mindly

Mindly is a Flask-based mental wellness web application with MongoDB as the backend database. It supports user accounts, journaling with emotion detection, habits, reminders, mental health assessments, recommendations, service booking, contact requests, and an admin dashboard.

## Project Structure

```text
MINDLY-main/
|-- app.py
|-- requirements.txt
|-- README.md
`-- MINDLY/
    |-- app.py
    |-- database.py
    |-- requirements.txt
    |-- blueprints/
    |-- static/
    |-- templates/
    |-- utils/
    |-- scripts/
    |-- training/
    `-- models/
```

## Tech Stack

- Backend: Flask
- Database: MongoDB with `pymongo`
- Authentication: Session-based login using Flask session
- Password hashing: `bcrypt`
- Sentiment analysis: `TextBlob`
- Emotion classification: rule-based logic plus a trained scikit-learn model
- Frontend: HTML, CSS, JavaScript
- Deployment server: `gunicorn` ready

## Installation

Install dependencies from the project root:

```powershell
pip install -r .\MINDLY\requirements.txt
```

## Commands To Open The Website

Start the website from the project root:

```powershell
cd .\MINDLY-main
python app.py
```

Then open this URL in the browser:

```text
http://127.0.0.1:5002
```

Open the admin page:

```text
http://127.0.0.1:5002/admin
```

Default local admin credentials:

```text
Username: admin
Password: mindly-admin
```

## MongoDB Backend And Where Data Is Stored

Mindly uses MongoDB as the backend database.

- MongoDB connection URI used by the app: `mongodb://localhost:27017/`
- Database name used by the app: `mindly`
- MongoDB server data folder on this system: `C:\Program Files\MongoDB\Server\8.2\data`

Important:

- MongoDB Compass is only a GUI viewer.
- Data can still be saved even if MongoDB Compass is not installed.
- The actual saving is done by the MongoDB server process (`mongod`), not by Compass.

Main collections used by the application:

- `users`
- `journals`
- `habits`
- `habit_logs`
- `reminders`
- `assessments`
- `booking_requests`
- `contact_messages`
- `admin_audit_logs`
- `counters`

## Terminal Commands To Show Backend Database Data

If `mongosh` is not installed, use Python commands from the terminal.

Show all collections:

```powershell
python -c "from pymongo import MongoClient; db=MongoClient('mongodb://localhost:27017/')['mindly']; print(db.list_collection_names())"
```

Show count of important collections:

```powershell
python -c "from pymongo import MongoClient; db=MongoClient('mongodb://localhost:27017/')['mindly']; cols=['users','journals','habits','habit_logs','reminders','assessments','booking_requests','contact_messages','admin_audit_logs']; [print(f'{c}: {db[c].count_documents({})}') for c in cols]"
```

Show sample user records:

```powershell
python -c "from pymongo import MongoClient; from pprint import pprint; db=MongoClient('mongodb://localhost:27017/')['mindly']; [pprint(x) for x in db.users.find().limit(5)]"
```

Show sample journal records:

```powershell
python -c "from pymongo import MongoClient; from pprint import pprint; db=MongoClient('mongodb://localhost:27017/')['mindly']; [pprint(x) for x in db.journals.find().limit(5)]"
```

Show sample reminder records:

```powershell
python -c "from pymongo import MongoClient; from pprint import pprint; db=MongoClient('mongodb://localhost:27017/')['mindly']; [pprint(x) for x in db.reminders.find().limit(5)]"
```

Show sample assessment records:

```powershell
python -c "from pymongo import MongoClient; from pprint import pprint; db=MongoClient('mongodb://localhost:27017/')['mindly']; [pprint(x) for x in db.assessments.find().limit(5)]"
```

Show one user by username:

```powershell
python -c "from pymongo import MongoClient; from pprint import pprint; db=MongoClient('mongodb://localhost:27017/')['mindly']; pprint(db.users.find_one({'username':'your_username'}))"
```

Quick demo flow for presentation:

```powershell
python -c "from pymongo import MongoClient; db=MongoClient('mongodb://localhost:27017/')['mindly']; print(db.list_collection_names())"
python -c "from pymongo import MongoClient; db=MongoClient('mongodb://localhost:27017/')['mindly']; cols=['users','journals','habits','reminders','assessments']; [print(f'{c}: {db[c].count_documents({})}') for c in cols]"
python -c "from pymongo import MongoClient; from pprint import pprint; db=MongoClient('mongodb://localhost:27017/')['mindly']; [pprint(x) for x in db.users.find().limit(3)]"
```

## High-Level Architecture

The app works in this flow:

1. The browser loads `MINDLY/templates/index.html`.
2. Frontend interactions are handled in `MINDLY/static/js/app.js`.
3. JavaScript sends API requests to Flask routes in `MINDLY/app.py` and the blueprint files in `MINDLY/blueprints/`.
4. Those routes call helper functions in `MINDLY/database.py`.
5. `database.py` reads and writes records in MongoDB.
6. Some routes also call `MINDLY/utils/mental_ai.py` for sentiment analysis, emotion prediction, assessment scoring, mood prediction, and recommendations.

## Main Files And Responsibilities

### Root app entry

- `app.py`
  Starts the Flask server from the project root and points to the internal app inside `MINDLY/`.

### Main Flask application

- `MINDLY/app.py`
  Creates the Flask app, registers all blueprints, initializes MongoDB, defines top-level routes such as `/`, `/privacy`, `/terms`, `/media/<filename>`, `/api/reminders`, `/api/contact`, and `/api/booking`.

### Database layer

- `MINDLY/database.py`
  Contains all MongoDB logic: connection, collection access, indexing, inserts, updates, deletes, and aggregated summaries.

### Frontend

- `MINDLY/templates/index.html`
  Main website UI where all user-facing sections are rendered.
- `MINDLY/static/js/app.js`
  Connects buttons, forms, view switching, API calls, charts, reminders, booking flow, and dashboard updates.
- `MINDLY/static/css/styles.css`
  Main styling for the website.
- `MINDLY/templates/admin.html`
  Admin dashboard UI.

### Feature modules

- `MINDLY/blueprints/auth.py`
  Signup, login, logout, session check, and profile update.
- `MINDLY/blueprints/journal.py`
  Journal save and fetch with emotion and sentiment detection.
- `MINDLY/blueprints/habits.py`
  Habit create, delete, log update, and habit analytics.
- `MINDLY/blueprints/dashboard.py`
  Dashboard summary data.
- `MINDLY/blueprints/assessment.py`
  PHQ-9 and GAD-7 assessment questions, scoring, and history.
- `MINDLY/blueprints/analytics.py`
  Mood prediction, recommendations, word trends, and sentiment trends.
- `MINDLY/blueprints/admin.py`
  Admin login, overview, users, bookings, contacts, assessments, audit, and CSV export.

### AI and ML utilities

- `MINDLY/utils/mental_ai.py`
  Handles sentiment analysis, rule-based emotion fallback, trained emotion model loading, assessment scoring, mood prediction, and recommendations.
- `MINDLY/scripts/generate_emotion_dataset.py`
  Generates training samples for emotion classification.
- `MINDLY/scripts/train_emotion_model.py`
  Trains the emotion classifier and saves it to `MINDLY/models/emotion_model.joblib`.
- `MINDLY/training/emotion_training_data.csv`
  Emotion training dataset.

## Website Sections And Where They Appear

These are the main visible sections in `MINDLY/templates/index.html`:

- Login form: `login-form`
- Signup form: `signup-form`
- Dashboard section: `view-dashboard`
- Assessment section: `view-assessment`
- Journal section: `view-journal`
- Habits section: `view-habits`
- Reminders section: `view-reminders`
- Profile section: `view-profile`
- Recommendations section: `view-recommendations`
- Booking section: `view-booking`
- Contact section: `view-contact`

JavaScript in `MINDLY/static/js/app.js` switches between these sections using the `switchView()` function.

## Feature-By-Feature Explanation

### 1. User signup and login

What the user sees on the website:

- Signup and login forms on the landing page

Frontend file:

- `MINDLY/templates/index.html`
- `MINDLY/static/js/app.js`

Backend file:

- `MINDLY/blueprints/auth.py`

Database file:

- `MINDLY/database.py`

How it works:

- The signup form sends data to `/api/signup`.
- `auth.py` validates the fields.
- `database.add_user()` stores the user in the `users` collection.
- Passwords are hashed with `bcrypt`.
- The login form sends data to `/api/login`.
- `database.get_user()` checks the username and password.
- On success, the Flask session stores `user_id`, `user_name`, and `username`.

Connected features:

- Every protected feature uses the session user ID.
- Profile, journals, habits, reminders, dashboard, assessments, and recommendations all depend on login.

Reflected on website:

- Login form and signup form on the landing page
- User identity displayed after session check

### 2. Profile management

What the user sees on the website:

- Profile page where name, username, email, and date of birth can be updated

Frontend file:

- `MINDLY/static/js/app.js`
- `MINDLY/templates/index.html`

Backend file:

- `MINDLY/blueprints/auth.py`

Database file:

- `MINDLY/database.py`

How it works:

- The profile page calls `/api/profile` with `GET` to load existing data.
- The save form sends `PUT` to `/api/profile`.
- `database.update_user_info()` updates the `users` collection.

Connected features:

- Booking page auto-fills user name and email from profile data.
- Admin user detail page also reads this data.

Reflected on website:

- `view-profile`

### 3. Journal with sentiment and emotion detection

What the user sees on the website:

- Calendar-based journal entry page
- Existing entries for selected dates
- Mood chart
- Optional image uploads

Frontend file:

- `MINDLY/templates/index.html`
- `MINDLY/static/js/app.js`

Backend file:

- `MINDLY/blueprints/journal.py`

AI utility file:

- `MINDLY/utils/mental_ai.py`

Database file:

- `MINDLY/database.py`

How it works:

- The frontend loads journals using `/api/journals`.
- Selecting a date fetches one entry using `/api/journals?date=YYYY-MM-DD`.
- Saving a journal sends a form POST with text, date, and optional images.
- `journal.py` computes sentiment using `analyze_sentiment()`.
- It predicts emotion using `predict_journal_emotion()`.
- Uploaded images are saved in the media folder and their paths are stored in MongoDB.
- `database.add_journal()` inserts or updates a record in `journals`.

Connected features:

- Dashboard uses journal sentiment data to show mood trends.
- Analytics uses journals for common words, sentiment breakdown, and prediction.
- Recommendations use the latest journal sentiment.
- Admin user detail shows recent journals.

Reflected on website:

- `view-journal`
- Calendar
- Saved entry display
- Journal mood chart

### 4. Habit tracker

What the user sees on the website:

- Habit list
- Add habit modal
- Weekly and monthly charts
- Habit detail modal
- Clickable daily habit status cells

Frontend file:

- `MINDLY/templates/index.html`
- `MINDLY/static/js/app.js`

Backend file:

- `MINDLY/blueprints/habits.py`

Database file:

- `MINDLY/database.py`

How it works:

- The app loads habits from `/api/habits`.
- Habit logs are loaded from `/api/habits/log`.
- New habits are sent to `/api/habits` with POST.
- Log updates are sent to `/api/habits/log` with POST.
- Deletes are sent to `/api/habits/<habit_id>` with DELETE.
- Habit statistics come from `/api/habits/stats`.
- `database.py` stores habits in `habits` and daily results in `habit_logs`.

Connected features:

- Dashboard uses habit streak, completion rate, and total habit counts.
- Recommendations consider habit completion rate.
- Mood prediction uses habit summary metrics.

Reflected on website:

- `view-habits`
- `habits-list`
- Weekly and monthly charts

### 5. Reminders

What the user sees on the website:

- Reminder list
- Add reminder modal
- Mark as done
- Delete reminder

Frontend file:

- `MINDLY/templates/index.html`
- `MINDLY/static/js/app.js`

Backend file:

- `MINDLY/app.py`

Database file:

- `MINDLY/database.py`

How it works:

- The page loads reminders from `/api/reminders`.
- Adding a reminder sends POST to `/api/reminders`.
- Marking done sends PUT to `/api/reminders/<id>`.
- Deleting sends DELETE to `/api/reminders/<id>`.
- Data is stored in the `reminders` collection.

Connected features:

- Admin overview counts reminders.
- Profile-based user session controls whose reminders are shown.

Reflected on website:

- `view-reminders`
- `reminders-list`

### 6. Mental health assessment

What the user sees on the website:

- PHQ-9 and GAD-7 questionnaire
- Risk result and score summary

Frontend file:

- `MINDLY/templates/index.html`
- `MINDLY/static/js/app.js`

Backend file:

- `MINDLY/blueprints/assessment.py`

AI utility file:

- `MINDLY/utils/mental_ai.py`

Database file:

- `MINDLY/database.py`

How it works:

- The frontend first fetches questions from `/api/assessment/questions`.
- The user answers both PHQ-9 and GAD-7 forms.
- Submission goes to `/api/assessment`.
- `score_assessment()` computes PHQ-9, GAD-7, total score, and risk level.
- `database.add_assessment()` stores the result in `assessments`.

Connected features:

- Dashboard shows latest risk trend.
- Recommendations use assessment risk.
- Mood prediction uses the latest assessments.
- Admin dashboard lists assessments and exports them.

Reflected on website:

- `view-assessment`

### 7. Dashboard

What the user sees on the website:

- Main overview cards
- Mood pattern summary
- Habit streak
- Risk status
- Suggested focus message

Frontend file:

- `MINDLY/static/js/app.js`
- `MINDLY/templates/index.html`

Backend file:

- `MINDLY/blueprints/dashboard.py`

Database file:

- `MINDLY/database.py`

How it works:

- The frontend calls `/api/dashboard`.
- `dashboard.py` combines data from journals, habits, habit logs, and assessments.
- It computes streaks, completed habits, sentiment percentages, mood labels, risk trend, and mood-habit correlation.
- The frontend renders these values in the dashboard cards.

Connected features:

- Depends on journal, habit, and assessment modules.
- Directs the user toward journal, habits, or booking based on current state.

Reflected on website:

- `view-dashboard`

### 8. Recommendations and predictive analytics

What the user sees on the website:

- Personalized recommendation cards
- Predicted mood/risk insights

Frontend file:

- `MINDLY/static/js/app.js`

Backend files:

- `MINDLY/blueprints/analytics.py`
- `MINDLY/utils/mental_ai.py`

Database file:

- `MINDLY/database.py`

How it works:

- The frontend fetches data from `/api/recommendations`.
- Analytics also supports `/api/analytics` and `/api/predict_mood`.
- `analytics.py` combines journal data, assessment history, sentiment percentages, and habit summaries.
- `mental_ai.py` computes prediction score and recommendation bundle.

Connected features:

- Depends on journals, habits, and assessments.
- Acts as a cross-feature intelligence layer that uses data from other modules.

Reflected on website:

- `view-recommendations`

### 9. Booking support or professional help

What the user sees on the website:

- Booking page with service type selection
- Provider cards
- Map
- Booking request form

Frontend file:

- `MINDLY/templates/index.html`
- `MINDLY/static/js/app.js`

Backend file:

- `MINDLY/app.py`

Database file:

- `MINDLY/database.py`

How it works:

- The booking page can prefill name and email from the profile.
- The user selects a service and provider.
- The form sends POST to `/api/booking`.
- `app.py` validates the request and calls `database.add_booking_request()`.
- Records are stored in `booking_requests`.

Connected features:

- Dashboard may suggest going to booking when risk is high.
- Admin dashboard manages booking request status and notes.

Reflected on website:

- `view-booking`

### 10. Contact form

What the user sees on the website:

- Contact page with message form

Frontend file:

- `MINDLY/templates/index.html`
- `MINDLY/static/js/app.js`

Backend file:

- `MINDLY/app.py`

Database file:

- `MINDLY/database.py`

How it works:

- The user fills the contact form.
- Frontend sends POST to `/api/contact`.
- `app.py` validates required fields.
- `database.add_contact_message()` inserts a record into `contact_messages`.

Connected features:

- Admin dashboard can review, update status, and export contacts.

Reflected on website:

- `view-contact`

### 11. Admin dashboard

What the admin sees on the website:

- Admin login page
- Overview counts
- User table
- User detail modal
- Bookings management
- Contacts management
- Assessment listing
- Audit log
- CSV export

Frontend files:

- `MINDLY/templates/admin.html`

Backend file:

- `MINDLY/blueprints/admin.py`

Database file:

- `MINDLY/database.py`

How it works:

- Admin logs in through `/api/admin/login`.
- Session variables `admin_logged_in` and `admin_username` are stored.
- Admin data is fetched from:
  - `/api/admin/overview`
  - `/api/admin/users`
  - `/api/admin/users/<id>`
  - `/api/admin/bookings`
  - `/api/admin/contacts`
  - `/api/admin/assessments`
  - `/api/admin/audit`
  - `/api/admin/export/<kind>`
- Updates to bookings and contacts are written back to MongoDB.
- Admin actions are saved into `admin_audit_logs`.

Connected features:

- Reads data from users, journals, habits, reminders, assessments, booking requests, and contact messages.
- Serves as the backend monitoring and management layer of the full system.

Reflected on website:

- `/admin`
- `MINDLY/templates/admin.html`

### 12. Emotion model training

What it is:

- This is an offline developer feature, not a direct website page.

Files:

- `MINDLY/scripts/generate_emotion_dataset.py`
- `MINDLY/scripts/train_emotion_model.py`
- `MINDLY/training/emotion_training_data.csv`
- `MINDLY/models/emotion_model.joblib`

How it works:

- `generate_emotion_dataset.py` creates a labeled CSV dataset for emotions.
- `train_emotion_model.py` trains a logistic regression text classifier using TF-IDF features.
- The trained model is saved as `emotion_model.joblib`.
- During runtime, `mental_ai.py` loads this model and uses it inside journal emotion prediction.
- If the ML model is unavailable or low-confidence, the app falls back to rule-based emotion inference.

Connected features:

- Journal save flow
- Dashboard mood visibility
- Analytics and recommendation quality

Reflected on website:

- Emotion labels shown on journal-related outputs and mood summaries

## How Features Connect To Each Other

- Login creates the active user session.
- Profile stores identity data used across the site.
- Journal creates mood and emotion data.
- Habits create routine and consistency data.
- Reminders create planning data.
- Assessment creates mental health score and risk data.
- Dashboard combines journal, habit, and assessment outputs.
- Recommendations use journal, habit, and assessment outputs.
- Booking is suggested when risk is elevated.
- Contact allows users to reach out for support.
- Admin gives a full operational view of stored backend data.

In short, this project is centered around one user record in MongoDB, and nearly every feature is tied together by `user_id`.

## Presentation Summary

If you need to explain the project quickly:

1. Start the app using `python app.py`.
2. Open `http://127.0.0.1:5002`.
3. Explain that the frontend is in `templates/index.html` and `static/js/app.js`.
4. Explain that Flask routes are inside `MINDLY/app.py` and `MINDLY/blueprints/`.
5. Explain that all persistent backend data is stored in MongoDB through `MINDLY/database.py`.
6. Show the terminal database commands to prove real backend storage.
7. Open `/admin` to show backend management and stored records in application form.

## Detailed Code Locations By Feature

This section is useful when presenting the project and pointing to the exact implementation files.

### Core app startup and routing

- Root launcher: `app.py`
  - `app.py:5` resolves the internal `MINDLY` package path
  - `app.py:11` starts the Flask app on port `5002`
- Main Flask app: `MINDLY/app.py`
  - `MINDLY/app.py:11` creates the Flask app
  - `MINDLY/app.py:26` initializes MongoDB
  - `MINDLY/app.py:28-34` registers all feature blueprints
  - `MINDLY/app.py:67` serves the main `index.html` page

How it works:
The root `app.py` starts the website, and the internal `MINDLY/app.py` wires together the routes, blueprints, sessions, uploads, and database setup.

### MongoDB connection and shared database layer

- `MINDLY/database.py:24` MongoDB URI
- `MINDLY/database.py:25` database name `mindly`
- `MINDLY/database.py:35` creates the MongoDB client
- `MINDLY/database.py:42` selects the active MongoDB database
- `MINDLY/database.py:106` creates indexes and initializes counters in `init_db()`

How it works:
All features read and write through `database.py`. The blueprints never talk to MongoDB directly; they call helper functions here.

### Login, signup, session, and profile

- Frontend UI:
  - `MINDLY/templates/index.html:346` login form
  - `MINDLY/templates/index.html:367` signup form
- Frontend logic:
  - `MINDLY/static/js/app.js:134` `checkSession()`
  - `MINDLY/static/js/app.js:147` login form submit
  - `MINDLY/static/js/app.js:169` signup form submit
  - `MINDLY/static/js/app.js:1100` `loadProfile()`
  - `MINDLY/static/js/app.js:1111` profile form submit
- Backend routes:
  - `MINDLY/blueprints/auth.py:15` signup validation helper
  - `MINDLY/blueprints/auth.py:33` `/api/login`
  - `MINDLY/blueprints/auth.py:64` `/api/signup`
  - `MINDLY/blueprints/auth.py:84` `/api/session`
  - `MINDLY/blueprints/auth.py:107` `/api/logout`
  - `MINDLY/blueprints/auth.py:114` `/api/profile`
- Database functions:
  - `MINDLY/database.py:136` `add_user()`
  - `MINDLY/database.py:154` `get_user()`
  - `MINDLY/database.py:161` `get_user_by_id()`
  - `MINDLY/database.py:165` `update_user_info()`

How it works:
The landing page forms call the auth API. The backend validates input, hashes passwords, stores users in MongoDB, creates sessions, and later loads profile data for the signed-in user.

### Journal entry, image upload, sentiment, and emotion prediction

- Website section:
  - `MINDLY/templates/index.html:521` journal view section
  - `MINDLY/templates/index.html:537` journal form
- Frontend logic:
  - `MINDLY/static/js/app.js:476` `initCalendar()`
  - `MINDLY/static/js/app.js:645` journal form submit
- Backend route:
  - `MINDLY/blueprints/journal.py:17` `/api/journals`
- Journal upload and save code:
  - `MINDLY/blueprints/journal.py:12-13` journal upload folder setup
  - `MINDLY/blueprints/journal.py:62` image file save with `file.save(...)`
  - `MINDLY/blueprints/journal.py:65` journal persistence through `database.add_journal(...)`
- AI logic:
  - `MINDLY/utils/mental_ai.py:38` `analyze_sentiment()`
  - `MINDLY/utils/mental_ai.py:99` `infer_emotion()`
  - `MINDLY/utils/mental_ai.py:120` `_load_emotion_model()`
  - `MINDLY/utils/mental_ai.py:137` `predict_journal_emotion()`
- Database functions:
  - `MINDLY/database.py:184` `add_journal()`
  - `MINDLY/database.py:223` `get_journals()`
  - `MINDLY/database.py:228` `get_journal_by_date()`
- Media serving:
  - `MINDLY/app.py:120` `/media/<filename>` route

How it works:
When the user saves a journal, the frontend sends text and optional images. The backend stores uploaded image files in the media folder, analyzes sentiment, predicts emotion, and then saves the journal record with image paths and AI outputs in MongoDB.

### Dashboard

- Website section:
  - `MINDLY/templates/index.html:442` dashboard view
- Frontend logic:
  - `MINDLY/static/js/app.js:272` `fetchDashboardData()`
- Backend route:
  - `MINDLY/blueprints/dashboard.py:19` `/api/dashboard`
- Dashboard helper:
  - `MINDLY/blueprints/dashboard.py:11` `_date_range()`
- Database functions used:
  - `MINDLY/database.py:348` `get_assessments()`
  - `MINDLY/database.py:223` `get_journals()`
  - `MINDLY/database.py:252` `get_habits()`
  - `MINDLY/database.py:273` `get_habit_logs()`
  - `MINDLY/database.py:354` `get_sentiment_summary()`
  - `MINDLY/database.py:377` `get_habit_completion_summary()`

How it works:
The dashboard merges data from journals, habits, and assessments into one response so the UI can show streaks, completion, mood scores, and latest risk in one place.

### Mental health assessment

- Website section:
  - `MINDLY/templates/index.html:504` assessment section
  - `MINDLY/templates/index.html:508` assessment form
- Frontend logic:
  - `MINDLY/static/js/app.js:298` `loadAssessmentOptions()`
  - `MINDLY/static/js/app.js:335` assessment form submit
- Backend routes:
  - `MINDLY/blueprints/assessment.py:13` `/api/assessment/questions`
  - `MINDLY/blueprints/assessment.py:30` `/api/assessment`
- AI scoring:
  - `MINDLY/utils/mental_ai.py:178` `score_assessment()`
  - `MINDLY/utils/mental_ai.py:8` `PHQ9_QUESTIONS`
  - `MINDLY/utils/mental_ai.py:21` `GAD7_QUESTIONS`
- Database functions:
  - `MINDLY/database.py:331` `add_assessment()`
  - `MINDLY/database.py:348` `get_assessments()`

How it works:
The frontend first loads the questionnaire text, then submits PHQ-9 and GAD-7 answers. The backend calculates risk, stores the result, and returns a summary to the same page.

### Habits and habit analytics

- Website section:
  - `MINDLY/templates/index.html:587` habits view
  - `MINDLY/templates/index.html:878` add habit form
- Frontend logic:
  - `MINDLY/static/js/app.js:731` `loadHabits()`
  - `MINDLY/static/js/app.js:925` `loadHabitStats()`
  - `MINDLY/static/js/app.js:973` add habit form submit
- Backend routes:
  - `MINDLY/blueprints/habits.py:82` `/api/habits`
  - `MINDLY/blueprints/habits.py:139` `/api/habits/<habit_id>`
  - `MINDLY/blueprints/habits.py:148` `/api/habits/log`
  - `MINDLY/blueprints/habits.py:182` `/api/habits/stats`
- Analytics helpers:
  - `MINDLY/blueprints/habits.py:12` `_week_dates()`
  - `MINDLY/blueprints/habits.py:42` `_habit_line_series()`
  - `MINDLY/blueprints/habits.py:60` `_habit_monthly_series()`
- Database functions:
  - `MINDLY/database.py:233` `add_habit()`
  - `MINDLY/database.py:252` `get_habits()`
  - `MINDLY/database.py:257` `log_habit()`
  - `MINDLY/database.py:273` `get_habit_logs()`
  - `MINDLY/database.py:296` `delete_habit()`
  - `MINDLY/database.py:377` `get_habit_completion_summary()`

How it works:
Habits are stored as master records, and daily progress is stored separately in habit logs. The stats route combines them into weekly and monthly chart data for the UI.

### Reminders

- Website section:
  - `MINDLY/templates/index.html:610` reminders view
  - `MINDLY/templates/index.html:922` add reminder form
- Frontend logic:
  - `MINDLY/static/js/app.js:1051` `loadReminders()`
  - `MINDLY/static/js/app.js:1083` add reminder form submit
- Backend routes:
  - `MINDLY/app.py:125` `/api/reminders`
  - `MINDLY/app.py:137` `/api/reminders/<int:reminder_id>`
- Database functions:
  - `MINDLY/database.py:302` `add_reminder()`
  - `MINDLY/database.py:317` `get_reminders()`
  - `MINDLY/database.py:322` `check_reminder()`
  - `MINDLY/database.py:326` `delete_reminder()`

How it works:
The reminders page loads the current user’s reminders, lets them add a new one, mark it done, or delete it. All actions update the `reminders` collection.

### Recommendations and predictive analytics

- Website section:
  - `MINDLY/templates/index.html:634` recommendations view
- Frontend logic:
  - `MINDLY/static/js/app.js:1136` `loadRecommendations()`
- Backend routes:
  - `MINDLY/blueprints/analytics.py:62` `/api/analytics`
  - `MINDLY/blueprints/analytics.py:100` `/api/predict_mood`
  - `MINDLY/blueprints/analytics.py:121` `/api/recommendations`
- Analytics helpers:
  - `MINDLY/blueprints/analytics.py:12` `_journal_sentiment_trend()`
  - `MINDLY/blueprints/analytics.py:30` `_common_words_from_journals()`
  - `MINDLY/blueprints/analytics.py:47` `_latest_journal_sentiment_label()`
- AI recommendation logic:
  - `MINDLY/utils/mental_ai.py:224` `mood_prediction()`
  - `MINDLY/utils/mental_ai.py:251` `recommendation_bundle()`

How it works:
This feature sits on top of journals, habits, and assessments. It does not save a separate record; instead, it computes insights dynamically from existing user data.

### Booking support and providers

- Website section:
  - `MINDLY/templates/index.html:641` booking view
  - `MINDLY/templates/index.html:725` booking form
- Frontend logic:
  - `MINDLY/static/js/app.js:1410` `loadBookingProfile()`
  - `MINDLY/static/js/app.js:1440` booking form submit
- Backend route:
  - `MINDLY/app.py:164` `/api/booking`
- Database functions:
  - `MINDLY/database.py:449` `add_booking_request()`
  - `MINDLY/database.py:504` `get_booking_requests()`
  - `MINDLY/database.py:621` `update_booking_request_admin()`

How it works:
The booking page prefills basic profile data, lets the user choose a service/provider, and saves the request in MongoDB for admin follow-up.

### Contact/support form

- Website section:
  - `MINDLY/templates/index.html:790` contact view
  - `MINDLY/templates/index.html:824` contact form
- Frontend logic:
  - `MINDLY/static/js/app.js:1164` contact form submit
- Backend route:
  - `MINDLY/app.py:148` `/api/contact`
- Database functions:
  - `MINDLY/database.py:582` `add_contact_message()`
  - `MINDLY/database.py:596` `get_contact_messages()`
  - `MINDLY/database.py:625` `update_contact_message_admin()`

How it works:
The contact form collects a support message from the logged-in user and stores it in `contact_messages`, where admins can later review and update its status.

### Admin dashboard

- Admin frontend:
  - `MINDLY/templates/admin.html:124` admin login form
- Admin backend routes:
  - `MINDLY/blueprints/admin.py:75` `/admin`
  - `MINDLY/blueprints/admin.py:85` `/api/admin/login`
  - `MINDLY/blueprints/admin.py:111` `/api/admin/overview`
  - `MINDLY/blueprints/admin.py:121` `/api/admin/users`
  - `MINDLY/blueprints/admin.py:149` `/api/admin/users/<int:user_id>`
  - `MINDLY/blueprints/admin.py:195` `/api/admin/bookings`
  - `MINDLY/blueprints/admin.py:236` `/api/admin/bookings/<int:booking_id>`
  - `MINDLY/blueprints/admin.py:251` `/api/admin/contacts`
  - `MINDLY/blueprints/admin.py:282` `/api/admin/contacts/<int:contact_id>`
  - `MINDLY/blueprints/admin.py:297` `/api/admin/assessments`
  - `MINDLY/blueprints/admin.py:331` `/api/admin/audit`
  - `MINDLY/blueprints/admin.py:359` `/api/admin/export/<kind>`
- Admin helper functions:
  - `MINDLY/blueprints/admin.py:17` `_admin_credentials()`
- Database functions:
  - `MINDLY/database.py:486` `get_admin_overview()`
  - `MINDLY/database.py:493` `get_all_users()`
  - `MINDLY/database.py:504` `get_booking_requests()`
  - `MINDLY/database.py:572` `get_recent_assessments_admin()`
  - `MINDLY/database.py:630` `add_admin_audit_log()`
  - `MINDLY/database.py:644` `get_admin_audit_logs()`
  - `MINDLY/database.py:655` `get_user_admin_detail()`

How it works:
The admin dashboard is a separate operational view. It reads data from the same MongoDB collections as the user app and adds management actions, filtering, and CSV export.

### Emotion dataset generation and model training

- Dataset generation file:
  - `MINDLY/scripts/generate_emotion_dataset.py:8` output CSV path
  - `MINDLY/scripts/generate_emotion_dataset.py:14` `_build_sentences()`
  - `MINDLY/scripts/generate_emotion_dataset.py:30` `label_samples()`
  - `MINDLY/scripts/generate_emotion_dataset.py:304` `sample_balanced_rows()`
  - `MINDLY/scripts/generate_emotion_dataset.py:319` `main()`
- Model training file:
  - `MINDLY/scripts/train_emotion_model.py:16` dataset path
  - `MINDLY/scripts/train_emotion_model.py:18` model output path
  - `MINDLY/scripts/train_emotion_model.py:22` `load_dataset()`
  - `MINDLY/scripts/train_emotion_model.py:38` `build_pipeline()`
  - `MINDLY/scripts/train_emotion_model.py:82` `main()`

How it works:
These scripts prepare text samples, train the emotion classifier, and save the model file later loaded by `mental_ai.py` during journal emotion prediction.
