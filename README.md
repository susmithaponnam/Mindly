# Mindly

Mindly is a mental wellness web application built to support users with daily self-reflection, mood tracking, habit building, reminders, mental health assessment, and guided support features. It combines journaling, structured self-checks, and simple analytics in one platform.

## Features

- User signup and login with session-based authentication
- Personal journal with emotion and sentiment analysis
- Habit tracker with daily progress logging
- Reminders for routines and self-care tasks
- Mental health assessment using PHQ-9 and GAD-7 style screening
- Personalized recommendations and mood insights
- Support/contact form
- Therapy/service booking module
- Admin dashboard to manage users, bookings, contacts, and assessments

## Tech Stack

### Frontend
- HTML
- CSS
- JavaScript
- Tailwind CSS
- Chart.js
- Font Awesome

### Backend
- Python
- Flask

### Database
- MongoDB
- PyMongo

### Libraries / Tools
- bcrypt for password hashing
- TextBlob for sentiment analysis
- scikit-learn for emotion classification
- joblib for model storage
- gunicorn for deployment

## Project Structure

```bash
MINDLY-main/
│── app.py
│── README.md
│── requirements.txt
│── MINDLY/
│   │── app.py
│   │── database.py
│   │── requirements.txt
│   │── blueprints/
│   │── static/
│   │── templates/
│   │── utils/
│   │── scripts/
│   │── training/
│   │── models/
Main Modules
auth.py
Handles signup, login, logout, session check, and profile updates.

journal.py
Manages journal entries, image uploads, and emotion tagging.

habits.py
Handles habit creation, logging, deletion, and stats.

assessment.py
Manages questionnaire loading and assessment result storage.

analytics.py
Generates mood insights, recommendations, and prediction-related responses.

admin.py
Provides admin login and management features for records and exports.

database.py
Contains MongoDB connection and database helper functions.

How It Works
A user creates an account or logs in.
The app stores user information securely in MongoDB.
The user can write journal entries, track habits, set reminders, and complete assessments.
The system analyzes journal sentiment and emotional patterns.
The dashboard presents summaries, insights, and recommendations.
Admin users can review bookings, contacts, and records through the admin panel.
Installation
1. Clone the repository
git clone https://github.com/your-username/mindly.git
cd mindly
2. Install dependencies
pip install -r MINDLY/requirements.txt
3. Start MongoDB
Make sure MongoDB is installed and running on:

mongodb://localhost:27017/
4. Run the project
python app.py
5. Open in browser
http://127.0.0.1:5002
Database
This project uses MongoDB with the default database name:

mindly
Main collections used:

users
journals
habits
habit_logs
reminders
assessments
booking_requests
contact_messages
admin_audit_logs

Security
Passwords are hashed using bcrypt
User authentication is handled with Flask sessions
Sensitive data is not hardcoded in production-ready design

Future Improvements
Email notifications for reminders and bookings
Better admin analytics dashboard
Role-based access control
Improved AI recommendation engine
Mobile responsive enhancements
Cloud deployment and environment-based configuration

Academic Purpose
This project was developed as a mental wellness support platform for academic/project purposes. It demonstrates full-stack development using Flask, MongoDB, frontend integration, authentication, analytics, and machine learning concepts in a practical application.

Author
Dakshayani susmitha ponnam
B.Tech/ Student Project

License
This project is for educational purposes.

