import uuid
from django.test import TestCase, Client
from django.contrib.auth.models import User
from django.urls import reverse
from .models import Category, Quiz, Question, Choice, QuizAttempt, UserAnswer
from .services import grade_quiz_submission, get_fallback_questions


class QuizPlatformTests(TestCase):
    def setUp(self):
        self.client = Client()
        
        # Create users
        self.setter = User.objects.create_user(username='host_jane', password='password123')
        self.setter.profile.role = 'setter'
        self.setter.profile.is_setter_approved = True
        self.setter.profile.save()

        self.pending_setter = User.objects.create_user(username='unapproved_ted', password='password123')
        self.pending_setter.profile.role = 'setter'
        self.pending_setter.profile.is_setter_approved = False
        self.pending_setter.profile.save()

        self.student = User.objects.create_user(username='player_bob', password='password123')
        self.student.profile.role = 'student'
        self.student.profile.save()

        # Category
        self.category = Category.objects.create(name='Python Test', color='#6366f1')

        # Public Quiz
        self.public_quiz = Quiz.objects.create(
            title='Public Python Quiz',
            creator=self.setter,
            category=self.category,
            difficulty='easy',
            is_public=True,
            time_limit_mins=10,
            pass_percentage=60
        )
        
        # Question 1 (2 marks)
        self.q1 = Question.objects.create(
            quiz=self.public_quiz,
            prompt='Is Python interpreted?',
            question_type='boolean',
            marks=2,
            explanation='Yes it is.',
            order=0
        )
        self.c1_correct = Choice.objects.create(question=self.q1, text='True', is_correct=True)
        self.c1_wrong = Choice.objects.create(question=self.q1, text='False', is_correct=False)

        # Question 2 (3 marks)
        self.q2 = Question.objects.create(
            quiz=self.public_quiz,
            prompt='Which data type is mutable in Python?',
            question_type='single',
            marks=3,
            explanation='Lists are mutable.',
            order=1
        )
        self.c2_correct = Choice.objects.create(question=self.q2, text='List', is_correct=True)
        self.c2_wrong = Choice.objects.create(question=self.q2, text='Tuple', is_correct=False)

        # Private Quiz
        self.private_uuid = uuid.uuid4()
        self.private_quiz = Quiz.objects.create(
            title='Secret Exam',
            creator=self.setter,
            category=self.category,
            difficulty='hard',
            is_public=False,
            access_code=self.private_uuid,
            time_limit_mins=5,
            pass_percentage=80
        )

    def test_public_quiz_in_explore_feed(self):
        """Public quizzes appear on explore feed, private quizzes are hidden."""
        response = self.client.get(reverse('quizzes:home'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Public Python Quiz')
        self.assertNotContains(response, 'Secret Exam')

    def test_private_quiz_join_via_access_code(self):
        """Private quiz is accessible via secret access code."""
        # Test direct code URL
        response = self.client.get(reverse('quizzes:join_private_link', kwargs={'access_code': self.private_uuid}))
        self.assertEqual(response.status_code, 302)
        self.assertRedirects(response, reverse('quizzes:quiz_detail', kwargs={'slug': self.private_quiz.slug}))

        # Test POST form with access code
        post_response = self.client.post(reverse('quizzes:join_private'), {'access_code': str(self.private_uuid)})
        self.assertEqual(post_response.status_code, 302)
        self.assertRedirects(post_response, reverse('quizzes:quiz_detail', kwargs={'slug': self.private_quiz.slug}))

    def test_grading_engine(self):
        """Test scoring engine with 1 correct and 1 incorrect answer."""
        answers_data = {
            str(self.q1.id): [str(self.c1_correct.id)], # Correct (+2 marks)
            str(self.q2.id): [str(self.c2_wrong.id)],   # Wrong (0 marks)
        }

        attempt = grade_quiz_submission(
            quiz=self.public_quiz,
            user=self.student,
            answers_data=answers_data,
            time_taken_seconds=45
        )

        self.assertEqual(attempt.score, 2.0)
        self.assertEqual(attempt.total_marks, 5.0)
        self.assertEqual(attempt.percentage, 40.0)
        self.assertFalse(attempt.passed)  # 40% < 60%
        self.assertEqual(attempt.time_taken_seconds, 45)

    def test_perfect_score_passed(self):
        """Test perfect score passes the quiz."""
        answers_data = {
            str(self.q1.id): [str(self.c1_correct.id)], # Correct (+2 marks)
            str(self.q2.id): [str(self.c2_correct.id)], # Correct (+3 marks)
        }

        attempt = grade_quiz_submission(
            quiz=self.public_quiz,
            user=self.student,
            answers_data=answers_data,
            time_taken_seconds=60
        )

        self.assertEqual(attempt.score, 5.0)
        self.assertEqual(attempt.percentage, 100.0)
        self.assertTrue(attempt.passed)

    def test_setter_attendees_gradebook(self):
        """Approved setter can view attendees gradebook for their hosted quiz."""
        grade_quiz_submission(
            quiz=self.public_quiz,
            user=self.student,
            answers_data={str(self.q1.id): [str(self.c1_correct.id)]},
            time_taken_seconds=30
        )

        self.client.login(username='host_jane', password='password123')
        response = self.client.get(reverse('quizzes:setter_attendees', kwargs={'slug': self.public_quiz.slug}))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'player_bob')
        self.assertContains(response, 'Attendee Gradebook')

    def test_unapproved_setter_blocked_from_studio(self):
        """Unapproved setter is blocked and redirected with warning."""
        self.client.login(username='unapproved_ted', password='password123')
        response = self.client.get(reverse('quizzes:setter_dashboard'))
        self.assertEqual(response.status_code, 302)
        self.assertRedirects(response, reverse('accounts:profile'))

        # Once approved by admin
        self.pending_setter.profile.is_setter_approved = True
        self.pending_setter.profile.save()

        response2 = self.client.get(reverse('quizzes:setter_dashboard'))
        self.assertEqual(response2.status_code, 200)

    def test_fallback_questions_generator(self):
        """Verify API fallback question generator."""
        questions = get_fallback_questions(3)
        self.assertEqual(len(questions), 3)
        self.assertTrue('prompt' in questions[0])
        self.assertTrue('choices' in questions[0])
