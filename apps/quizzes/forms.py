from django import forms
from .models import Quiz, Question, Choice, Category


class QuizForm(forms.ModelForm):
    class Meta:
        model = Quiz
        fields = [
            'title', 'description', 'category', 'difficulty',
            'is_public', 'time_limit_mins', 'pass_percentage', 'randomize_questions'
        ]
        widgets = {
            'title': forms.TextInput(attrs={'class': 'form-input', 'placeholder': 'e.g. Master Python Programming'}),
            'description': forms.Textarea(attrs={'class': 'form-input', 'rows': 3, 'placeholder': 'Provide a brief summary and instructions...'}),
            'category': forms.Select(attrs={'class': 'form-select'}),
            'difficulty': forms.Select(attrs={'class': 'form-select'}),
            'is_public': forms.CheckboxInput(attrs={'class': 'form-checkbox', 'id': 'id_is_public'}),
            'time_limit_mins': forms.NumberInput(attrs={'class': 'form-input', 'min': 0, 'max': 300}),
            'pass_percentage': forms.NumberInput(attrs={'class': 'form-input', 'min': 1, 'max': 100}),
            'randomize_questions': forms.CheckboxInput(attrs={'class': 'form-checkbox'}),
        }


class QuestionForm(forms.ModelForm):
    class Meta:
        model = Question
        fields = ['prompt', 'question_type', 'marks', 'explanation']
        widgets = {
            'prompt': forms.Textarea(attrs={'class': 'form-input', 'rows': 2, 'placeholder': 'Enter question prompt...'}),
            'question_type': forms.Select(attrs={'class': 'form-select'}),
            'marks': forms.NumberInput(attrs={'class': 'form-input', 'min': 1}),
            'explanation': forms.Textarea(attrs={'class': 'form-input', 'rows': 2, 'placeholder': 'Explain why the correct answer is right...'}),
        }
