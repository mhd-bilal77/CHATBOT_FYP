# core/serializers.py
from rest_framework import serializers
from .models import Note, PastPaper


class SignupSerializer(serializers.Serializer):
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True)
    firstName = serializers.CharField()
    lastName = serializers.CharField()
    # Sign-up only creates students; admins are made with `python manage.py make_admin <email>`
    role = serializers.ChoiceField(choices=['Student'], error_messages={
        'invalid_choice': 'Only student accounts can be created here. Ask an admin to make you an admin.'})
    class_name = serializers.CharField(required=False, allow_blank=True)


class LoginSerializer(serializers.Serializer):
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True)


# ── Notes ──────────────────────────────────────────────────────────────────────

class NoteSerializer(serializers.ModelSerializer):
    class Meta:
        model = Note
        fields = ['id', 'title', 'subject', 'class_name', 'file', 'created_at', 'updated_at']
        read_only_fields = ['id', 'created_at', 'updated_at']


class NoteUploadSerializer(serializers.Serializer):
    title = serializers.CharField()
    subject = serializers.CharField()
    class_name = serializers.CharField()
    file = serializers.FileField()


# ── Past Papers ────────────────────────────────────────────────────────────────

class PastPaperSerializer(serializers.ModelSerializer):
    class Meta:
        model = PastPaper
        fields = ['id', 'title', 'subject', 'class_name', 'year', 'exam_type',
                  'file', 'created_at', 'updated_at']
        read_only_fields = ['id', 'created_at', 'updated_at']


class PastPaperUploadSerializer(serializers.Serializer):
    title = serializers.CharField()
    subject = serializers.CharField()
    class_name = serializers.CharField()
    year = serializers.CharField()
    exam_type = serializers.CharField(default='Board')
    file = serializers.FileField()


# ── Chatbot ────────────────────────────────────────────────────────────────────

class ChatbotQuerySerializer(serializers.Serializer):
    message = serializers.CharField(required=True)
    mode = serializers.ChoiceField(
        choices=['GENERAL', 'RAG'],
        default='GENERAL'
    )
    # UUIDs of Note records the student selected
    selected_note_ids = serializers.ListField(
        child=serializers.CharField(),
        required=False,
        default=list
    )
    user_class = serializers.CharField(required=False, allow_blank=True)
    stream = serializers.BooleanField(default=False)   # send the answer piece by piece as it is written


class PaperGenerationSerializer(serializers.Serializer):
    past_paper_id = serializers.UUIDField()
    difficulty = serializers.ChoiceField(choices=['easy', 'medium', 'hard'])
    # 5 by default: about 1–2 minutes on a laptop CPU; above ~8 the answer guide can be cut short
    num_questions = serializers.IntegerField(default=5, min_value=1, max_value=30)
    stream = serializers.BooleanField(default=False)   # send the paper piece by piece as it is written