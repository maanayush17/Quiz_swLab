from django.shortcuts import render, redirect
from django.contrib.auth import login, logout, authenticate
from django.contrib.auth.forms import AuthenticationForm
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from .forms import UserRegisterForm, ProfileUpdateForm


def register_view(request):
    if request.user.is_authenticated:
        return redirect('quizzes:home')

    if request.method == 'POST':
        form = UserRegisterForm(request.POST)
        if form.is_valid():
            user = form.save(commit=False)
            user.set_password(form.cleaned_data['password'])
            user.save()
            
            # Update role on profile
            role = form.cleaned_data.get('role', 'both')
            profile = user.profile
            profile.role = role
            profile.save()

            login(request, user)
            if role in ['setter', 'both']:
                messages.success(request, f"Welcome to QuizMaster, {user.username}! Your account is created.")
                messages.info(request, "⏳ Note: Your Quiz Setter application is pending approval by the Admin. You will receive hosting access once approved.")
            else:
                messages.success(request, f"Welcome to QuizMaster, {user.username}! Your account is ready.")
            
            return redirect('quizzes:home')
    else:
        form = UserRegisterForm()

    return render(request, 'accounts/register.html', {'form': form})


def login_view(request):
    if request.user.is_authenticated:
        return redirect('quizzes:home')

    if request.method == 'POST':
        form = AuthenticationForm(request, data=request.POST)
        if form.is_valid():
            user = form.get_user()
            login(request, user)
            messages.success(request, f"Welcome back, {user.username}!")
            next_url = request.GET.get('next')
            if next_url:
                return redirect(next_url)
            return redirect('quizzes:home')
        else:
            messages.error(request, "Invalid username or password.")
    else:
        form = AuthenticationForm()

    return render(request, 'accounts/login.html', {'form': form})


def logout_view(request):
    logout(request)
    messages.info(request, "You have been logged out.")
    return redirect('quizzes:home')


@login_required
def profile_view(request):
    user = request.user
    profile = user.profile
    attempts = user.quiz_attempts.select_related('quiz', 'quiz__category').order_by('-completed_at')
    created_quizzes = user.created_quizzes.select_related('category').prefetch_related('attempts').order_by('-created_at')

    # Compute personal stats
    total_attempts_count = attempts.count()
    passed_count = attempts.filter(passed=True).count()
    avg_score = round(sum(a.percentage for a in attempts) / total_attempts_count, 1) if total_attempts_count > 0 else 0

    if request.method == 'POST':
        form = ProfileUpdateForm(request.POST, instance=profile)
        if form.is_valid():
            form.save()
            user.first_name = request.POST.get('first_name', user.first_name)
            user.last_name = request.POST.get('last_name', user.last_name)
            user.email = request.POST.get('email', user.email)
            user.save()
            messages.success(request, "Profile updated successfully.")
            return redirect('accounts:profile')
    else:
        form = ProfileUpdateForm(instance=profile)

    context = {
        'profile': profile,
        'form': form,
        'attempts': attempts,
        'created_quizzes': created_quizzes,
        'total_attempts_count': total_attempts_count,
        'passed_count': passed_count,
        'avg_score': avg_score,
    }
    return render(request, 'accounts/profile.html', context)
