# QuizMaster - Online Quiz & Assessment Platform

QuizMaster is a Django-based interactive quiz platform that allows hosts to create timed quizzes, invite participants via access codes, and automatically grade student submissions with a real-time host gradebook.

## Features

- **Public & Private Quizzes**: Explore public quizzes or join private assessments with secret access codes.
- **Timed Quiz Player**: Countdown timer, interactive question palette, and instant evaluation on submission.
- **Quiz Host Studio**: Create customized quizzes with multiple choices, mark schemes, and explanations.
- **Live Gradebook**: Real-time tracking of participants, scores, pass/fail status, and submission times.
- **Admin Management**: Full administrative moderation for quiz setters and categories.

## Setup Instructions

1. **Clone the repository:**
   ```bash
   git clone <your-repo-url>
   cd quizmaster
   ```

2. **Create and activate a virtual environment:**
   ```bash
   python -m venv venv
   # On Windows:
   venv\Scripts\activate
   # On macOS/Linux:
   source venv/bin/activate
   ```

3. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

4. **Apply database migrations:**
   ```bash
   python manage.py migrate
   ```

5. **(Optional) Seed sample data:**
   ```bash
   python manage.py seed_data
   ```

6. **Create a superuser (if not seeded):**
   ```bash
   python manage.py createsuperuser
   ```

7. **Run the development server:**
   ```bash
   python manage.py runserver
   ```
   Open `http://127.0.0.1:8000/` in your browser.
