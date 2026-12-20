# core/views.py
import os
import logging
import re
from django.contrib.auth import authenticate
from django.contrib.auth.models import User
from rest_framework import status
from rest_framework.authtoken.models import Token
from rest_framework.parsers import MultiPartParser, FormParser, JSONParser
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Profile, Note, PastPaper, DocumentChunk
from .permissions import IsAdminRole
from .serializers import (
    SignupSerializer, LoginSerializer,
    NoteSerializer, NoteUploadSerializer,
    PastPaperSerializer, PastPaperUploadSerializer,
    ChatbotQuerySerializer, PaperGenerationSerializer,
)
from .services.vector_store import index_document, search, document_chunks, delete_document
from .services.llm_service import generate, LLMUnavailable

logger = logging.getLogger(__name__)


def _index(doc, doc_type):
    """Read the document's PDF into the local knowledge base. Returns a warning message
    for the admin when the PDF couldn't be made searchable, else None."""
    try:
        count = index_document(doc.file.path, str(doc.id), doc_type, doc.title)
    except Exception as e:
        logger.exception(f"Indexing failed for {doc_type} {doc.id}")
        return f'File saved, but it could not be made searchable: {e}'
    doc.set_vector_ids([f'{doc.id}-chunk-{i}' for i in range(count)])
    doc.save(update_fields=['pinecone_vector_ids'])
    if count == 0:
        return ('File saved, but no text could be read from this PDF (is it scanned images?). '
                'The chatbot and paper generator cannot use it.')
    return None


def _with_warning(data, warning):
    if warning:
        data = {**data, 'warning': warning}
    return data


# ── Auth ───────────────────────────────────────────────────────────────────────

class SignupView(APIView):
    def post(self, request):
        serializer = SignupSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        data = serializer.validated_data
        try:
            user = User.objects.create_user(
                username=data['email'],
                email=data['email'],
                first_name=data['firstName'],
                last_name=data['lastName'],
                password=data['password'],
            )
            Profile.objects.create(
                user=user,
                role=data['role'],
                class_name=data.get('class_name', ''),
            )
            return Response({'message': 'User registered successfully'}, status=status.HTTP_201_CREATED)
        except Exception as e:
            return Response({'error': str(e)}, status=status.HTTP_400_BAD_REQUEST)


class LoginView(APIView):
    def post(self, request):
        serializer = LoginSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        data = serializer.validated_data
        user = authenticate(request, username=data['email'], password=data['password'])
        if user is None:
            return Response({'error': 'Invalid credentials'}, status=status.HTTP_401_UNAUTHORIZED)

        profile = Profile.objects.get(user=user)
        token, _ = Token.objects.get_or_create(user=user)
        return Response({
            'message': 'Login successful',
            'token': token.key,
            'role': profile.role,
            'user_id': user.id,
            'class_name': profile.class_name or '',
            'name': user.get_full_name() or user.email,
            'email': user.email,
        })


class LogoutView(APIView):
    """Ends the login: the token stops working (a new one is made at the next login)."""

    def post(self, request):
        if request.auth is not None:
            request.auth.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


# ── Notes (Admin upload + Student list) ───────────────────────────────────────

class NoteListView(APIView):
    """GET  /api/notes/       – list notes (optionally filter by class/subject)
       POST /api/notes/upload/ – admin uploads a note PDF"""

    def get(self, request):
        qs = Note.objects.all()
        class_name = request.query_params.get('class_name')
        subject = request.query_params.get('subject')
        if class_name:
            qs = qs.filter(class_name=class_name)
        if subject:
            qs = qs.filter(subject=subject)
        return Response(NoteSerializer(qs, many=True, context={'request': request}).data)


class NoteUploadView(APIView):
    parser_classes = [MultiPartParser, FormParser]
    permission_classes = [IsAdminRole]

    def post(self, request):
        serializer = NoteUploadSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        data = serializer.validated_data
        note = Note(
            title=data['title'],
            subject=data['subject'],
            class_name=data['class_name'],
            file=data['file'],
            uploaded_by=request.user if request.user.is_authenticated else None,
        )
        note.save()
        warning = _index(note, 'note')
        return Response(_with_warning(NoteSerializer(note, context={'request': request}).data, warning),
                        status=status.HTTP_201_CREATED)


