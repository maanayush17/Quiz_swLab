import uuid
from django.core.management.base import BaseCommand
from django.contrib.auth.models import User
from apps.accounts.models import UserProfile
from apps.quizzes.models import Category, Quiz, Question, Choice, QuizAttempt, UserAnswer


class Command(BaseCommand):
    help = 'Seeds sample categories, public & private quizzes, questions, choices, and test users.'

    def handle(self, *args, **kwargs):
        self.stdout.write("Seeding QuizMaster data...")

        # 1. Users
        admin_user, _ = User.objects.get_or_create(
            username='admin',
            defaults={
                'email': 'admin@quizmaster.local',
                'first_name': 'System',
                'last_name': 'Admin',
                'is_staff': True,
                'is_superuser': True,
            }
        )
        admin_user.set_password('admin123')
        admin_user.save()
        admin_user.profile.role = 'both'
        admin_user.profile.save()

        setter_user, _ = User.objects.get_or_create(
            username='setter_sarah',
            defaults={
                'email': 'sarah@quizmaster.local',
                'first_name': 'Sarah',
                'last_name': 'Host',
            }
        )
        setter_user.set_password('password123')
        setter_user.save()
        setter_user.profile.role = 'setter'
        setter_user.profile.is_setter_approved = True
        setter_user.profile.save()

        pending_setter, _ = User.objects.get_or_create(
            username='pending_peter',
            defaults={
                'email': 'peter@quizmaster.local',
                'first_name': 'Peter',
                'last_name': 'Pending',
            }
        )
        pending_setter.set_password('password123')
        pending_setter.save()
        pending_setter.profile.role = 'setter'
        pending_setter.profile.is_setter_approved = False
        pending_setter.profile.save()

        student1, _ = User.objects.get_or_create(
            username='student_alex',
            defaults={
                'email': 'alex@quizmaster.local',
                'first_name': 'Alex',
                'last_name': 'Rivera',
            }
        )
        student1.set_password('password123')
        student1.save()
        student1.profile.role = 'student'
        student1.profile.save()

        student2, _ = User.objects.get_or_create(
            username='student_maya',
            defaults={
                'email': 'maya@quizmaster.local',
                'first_name': 'Maya',
                'last_name': 'Chen',
            }
        )
        student2.set_password('password123')
        student2.save()
        student2.profile.role = 'student'
        student2.profile.save()

        self.stdout.write(self.style.SUCCESS("[OK] Users created."))

        # 2. Categories
        cat_py, _ = Category.objects.get_or_create(
            name='Python Programming',
            defaults={'slug': 'python-programming', 'icon': 'code', 'color': '#6366f1', 'description': 'Master Python syntax, data structures, OOP, and best practices.'}
        )
        cat_web, _ = Category.objects.get_or_create(
            name='Web Development & JS',
            defaults={'slug': 'web-development-js', 'icon': 'globe', 'color': '#f59e0b', 'description': 'Modern web standards, JavaScript DOM, APIs, and modern styling.'}
        )
        cat_db, _ = Category.objects.get_or_create(
            name='PostgreSQL & Databases',
            defaults={'slug': 'postgresql-databases', 'icon': 'database', 'color': '#3b82f6', 'description': 'Relational databases, SQL queries, indexing, and normalization.'}
        )
        cat_sci, _ = Category.objects.get_or_create(
            name='General Science',
            defaults={'slug': 'general-science', 'icon': 'atom', 'color': '#10b981', 'description': 'Physics, Chemistry, Astronomy, and natural science trivia.'}
        )

        self.stdout.write(self.style.SUCCESS("[OK] Categories created."))

        # 3. Public Quiz 1: Python Core Fundamentals
        q1, created1 = Quiz.objects.get_or_create(
            title='Python Core Fundamentals',
            creator=setter_user,
            defaults={
                'category': cat_py,
                'difficulty': 'easy',
                'is_public': True,
                'time_limit_mins': 10,
                'pass_percentage': 60,
                'description': 'Test your core understanding of Python syntax, data types, mutable vs immutable objects, and built-in functions.'
            }
        )
        if created1:
            # Q1
            qn1 = Question.objects.create(
                quiz=q1,
                prompt='Which of the following data structures in Python is immutable?',
                question_type='single',
                marks=2,
                explanation='Tuples cannot be modified after their creation, making them immutable.',
                order=0
            )
            Choice.objects.create(question=qn1, text='Tuple', is_correct=True)
            Choice.objects.create(question=qn1, text='List', is_correct=False)
            Choice.objects.create(question=qn1, text='Dictionary', is_correct=False)
            Choice.objects.create(question=qn1, text='Set', is_correct=False)

            # Q2
            qn2 = Question.objects.create(
                quiz=q1,
                prompt='What is the output of bool([]) in Python?',
                question_type='single',
                marks=2,
                explanation='Empty collections (lists, tuples, dicts) evaluate to False in a boolean context.',
                order=1
            )
            Choice.objects.create(question=qn2, text='False', is_correct=True)
            Choice.objects.create(question=qn2, text='True', is_correct=False)
            Choice.objects.create(question=qn2, text='None', is_correct=False)
            Choice.objects.create(question=qn2, text='TypeError', is_correct=False)

            # Q3
            qn3 = Question.objects.create(
                quiz=q1,
                prompt='Python is an interpreted, dynamically-typed programming language.',
                question_type='boolean',
                marks=1,
                explanation='Python code is executed line-by-line by the interpreter and variables do not need explicit type declarations.',
                order=2
            )
            Choice.objects.create(question=qn3, text='True', is_correct=True)
            Choice.objects.create(question=qn3, text='False', is_correct=False)

            # Q4
            qn4 = Question.objects.create(
                quiz=q1,
                prompt='Which built-in function returns the length of an iterable in Python?',
                question_type='single',
                marks=1,
                explanation='The len() function returns the number of items in an object.',
                order=3
            )
            Choice.objects.create(question=qn4, text='len()', is_correct=True)
            Choice.objects.create(question=qn4, text='length()', is_correct=False)
            Choice.objects.create(question=qn4, text='size()', is_correct=False)
            Choice.objects.create(question=qn4, text='count()', is_correct=False)

        # 4. Public Quiz 2: PostgreSQL & Database Mastery
        q2, created2 = Quiz.objects.get_or_create(
            title='PostgreSQL & Database Mastery',
            creator=setter_user,
            defaults={
                'category': cat_db,
                'difficulty': 'medium',
                'is_public': True,
                'time_limit_mins': 12,
                'pass_percentage': 70,
                'description': 'Dive into relational concepts, PostgreSQL data types (JSONB, UUID), primary keys, and query optimization.'
            }
        )
        if created2:
            qn1 = Question.objects.create(
                quiz=q2,
                prompt='What is the default TCP/IP port used by PostgreSQL server?',
                question_type='single',
                marks=2,
                explanation='The official standard port for PostgreSQL connections is 5432.',
                order=0
            )
            Choice.objects.create(question=qn1, text='5432', is_correct=True)
            Choice.objects.create(question=qn1, text='3306', is_correct=False)
            Choice.objects.create(question=qn1, text='8080', is_correct=False)
            Choice.objects.create(question=qn1, text='27017', is_correct=False)

            qn2 = Question.objects.create(
                quiz=q2,
                prompt='Which PostgreSQL data type is optimized for indexed, binary JSON storage?',
                question_type='single',
                marks=3,
                explanation='JSONB stores parsed binary representation of JSON, enabling fast GIN indexing and querying.',
                order=1
            )
            Choice.objects.create(question=qn2, text='JSONB', is_correct=True)
            Choice.objects.create(question=qn2, text='JSON', is_correct=False)
            Choice.objects.create(question=qn2, text='TEXT', is_correct=False)
            Choice.objects.create(question=qn2, text='BYTEA', is_correct=False)

            qn3 = Question.objects.create(
                quiz=q2,
                prompt='A FOREIGN KEY constraint enforces referential integrity between tables.',
                question_type='boolean',
                marks=1,
                explanation='Foreign keys prevent actions that would destroy links between tables.',
                order=2
            )
            Choice.objects.create(question=qn3, text='True', is_correct=True)
            Choice.objects.create(question=qn3, text='False', is_correct=False)

        # 5. Private Quiz 1: Exclusive Advanced Python Challenge
        private_uuid = uuid.UUID('e7f12a34-5b67-4c89-a012-3456789abcde')
        q3, created3 = Quiz.objects.get_or_create(
            title='Exclusive Advanced Python Challenge',
            creator=setter_user,
            defaults={
                'category': cat_py,
                'difficulty': 'hard',
                'is_public': False,  # PRIVATE QUIZ!
                'access_code': private_uuid,
                'time_limit_mins': 15,
                'pass_percentage': 75,
                'description': 'Private invitation-only assessment on decorators, generators, metaclasses, and memory management.'
            }
        )
        if created3:
            qn1 = Question.objects.create(
                quiz=q3,
                prompt='Which keyword is used to pause a generator function and return an intermediate value in Python?',
                question_type='single',
                marks=3,
                explanation='The yield keyword turns a regular function into a generator iterator.',
                order=0
            )
            Choice.objects.create(question=qn1, text='yield', is_correct=True)
            Choice.objects.create(question=qn1, text='return', is_correct=False)
            Choice.objects.create(question=qn1, text='pause', is_correct=False)
            Choice.objects.create(question=qn1, text='next', is_correct=False)

            qn2 = Question.objects.create(
                quiz=q3,
                prompt='In Python, what is the Global Interpreter Lock (GIL)?',
                question_type='single',
                marks=4,
                explanation='GIL is a mutex that prevents multiple native threads from executing Python bytecodes at once in CPython.',
                order=1
            )
            Choice.objects.create(question=qn2, text='A mutex that synchronizes the execution of threads so only one thread executes bytecodes at a time', is_correct=True)
            Choice.objects.create(question=qn2, text='A memory garbage collection algorithm', is_correct=False)
            Choice.objects.create(question=qn2, text='A security firewall for socket network requests', is_correct=False)
            Choice.objects.create(question=qn2, text='A compiler optimization flag for JIT', is_correct=False)

        # 6. Sample completed attempts for Attendees Roster Demonstration
        if created1:
            # Alex attempt on Quiz 1
            att1 = QuizAttempt.objects.create(
                quiz=q1,
                user=student1,
                score=5.0,
                total_marks=6.0,
                percentage=83.33,
                passed=True,
                time_taken_seconds=125
            )
            for qn in q1.questions.all():
                correct_c = qn.choices.filter(is_correct=True).first()
                ua = UserAnswer.objects.create(
                    attempt=att1,
                    question=qn,
                    marks_obtained=qn.marks if qn.order < 3 else 0,
                    is_correct=qn.order < 3
                )
                if correct_c:
                    ua.selected_choices.add(correct_c)

            # Maya attempt on Quiz 1
            att2 = QuizAttempt.objects.create(
                quiz=q1,
                user=student2,
                score=6.0,
                total_marks=6.0,
                percentage=100.0,
                passed=True,
                time_taken_seconds=88
            )
            for qn in q1.questions.all():
                correct_c = qn.choices.filter(is_correct=True).first()
                ua = UserAnswer.objects.create(
                    attempt=att2,
                    question=qn,
                    marks_obtained=qn.marks,
                    is_correct=True
                )
                if correct_c:
                    ua.selected_choices.add(correct_c)

        self.stdout.write(self.style.SUCCESS("[OK] Sample quizzes, questions, choices, and attempt records seeded successfully!"))
        self.stdout.write(self.style.NOTICE(f"Private Quiz Secret Link Code: {private_uuid}"))
