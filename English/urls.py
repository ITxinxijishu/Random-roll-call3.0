from django.urls import path
from . import views

urlpatterns = [
    path('random_word/', views.english_random_word, name='english_random_word'),
    path('student_roll_call/', views.student_roll_call, name='student_roll_call'),
]