class NoteDetailView(APIView):
    parser_classes = [MultiPartParser, FormParser, JSONParser]
    permission_classes = [IsAdminRole]

    def _get_note(self, pk):
        try:
            return Note.objects.get(pk=pk)
        except Note.DoesNotExist:
            return None

    def put(self, request, pk):
        note = self._get_note(pk)
        if not note:
            return Response({'error': 'Not found'}, status=status.HTTP_404_NOT_FOUND)

        # If a new file is uploaded, re-embed
        new_file = request.FILES.get('file')
        note.title = request.data.get('title', note.title)
        note.subject = request.data.get('subject', note.subject)
        note.class_name = request.data.get('class_name', note.class_name)

        warning = None
        if new_file:
            note.file = new_file
        note.save()
        if new_file:
            warning = _index(note, 'note')
        return Response(_with_warning(NoteSerializer(note, context={'request': request}).data, warning))

    def delete(self, request, pk):
        note = self._get_note(pk)
        if not note:
            return Response({'error': 'Not found'}, status=status.HTTP_404_NOT_FOUND)

        delete_document(note.id)
        note.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


# ── Past Papers ────────────────────────────────────────────────────────────────

class PastPaperListView(APIView):
    def get(self, request):
        qs = PastPaper.objects.all()
        class_name = request.query_params.get('class_name')
        subject = request.query_params.get('subject')
        year = request.query_params.get('year')
        if class_name:
            qs = qs.filter(class_name=class_name)
        if subject:
            qs = qs.filter(subject=subject)
        if year:
            qs = qs.filter(year=year)
        return Response(PastPaperSerializer(qs, many=True, context={'request': request}).data)


class PastPaperUploadView(APIView):
    parser_classes = [MultiPartParser, FormParser]
    permission_classes = [IsAdminRole]

    def post(self, request):
        serializer = PastPaperUploadSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        data = serializer.validated_data
        paper = PastPaper(
            title=data['title'],
            subject=data['subject'],
            class_name=data['class_name'],
            year=data['year'],
            exam_type=data['exam_type'],
            file=data['file'],
            uploaded_by=request.user if request.user.is_authenticated else None,
        )
        paper.save()
        warning = _index(paper, 'past_paper')
        return Response(_with_warning(PastPaperSerializer(paper, context={'request': request}).data, warning),
                        status=status.HTTP_201_CREATED)


class PastPaperDetailView(APIView):
    parser_classes = [MultiPartParser, FormParser, JSONParser]
    permission_classes = [IsAdminRole]

    def _get_paper(self, pk):
        try:
            return PastPaper.objects.get(pk=pk)
        except PastPaper.DoesNotExist:
            return None

    def put(self, request, pk):
        paper = self._get_paper(pk)
        if not paper:
            return Response({'error': 'Not found'}, status=status.HTTP_404_NOT_FOUND)

        new_file = request.FILES.get('file')
        paper.title = request.data.get('title', paper.title)
        paper.subject = request.data.get('subject', paper.subject)
        paper.class_name = request.data.get('class_name', paper.class_name)
        paper.year = request.data.get('year', paper.year)
        paper.exam_type = request.data.get('exam_type', paper.exam_type)

        warning = None
        if new_file:
            paper.file = new_file
        paper.save()
        if new_file:
            warning = _index(paper, 'past_paper')
        return Response(_with_warning(PastPaperSerializer(paper, context={'request': request}).data, warning))

    def delete(self, request, pk):
        paper = self._get_paper(pk)
        if not paper:
            return Response({'error': 'Not found'}, status=status.HTTP_404_NOT_FOUND)

        delete_document(paper.id)
        paper.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


# ── Chatbot ────────────────────────────────────────────────────────────────────

