import html
import random
import requests
from django.db import transaction
from .models import Category, Quiz, Question, Choice, QuizAttempt, UserAnswer


OPENTDB_CATEGORY_MAP = {
    'General Knowledge': 9,
    'Science & Nature': 17,
    'Computers & Tech': 18,
    'Mathematics': 19,
    'Mythology': 20,
    'Sports': 21,
    'Geography': 22,
    'History': 23,
    'Politics': 24,
    'Art': 25,
    'Celebrities': 26,
    'Animals': 27,
    'Vehicles': 28,
    'Film': 11,
    'Music': 12,
    'Video Games': 15,
}


def get_available_api_categories():
    """Return dictionary of categories supported for auto-generation."""
    return OPENTDB_CATEGORY_MAP


def fetch_questions_from_opentdb(amount=5, category_id=None, difficulty=None, question_type=None):
    """
    Fetch questions from Open Trivia DB API and unescape HTML entities.
    Returns list of dicts: [
      {
        'prompt': '...',
        'question_type': 'single' | 'boolean',
        'choices': [{'text': '...', 'is_correct': bool}, ...],
        'explanation': '...'
      }
    ]
    """
    url = f"https://opentdb.com/api.php?amount={amount}"
    if category_id:
        url += f"&category={category_id}"
    if difficulty and difficulty in ['easy', 'medium', 'hard']:
        url += f"&difficulty={difficulty}"
    if question_type in ['multiple', 'boolean']:
        url += f"&type={question_type}"

    try:
        response = requests.get(url, timeout=10)
        data = response.json()
        if data.get('response_code') == 0:
            results = data.get('results', [])
            parsed_questions = []

            for item in results:
                prompt = html.unescape(item.get('question', ''))
                correct_answer = html.unescape(item.get('correct_answer', ''))
                incorrect_answers = [html.unescape(ans) for ans in item.get('incorrect_answers', [])]
                
                raw_type = item.get('type')
                q_type = 'boolean' if raw_type == 'boolean' else 'single'

                all_choices = []
                all_choices.append({'text': correct_answer, 'is_correct': True})
                for inc in incorrect_answers:
                    all_choices.append({'text': inc, 'is_correct': False})

                # Shuffle choices so correct answer isn't always first
                random.shuffle(all_choices)

                parsed_questions.append({
                    'prompt': prompt,
                    'question_type': q_type,
                    'choices': all_choices,
                    'explanation': f"The correct answer is: {correct_answer}."
                })

            return parsed_questions
    except Exception as e:
        print(f"Error fetching from OpenTDB: {e}")

    # Fallback to local high-quality questions if network fails or rate limited
    return get_fallback_questions(amount)


def get_fallback_questions(amount=5):
    """Fallback sample questions if external API is unreachable."""
    fallback_pool = [
        {
            'prompt': 'What does HTTP stand for in web development?',
            'question_type': 'single',
            'choices': [
                {'text': 'HyperText Transfer Protocol', 'is_correct': True},
                {'text': 'High Text Translation Protocol', 'is_correct': False},
                {'text': 'Hyperlink Test Transport Protocol', 'is_correct': False},
                {'text': 'Hyper Transfer Text Process', 'is_correct': False}
            ],
            'explanation': 'HTTP stands for HyperText Transfer Protocol, the underlying protocol used by the World Wide Web.'
        },
        {
            'prompt': 'In Python, which of the following is an immutable data type?',
            'question_type': 'single',
            'choices': [
                {'text': 'Tuple', 'is_correct': True},
                {'text': 'List', 'is_correct': False},
                {'text': 'Dictionary', 'is_correct': False},
                {'text': 'Set', 'is_correct': False}
            ],
            'explanation': 'Tuples in Python cannot be changed after creation, making them immutable.'
        },
        {
            'prompt': 'PostgreSQL is an Object-Relational Database Management System (ORDBMS).',
            'question_type': 'boolean',
            'choices': [
                {'text': 'True', 'is_correct': True},
                {'text': 'False', 'is_correct': False}
            ],
            'explanation': 'PostgreSQL is indeed an open-source object-relational database system.'
        },
        {
            'prompt': 'What is the default port for PostgreSQL database servers?',
            'question_type': 'single',
            'choices': [
                {'text': '5432', 'is_correct': True},
                {'text': '3306', 'is_correct': False},
                {'text': '8000', 'is_correct': False},
                {'text': '27017', 'is_correct': False}
            ],
            'explanation': 'The standard default port for PostgreSQL is 5432.'
        },
        {
            'prompt': 'Which Django command applies database migrations?',
            'question_type': 'single',
            'choices': [
                {'text': 'python manage.py migrate', 'is_correct': True},
                {'text': 'python manage.py makemigrations', 'is_correct': False},
                {'text': 'python manage.py runserver', 'is_correct': False},
                {'text': 'python manage.py sqlmigrate', 'is_correct': False}
            ],
            'explanation': 'manage.py migrate synchronizes the database state with the current set of models and migrations.'
        }
    ]
    return fallback_pool[:amount]


@transaction.atomic
def grade_quiz_submission(quiz, user, answers_data, time_taken_seconds=0):
    """
    Grade a student's quiz submission.
    answers_data is a dict: { question_id: [selected_choice_id_1, ...] }
    """
    questions = quiz.questions.prefetch_related('choices').all()
    total_marks = 0
    total_score = 0
    created_answers = []

    # Calculate marks
    for question in questions:
        q_marks = question.marks
        total_marks += q_marks
        
        # Get submitted choice IDs for this question
        raw_selected = answers_data.get(str(question.id), [])
        if not isinstance(raw_selected, list):
            raw_selected = [raw_selected]
        selected_ids = [int(cid) for cid in raw_selected if str(cid).isdigit()]

        correct_choices = set(question.choices.filter(is_correct=True).values_list('id', flat=True))
        selected_set = set(selected_ids)

        is_correct = (selected_set == correct_choices and len(correct_choices) > 0)
        marks_obtained = q_marks if is_correct else 0
        total_score += marks_obtained

        created_answers.append({
            'question': question,
            'selected_choice_ids': selected_ids,
            'marks_obtained': marks_obtained,
            'is_correct': is_correct
        })

    # Compute percentage
    percentage = (total_score / total_marks * 100) if total_marks > 0 else 0.0
    passed = percentage >= quiz.pass_percentage

    # Create QuizAttempt record
    attempt = QuizAttempt.objects.create(
        quiz=quiz,
        user=user,
        score=total_score,
        total_marks=total_marks,
        percentage=round(percentage, 2),
        passed=passed,
        time_taken_seconds=max(0, time_taken_seconds)
    )

    # Create UserAnswer records
    for ans in created_answers:
        user_ans = UserAnswer.objects.create(
            attempt=attempt,
            question=ans['question'],
            marks_obtained=ans['marks_obtained'],
            is_correct=ans['is_correct']
        )
        if ans['selected_choice_ids']:
            user_ans.selected_choices.set(ans['selected_choice_ids'])

    return attempt
