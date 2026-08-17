import json
import uuid
from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import JsonResponse, Http404
from django.db.models import Q, Count, Avg, Max
from django.core.paginator import Paginator
from django.utils import timezone
from .models import Category, Quiz, Question, Choice, QuizAttempt, UserAnswer
from .forms import QuizForm
from .services import (
    fetch_questions_from_opentdb,
    grade_quiz_submission,
    get_available_api_categories
)


def home_view(request):
    """Explore public quizzes with filtering and search."""
    search_query = request.GET.get('q', '').strip()
    category_slug = request.GET.get('category', '').strip()
    difficulty = request.GET.get('difficulty', '').strip()

    quizzes = Quiz.objects.filter(is_public=True, is_published=True).select_related('category', 'creator').prefetch_related('questions', 'attempts')

    if search_query:
        quizzes = quizzes.filter(
            Q(title__icontains=search_query) |
            Q(description__icontains=search_query) |
            Q(category__name__icontains=search_query)
        )

    if category_slug:
        quizzes = quizzes.filter(category__slug=category_slug)

    if difficulty:
        quizzes = quizzes.filter(difficulty=difficulty)

    paginator = Paginator(quizzes, 9)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    categories = Category.objects.annotate(quiz_count=Count('quizzes', filter=Q(quizzes__is_public=True, quizzes__is_published=True)))
    
    # Platform stats
    total_quizzes_count = Quiz.objects.filter(is_published=True).count()
    total_attempts_count = QuizAttempt.objects.count()
    total_passed_count = QuizAttempt.objects.filter(passed=True).count()

    context = {
        'page_obj': page_obj,
        'categories': categories,
        'selected_category': category_slug,
        'selected_difficulty': difficulty,
        'search_query': search_query,
        'total_quizzes_count': total_quizzes_count,
        'total_attempts_count': total_attempts_count,
        'total_passed_count': total_passed_count,
    }
    return render(request, 'quizzes/home.html', context)


def join_private_view(request, access_code=None):
    """Direct URL or manual access code entry for private quizzes."""
    if access_code:
        try:
            quiz = get_object_or_404(Quiz, access_code=access_code, is_published=True)
            return redirect('quizzes:quiz_detail', slug=quiz.slug)
        except (ValueError, Http404):
            messages.error(request, "Invalid or expired quiz access link.")
            return redirect('quizzes:join_private')

    if request.method == 'POST':
        raw_code = request.POST.get('access_code', '').strip()
        try:
            # Check if input is a full URL or a UUID code
            if '/' in raw_code:
                code_part = raw_code.rstrip('/').split('/')[-1]
            else:
                code_part = raw_code

            quiz_uuid = uuid.UUID(code_part)
            quiz = get_object_or_404(Quiz, access_code=quiz_uuid, is_published=True)
            return redirect('quizzes:quiz_detail', slug=quiz.slug)
        except (ValueError, Http404):
            messages.error(request, "No quiz found with that secret access code. Please check and try again.")

    return render(request, 'quizzes/private_join.html')


def quiz_detail_view(request, slug):
    """Overview and instructions before starting the quiz."""
    quiz = get_object_or_404(
        Quiz.objects.select_related('creator', 'category').prefetch_related('questions'),
        slug=slug,
        is_published=True
    )

    user_attempts = None
    if request.user.is_authenticated:
        user_attempts = QuizAttempt.objects.filter(quiz=quiz, user=request.user).order_by('-completed_at')

    context = {
        'quiz': quiz,
        'user_attempts': user_attempts,
        'is_creator': request.user.is_authenticated and quiz.creator == request.user,
    }
    return render(request, 'quizzes/quiz_detail.html', context)


@login_required
def quiz_take_view(request, slug):
    """Interactive timed quiz taking player."""
    quiz = get_object_or_404(
        Quiz.objects.prefetch_related('questions__choices'),
        slug=slug,
        is_published=True
    )

    questions = list(quiz.questions.all())
    if quiz.randomize_questions:
        import random
        random.shuffle(questions)

    if not questions:
        messages.warning(request, "This quiz doesn't have any questions yet.")
        return redirect('quizzes:quiz_detail', slug=quiz.slug)

    context = {
        'quiz': quiz,
        'questions': questions,
        'time_limit_seconds': quiz.time_limit_mins * 60,
    }
    return render(request, 'quizzes/quiz_take.html', context)


@login_required
def quiz_submit_view(request, slug):
    """Grade submitted quiz and redirect to result view."""
    if request.method != 'POST':
        return redirect('quizzes:quiz_detail', slug=slug)

    quiz = get_object_or_404(Quiz, slug=slug, is_published=True)
    time_taken = int(request.POST.get('time_taken', 0))

    answers_data = {}
    for key, values in request.POST.lists():
        if key.startswith('question_'):
            q_id = key.replace('question_', '')
            answers_data[q_id] = values

    attempt = grade_quiz_submission(
        quiz=quiz,
        user=request.user,
        answers_data=answers_data,
        time_taken_seconds=time_taken
    )

    return redirect('quizzes:quiz_result', attempt_id=attempt.id)


