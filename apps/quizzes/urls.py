from django.urls import path
from . import views

app_name = 'quizzes'

urlpatterns = [
    # Attender / Public Endpoints
    path('', views.home_view, name='home'),
    path('quiz/join/', views.join_private_view, name='join_private'),
    path('quiz/join/<uuid:access_code>/', views.join_private_view, name='join_private_link'),
    path('quiz/<slug:slug>/', views.quiz_detail_view, name='quiz_detail'),
    path('quiz/<slug:slug>/take/', views.quiz_take_view, name='quiz_take'),
    path('quiz/<slug:slug>/submit/', views.quiz_submit_view, name='quiz_submit'),
    path('attempt/<int:attempt_id>/result/', views.quiz_result_view, name='quiz_result'),

    # Setter / Creator Studio Endpoints
    path('studio/dashboard/', views.setter_dashboard, name='setter_dashboard'),
    path('studio/quiz/create/', views.setter_quiz_create, name='setter_quiz_create'),
    path('studio/quiz/<slug:slug>/edit/', views.setter_quiz_edit, name='setter_quiz_edit'),
    path('studio/quiz/<slug:slug>/delete/', views.setter_quiz_delete, name='setter_quiz_delete'),
    path('studio/quiz/<slug:slug>/attendees/', views.setter_attendees_view, name='setter_attendees'),

    # API Endpoints
    path('api/fetch-sample-questions/', views.api_fetch_sample_questions, name='api_fetch_sample_questions'),
]
