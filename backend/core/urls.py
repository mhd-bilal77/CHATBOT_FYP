# core/urls.py
from django.urls import path
from .views import (
    SignupView, LoginView, LogoutView,
    NoteListView, NoteUploadView, NoteDetailView,
    PastPaperListView, PastPaperUploadView, PastPaperDetailView,
    ChatbotView, PaperGenerationView,
)

urlpatterns = [
    # Auth
    path('signup/', SignupView.as_view(), name='signup'),
    path('login/', LoginView.as_view(), name='login'),
    path('logout/', LogoutView.as_view(), name='logout'),

    # Notes
    path('notes/', NoteListView.as_view(), name='note-list'),
    path('notes/upload/', NoteUploadView.as_view(), name='note-upload'),
    path('notes/<uuid:pk>/', NoteDetailView.as_view(), name='note-detail'),

    # Past Papers
    path('past-papers/', PastPaperListView.as_view(), name='pastpaper-list'),
    path('past-papers/upload/', PastPaperUploadView.as_view(), name='pastpaper-upload'),
    path('past-papers/<uuid:pk>/', PastPaperDetailView.as_view(), name='pastpaper-detail'),

    # Chatbot
    path('chatbot/', ChatbotView.as_view(), name='chatbot'),

    # Paper Generation
    path('generate-paper/', PaperGenerationView.as_view(), name='generate-paper'),
]