@login_required
def quiz_result_view(request, attempt_id):
    """Student's individual score and answer review."""
    attempt = get_object_or_404(
        QuizAttempt.objects.select_related('quiz', 'quiz__category', 'quiz__creator', 'user').prefetch_related(
            'answers__question__choices',
            'answers__selected_choices'
        ),
        id=attempt_id
    )

    # Permission check: Student can view their own result, or Quiz Creator can view
    if attempt.user != request.user and attempt.quiz.creator != request.user and not request.user.is_staff:
        messages.error(request, "You do not have permission to view this result.")
        return redirect('quizzes:home')

    answers_review = []
    for ans in attempt.answers.all():
        selected_ids = set(ans.selected_choices.values_list('id', flat=True))
        choices_data = []
        for choice in ans.question.choices.all():
            is_selected = choice.id in selected_ids
            choices_data.append({
                'id': choice.id,
                'text': choice.text,
                'is_correct': choice.is_correct,
                'is_selected': is_selected,
            })
        answers_review.append({
            'answer': ans,
            'question': ans.question,
            'is_correct': ans.is_correct,
            'marks_obtained': ans.marks_obtained,
            'choices': choices_data,
        })

    context = {
        'attempt': attempt,
        'quiz': attempt.quiz,
        'answers_review': answers_review,
        'is_creator_view': attempt.quiz.creator == request.user and attempt.user != request.user,
    }
    return render(request, 'quizzes/quiz_result.html', context)


from functools import wraps

def approved_setter_required(view_func):
    """Decorator ensuring that only admin-approved Quiz Setters can access creator endpoints."""
    @wraps(view_func)
    def _wrapped_view(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect('accounts:login')
        profile = getattr(request.user, 'profile', None)
        if not profile or not profile.is_setter:
            if profile and profile.is_pending_setter_approval:
                messages.warning(
                    request,
                    "⏳ Your Quiz Setter account is pending approval by the platform administrator. "
                    "You will be granted quiz creation privileges once approved."
                )
            else:
                messages.error(request, "Access restricted: You must be an approved Quiz Setter to access the Host Studio.")
            return redirect('accounts:profile')
        return view_func(request, *args, **kwargs)
    return _wrapped_view


# ==========================================
# QUIZ SETTER / HOST VIEWS
# ==========================================

@approved_setter_required
def setter_dashboard(request):
    """Hub for quiz creators to manage their quizzes and inspect student participation."""
    user_quizzes = Quiz.objects.filter(creator=request.user).select_related('category').prefetch_related('attempts', 'questions').order_by('-created_at')

    total_created = user_quizzes.count()
    total_attendees = QuizAttempt.objects.filter(quiz__creator=request.user).values('user').distinct().count()
    total_submissions = QuizAttempt.objects.filter(quiz__creator=request.user).count()

    context = {
        'user_quizzes': user_quizzes,
        'total_created': total_created,
        'total_attendees': total_attendees,
        'total_submissions': total_submissions,
    }
    return render(request, 'quizzes/setter_dashboard.html', context)


@approved_setter_required
def setter_quiz_create(request):
    """Dynamic quiz creator with manual question builder and OpenTDB API generator."""
    if request.method == 'POST':
        form = QuizForm(request.POST)
        questions_payload = request.POST.get('questions_json', '[]')

        if form.is_valid():
            try:
                questions_data = json.loads(questions_payload)
            except json.JSONDecodeError:
                questions_data = []

            if not questions_data:
                messages.error(request, "Please add at least one question to your quiz.")
                return render(request, 'quizzes/setter_quiz_form.html', {
                    'form': form,
                    'api_categories': get_available_api_categories(),
                    'is_edit': False
                })

            quiz = form.save(commit=False)
            quiz.creator = request.user
            quiz.save()

            # Save questions & choices
            for idx, q_item in enumerate(questions_data):
                prompt = q_item.get('prompt', '').strip()
                if not prompt:
                    continue
                q_type = q_item.get('question_type', 'single')
                marks = int(q_item.get('marks', 1))
                explanation = q_item.get('explanation', '').strip()

                question = Question.objects.create(
                    quiz=quiz,
                    prompt=prompt,
                    question_type=q_type,
                    marks=marks,
                    explanation=explanation,
                    order=idx
                )

                choices = q_item.get('choices', [])
                for choice in choices:
                    text = choice.get('text', '').strip()
                    if text:
                        Choice.objects.create(
                            question=question,
                            text=text,
                            is_correct=bool(choice.get('is_correct', False))
                        )

            messages.success(request, f"Quiz '{quiz.title}' created successfully!")
            if not quiz.is_public:
                messages.info(request, f"This is a Private quiz. Your share link is ready on your dashboard!")
            return redirect('quizzes:setter_dashboard')
    else:
        form = QuizForm(initial={'is_public': True, 'time_limit_mins': 10, 'pass_percentage': 60})

    context = {
        'form': form,
        'api_categories': get_available_api_categories(),
        'is_edit': False,
        'existing_questions_json': '[]'
    }
    return render(request, 'quizzes/setter_quiz_form.html', context)


@approved_setter_required
def setter_quiz_edit(request, slug):
    """Edit existing quiz and its questions."""
    quiz = get_object_or_404(Quiz, slug=slug, creator=request.user)

    if request.method == 'POST':
        form = QuizForm(request.POST, instance=quiz)
        questions_payload = request.POST.get('questions_json', '[]')

        if form.is_valid():
            try:
                questions_data = json.loads(questions_payload)
            except json.JSONDecodeError:
                questions_data = []

            if not questions_data:
                messages.error(request, "A quiz must have at least one question.")
                return redirect('quizzes:setter_quiz_edit', slug=quiz.slug)

            quiz = form.save()

            # Delete old questions and recreate
            quiz.questions.all().delete()

            for idx, q_item in enumerate(questions_data):
                prompt = q_item.get('prompt', '').strip()
                if not prompt:
                    continue
                q_type = q_item.get('question_type', 'single')
                marks = int(q_item.get('marks', 1))
                explanation = q_item.get('explanation', '').strip()

                question = Question.objects.create(
                    quiz=quiz,
                    prompt=prompt,
                    question_type=q_type,
                    marks=marks,
                    explanation=explanation,
                    order=idx
                )

                choices = q_item.get('choices', [])
                for choice in choices:
                    text = choice.get('text', '').strip()
                    if text:
                        Choice.objects.create(
                            question=question,
                            text=text,
                            is_correct=bool(choice.get('is_correct', False))
                        )

            messages.success(request, "Quiz updated successfully!")
            return redirect('quizzes:setter_dashboard')
    else:
        form = QuizForm(instance=quiz)

        # Prepare JSON format of existing questions
        existing_questions = []
        for q in quiz.questions.prefetch_related('choices').all():
            choices = [{'text': c.text, 'is_correct': c.is_correct} for c in q.choices.all()]
            existing_questions.append({
                'prompt': q.prompt,
                'question_type': q.question_type,
                'marks': q.marks,
                'explanation': q.explanation,
                'choices': choices
            })

    context = {
        'form': form,
        'quiz': quiz,
        'api_categories': get_available_api_categories(),
        'is_edit': True,
        'existing_questions_json': json.dumps(existing_questions)
    }
    return render(request, 'quizzes/setter_quiz_form.html', context)


@approved_setter_required
def setter_quiz_delete(request, slug):
    """Delete a quiz created by the logged in setter."""
    quiz = get_object_or_404(Quiz, slug=slug, creator=request.user)
    if request.method == 'POST':
        title = quiz.title
        quiz.delete()
        messages.success(request, f"Quiz '{title}' was deleted.")
        return redirect('quizzes:setter_dashboard')

    return render(request, 'quizzes/setter_quiz_confirm_delete.html', {'quiz': quiz})


@approved_setter_required
def setter_attendees_view(request, slug):
    """
    Host / Setter Attendee Gradebook:
    Inspect all students who took this quiz, their scores, percentage, pass/fail status,
    completion timestamp, and full answer sheet links.
    """
    quiz = get_object_or_404(
        Quiz.objects.select_related('category'),
        slug=slug,
        creator=request.user
    )

    search_query = request.GET.get('q', '').strip()
    status_filter = request.GET.get('status', '').strip()

    attempts = QuizAttempt.objects.filter(quiz=quiz).select_related('user', 'user__profile').order_by('-completed_at')

    if search_query:
        attempts = attempts.filter(
            Q(user__username__icontains=search_query) |
            Q(user__first_name__icontains=search_query) |
            Q(user__last_name__icontains=search_query) |
            Q(user__email__icontains=search_query)
        )

    if status_filter == 'passed':
        attempts = attempts.filter(passed=True)
    elif status_filter == 'failed':
        attempts = attempts.filter(passed=False)

    # Roster statistics
    total_submissions = attempts.count()
    total_unique_students = attempts.values('user').distinct().count()
    pass_count = attempts.filter(passed=True).count()
    avg_score = attempts.aggregate(avg=Avg('percentage'))['avg']
    avg_score_display = round(avg_score, 1) if avg_score is not None else 0.0

    context = {
        'quiz': quiz,
        'attempts': attempts,
        'total_submissions': total_submissions,
        'total_unique_students': total_unique_students,
        'pass_count': pass_count,
        'avg_score_display': avg_score_display,
        'search_query': search_query,
        'status_filter': status_filter,
    }
    return render(request, 'quizzes/setter_attendees.html', context)


@approved_setter_required
def api_fetch_sample_questions(request):
    """
    AJAX endpoint for the Quiz Setter Creator interface.
    Fetches sample questions from OpenTDB API on the fly.
    """
    amount = int(request.GET.get('amount', 5))
    category_id = request.GET.get('category_id')
    difficulty = request.GET.get('difficulty')

    if category_id and category_id.isdigit():
        category_id = int(category_id)
    else:
        category_id = None

    questions = fetch_questions_from_opentdb(
        amount=amount,
        category_id=category_id,
        difficulty=difficulty
    )

    return JsonResponse({'status': 'success', 'questions': questions})
