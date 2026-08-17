import uuid
from django.db import models
from django.contrib.auth.models import User
from django.utils.text import slugify
from django.db.models import Avg, Count


class Category(models.Model):
    name = models.CharField(max_length=100, unique=True)
    slug = models.SlugField(max_length=120, unique=True, blank=True)
    icon = models.CharField(max_length=50, default='brain', help_text="Lucide/SVG icon identifier")
    color = models.CharField(max_length=30, default='#6366f1', help_text="Hex color code for badge")
    description = models.TextField(blank=True, default='')

    class Meta:
        verbose_name_plural = 'Categories'
        ordering = ['name']

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)

    def __str__(self):
        return self.name


class Quiz(models.Model):
    DIFFICULTY_CHOICES = [
        ('easy', 'Easy'),
        ('medium', 'Medium'),
        ('hard', 'Hard'),
    ]

    creator = models.ForeignKey(User, on_delete=models.CASCADE, related_name='created_quizzes')
    title = models.CharField(max_length=255)
    slug = models.SlugField(max_length=255, blank=True)
    description = models.TextField(blank=True, default='')
    category = models.ForeignKey(Category, on_delete=models.SET_NULL, null=True, blank=True, related_name='quizzes')
    difficulty = models.CharField(max_length=10, choices=DIFFICULTY_CHOICES, default='medium')
    
    # Public vs Private settings
    is_public = models.BooleanField(
        default=True,
        help_text="Public quizzes appear on the Explore page. Private quizzes are accessible only via secret share link."
    )
    access_code = models.UUIDField(
        default=uuid.uuid4,
        unique=True,
        editable=False,
        help_text="Unique secret token for private link sharing"
    )
    
    time_limit_mins = models.PositiveIntegerField(
        default=10,
        help_text="Quiz time limit in minutes. 0 indicates no time limit."
    )
    pass_percentage = models.PositiveIntegerField(
        default=60,
        help_text="Minimum score percentage required to pass"
    )
    randomize_questions = models.BooleanField(default=False)
    is_published = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name_plural = 'Quizzes'
        ordering = ['-created_at']

    def save(self, *args, **kwargs):
        if not self.slug:
            base_slug = slugify(self.title) or "quiz"
            unique_slug = base_slug
            num = 1
            while Quiz.objects.filter(slug=unique_slug).exclude(pk=self.pk).exists():
                unique_slug = f"{base_slug}-{num}"
                num += 1
            self.slug = unique_slug
        super().save(*args, **kwargs)

    def __str__(self):
        return self.title

    @property
    def total_questions(self):
        return self.questions.count()

    @property
    def total_marks(self):
        return sum(q.marks for q in self.questions.all()) or 0

    @property
    def total_attempts(self):
        return self.attempts.count()

    @property
    def total_attendees(self):
        return self.attempts.values('user').distinct().count()

    @property
    def average_score(self):
        res = self.attempts.aggregate(avg=Avg('percentage'))['avg']
        return round(res, 1) if res is not None else 0.0

    @property
    def pass_rate(self):
        total = self.attempts.count()
        if not total:
            return 0.0
        passed = self.attempts.filter(passed=True).count()
        return round((passed / total) * 100, 1)


class Question(models.Model):
    QUESTION_TYPES = [
        ('single', 'Single Choice'),
        ('multiple', 'Multiple Choice (Select All That Apply)'),
        ('boolean', 'True / False'),
    ]

    quiz = models.ForeignKey(Quiz, on_delete=models.CASCADE, related_name='questions')
    prompt = models.TextField(help_text="Question text or statement")
    question_type = models.CharField(max_length=15, choices=QUESTION_TYPES, default='single')
    marks = models.PositiveIntegerField(default=1, help_text="Marks / points awarded for this question")
    explanation = models.TextField(blank=True, default='', help_text="Explanation displayed during result review")
    order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ['order', 'id']

    def __str__(self):
        return f"{self.quiz.title} - Q{self.order + 1}: {self.prompt[:40]}"

    @property
    def correct_choices(self):
        return self.choices.filter(is_correct=True)


class Choice(models.Model):
    question = models.ForeignKey(Question, on_delete=models.CASCADE, related_name='choices')
    text = models.CharField(max_length=500)
    is_correct = models.BooleanField(default=False)

    class Meta:
        ordering = ['id']

    def __str__(self):
        return f"{self.text} ({'✓' if self.is_correct else '✗'})"


class QuizAttempt(models.Model):
    quiz = models.ForeignKey(Quiz, on_delete=models.CASCADE, related_name='attempts')
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='quiz_attempts')
    score = models.DecimalField(max_digits=6, decimal_places=2, default=0.0)
    total_marks = models.DecimalField(max_digits=6, decimal_places=2, default=0.0)
    percentage = models.FloatField(default=0.0)
    passed = models.BooleanField(default=False)
    time_taken_seconds = models.PositiveIntegerField(default=0)
    completed_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-completed_at']

    def __str__(self):
        return f"{self.user.username} - {self.quiz.title} ({self.score}/{self.total_marks})"

    @property
    def formatted_time_taken(self):
        mins = self.time_taken_seconds // 60
        secs = self.time_taken_seconds % 60
        if mins > 0:
            return f"{mins}m {secs}s"
        return f"{secs}s"

    @property
    def correct_answers_count(self):
        return self.answers.filter(is_correct=True).count()

    @property
    def total_answers_count(self):
        return self.answers.count()


class UserAnswer(models.Model):
    attempt = models.ForeignKey(QuizAttempt, on_delete=models.CASCADE, related_name='answers')
    question = models.ForeignKey(Question, on_delete=models.CASCADE)
    selected_choices = models.ManyToManyField(Choice, blank=True)
    marks_obtained = models.DecimalField(max_digits=6, decimal_places=2, default=0.0)
    is_correct = models.BooleanField(default=False)

    def __str__(self):
        return f"Answer for Q{self.question.id} in Attempt {self.attempt.id}"
