from django.db import models
from django.contrib.auth.models import User
from django.db.models.signals import post_save
from django.dispatch import receiver


class UserProfile(models.Model):
    ROLE_CHOICES = [
        ('student', 'Quiz Attender / Student'),
        ('setter', 'Quiz Setter / Host'),
        ('both', 'Both (Setter & Attender)'),
    ]

    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile')
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default='both')
    is_setter_approved = models.BooleanField(
        default=False,
        help_text="Designates whether this quiz setter has been approved by an administrator to create and host quizzes."
    )
    bio = models.TextField(blank=True, default='')
    avatar_color = models.CharField(max_length=20, default='linear-gradient(135deg, #6366f1, #a855f7)')
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        approval_status = "Approved" if self.is_setter_approved else "Pending Approval"
        return f"{self.user.username} ({self.get_role_display()} - {approval_status})"

    @property
    def is_setter(self):
        if self.user.is_superuser or self.user.is_staff:
            return True
        return (self.role in ['setter', 'both']) and self.is_setter_approved

    @property
    def is_pending_setter_approval(self):
        if self.user.is_superuser or self.user.is_staff:
            return False
        return (self.role in ['setter', 'both']) and not self.is_setter_approved

    @property
    def is_student(self):
        return True

    @property
    def total_attempts(self):
        return self.user.quiz_attempts.count()

    @property
    def passed_attempts(self):
        return self.user.quiz_attempts.filter(passed=True).count()

    @property
    def total_quizzes_created(self):
        return self.user.created_quizzes.count()


@receiver(post_save, sender=User)
def create_or_update_user_profile(sender, instance, created, **kwargs):
    if created:
        # Superusers are automatically approved
        is_approved = instance.is_superuser or instance.is_staff
        UserProfile.objects.create(user=instance, is_setter_approved=is_approved)
    else:
        if hasattr(instance, 'profile'):
            if instance.is_superuser or instance.is_staff:
                if not instance.profile.is_setter_approved:
                    instance.profile.is_setter_approved = True
            instance.profile.save()