class ChatbotView(APIView):
    def post(self, request):
        serializer = ChatbotQuerySerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        data = serializer.validated_data
        message = data['message']
        mode = data['mode']
        selected_note_ids = data.get('selected_note_ids', [])

        user_class = data.get('user_class', '')
        if not user_class and request.user.is_authenticated:
            try:
                user_class = Profile.objects.get(user=request.user).class_name or ''
            except Profile.DoesNotExist:
                pass

        context_text = ''

        if mode == 'RAG' and selected_note_ids:
            # Retrieve only from the selected notes
            try:
                # Notes uploaded before the local knowledge base existed: index them now
                indexed = set(DocumentChunk.objects.filter(doc_id__in=selected_note_ids)
                              .values_list('doc_id', flat=True))
                for note in Note.objects.filter(pk__in=[i for i in selected_note_ids if i not in indexed]):
                    _index(note, 'note')
                results = search(message, doc_ids=selected_note_ids, top_k=5)
                context_text = '\n\n'.join(f"[{r['title']}] {r['text']}" for r in results)
            except Exception as e:
                logger.exception(f"Note search failed: {e}")
                context_text = ''

        system_prompt = _build_system_prompt(mode, user_class, context_text)

        try:
            bot_response = generate(
                [
                    {'role': 'system', 'content': system_prompt},
                    {'role': 'user', 'content': message},
                ],
                temperature=0.2,
                max_tokens=CHAT_TOKEN_BUDGET,
            )
            return Response({'response': bot_response, 'mode': mode})
        except LLMUnavailable as e:
            return Response({'error': str(e)}, status=status.HTTP_503_SERVICE_UNAVAILABLE)
        except Exception as e:
            return Response(
                {'error': f'Chatbot error: {str(e)}'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )


CHAT_TOKEN_BUDGET = 700

_ANSWER_STYLE = """Work step by step: write the formula, put in the values with their units, then calculate.
Check that your final answer makes sense (size and units) before giving it.
Write plain text only: no LaTeX, no Markdown tables; use symbols like ×, ÷, ^ and units such as m/s^2."""


def _build_system_prompt(mode: str, user_class: str, context_text: str) -> str:
    base = "You are a careful teacher helping a school student with their coursework."
    if user_class:
        base += f" The student is in class {user_class}."

    if mode == 'GENERAL':
        return base + f"""

Answer accurately, in simple language suited to the student. Break problems into numbered steps.
{_ANSWER_STYLE}
If you are not sure of a fact, say "I'm not sure" rather than guess.
End with one short question to encourage further learning, and do not answer it yourself.
"""

    if mode == 'RAG':
        ctx = context_text if context_text else "No reference context was retrieved."
        return base + f"""

Answer ONLY from the following reference material taken from the student's selected notes.
Do not use outside knowledge.

--- REFERENCE CONTEXT ---
{ctx}
--- END CONTEXT ---

If the notes above do not contain the answer, say clearly that the notes don't cover it.
Quote or point to the relevant part of the notes when answering.
{_ANSWER_STYLE}
"""

    return base


def paper_token_budget(num_questions: int) -> int:
    """New tokens allowed for a practice paper: enough for the questions and worked answers,
    capped so the built-in model finishes in a few minutes on a laptop CPU."""
    return min(300 + 110 * num_questions, 1400)


def paper_prompt_rules(num_questions: int) -> str:
    return f"""Important rules:
- Write exactly {num_questions} questions, then the Answer Guidelines with one answer for each of them, then stop: write nothing after the last answer
- Do not write answers or working under the questions: answers go only in the Answer Guidelines
- Questions must be about the same topics/concepts as the past paper
- Do NOT copy questions verbatim from the past paper
- Vary question types: MCQ, short answer, and long answer
- Label each question type: [MCQ] / [Short Answer] / [Long Answer]
- In the Answer Guidelines, show the working of every numerical answer using the calculator
- For each MCQ, the answer letter must be the option that matches the calculated value
- Write plain text only: no LaTeX, no Markdown tables
"""


_ANSWER_KEY = re.compile(r'^\W*answer guidelines\W*$', re.I | re.M)
# a whole line under a question that starts "Working:", "Answer:", "Solution:" or "Correct answer:"
_ANSWER_UNDER_QUESTION = re.compile(r'^[ \t]*(?:working|answer|solution|correct answer)[ \t]*:.*\n?',
                                    re.I | re.M)
# what ends the last answer: a separator line, a numbered item, a [Type] question, or a new key
_AFTER_LAST_ANSWER = re.compile(r'^\s*(?:[-*_]{3,}\s*$|(?:Q\s*)?\d+\s*[.)]|\[|\W*answer guidelines)',
                                re.I | re.M)


def trim_paper(text: str, num_questions: int) -> str:
    """Cut anything the model wrote after the answer to the last question (in testing Phi-4
    sometimes went on to a second, unrequested batch of questions)."""
    key = _ANSWER_KEY.search(text)
    if key:   # answers written under the questions would give them away before the key
        questions = _ANSWER_UNDER_QUESTION.sub('', text[:key.start()])
        text = questions + text[key.start():]
        key = _ANSWER_KEY.search(text)
    last = key and re.search(rf'^\s*(?:Q\s*)?{num_questions}\s*[.)]', text[key.end():], re.M)
    if not last:
        return text.strip()
    start = key.end() + last.end()
    stop = _AFTER_LAST_ANSWER.search(text, start)
    return text[:stop.start() if stop else len(text)].rstrip()


# ── Paper Generation ───────────────────────────────────────────────────────────

DIFFICULTY_INSTRUCTIONS = {
    'easy': (
        "Generate EASY questions: recall-level, definition-based, fill-in-the-blank, "
        "or simple one-step calculations. Suitable for students who are just learning the topic."
    ),
    'medium': (
        "Generate MEDIUM difficulty questions: short-answer explanations, two-step problems, "
        "compare-and-contrast. Suitable for students who have studied the topic."
    ),
    'hard': (
        "Generate HARD questions: multi-step problems, application of concepts to new scenarios, "
        "essay-style analysis. Suitable for exam preparation."
    ),
}


class PaperGenerationView(APIView):
    def post(self, request):
        serializer = PaperGenerationSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        data = serializer.validated_data
        past_paper_id = str(data['past_paper_id'])
        difficulty = data['difficulty']
        num_questions = data['num_questions']

        # Fetch PastPaper record
        try:
            paper = PastPaper.objects.get(pk=past_paper_id)
        except PastPaper.DoesNotExist:
            return Response({'error': 'Past paper not found'}, status=status.HTTP_404_NOT_FOUND)

        # The paper's own text, in reading order (enough to show its topics; the built-in
        # model runs on the CPU, so the prompt is kept to a few pages)
        context_text = '\n\n'.join(document_chunks(past_paper_id, limit=8))
        if not context_text and paper.file:
            # Uploaded before the local knowledge base existed: index it now
            _index(paper, 'past_paper')
            context_text = '\n\n'.join(document_chunks(past_paper_id, limit=8))

        if not context_text:
            return Response(
                {'error': 'Could not retrieve content from the past paper. '
                          'Ensure the paper was uploaded and embedded successfully.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        difficulty_instruction = DIFFICULTY_INSTRUCTIONS.get(difficulty, DIFFICULTY_INSTRUCTIONS['medium'])

        prompt = f"""You are a {paper.subject} exam paper setter for class {paper.class_name} students.

Below is extracted content from a past exam paper ({paper.year} {paper.exam_type}):

--- PAST PAPER CONTENT ---
{context_text}
--- END CONTENT ---

Based on the TOPICS and CONCEPTS found in the above content (NOT by copying the exact questions),
generate {num_questions} NEW practice questions.

{difficulty_instruction}

Format the output as a numbered list. Each question should be on its own line.
After the questions, add a section "Answer Guidelines:" with brief model answers.

{paper_prompt_rules(num_questions)}"""

        try:
            generated_paper = generate(
                [
                    {'role': 'system', 'content': 'You are a careful, accurate exam paper setter.'},
                    {'role': 'user', 'content': prompt},
                ],
                temperature=0.4,
                max_tokens=paper_token_budget(num_questions),
            )
            return Response({
                'generated_paper': trim_paper(generated_paper, num_questions),
                'paper_info': {
                    'subject': paper.subject,
                    'class_name': paper.class_name,
                    'year': paper.year,
                    'exam_type': paper.exam_type,
                    'difficulty': difficulty,
                    'num_questions': num_questions,
                },
            })
        except LLMUnavailable as e:
            return Response({'error': str(e)}, status=status.HTTP_503_SERVICE_UNAVAILABLE)
        except Exception as e:
            return Response(
                {'error': f'Paper generation failed: {str(e)}'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )