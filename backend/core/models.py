# core/models.py
import uuid
from django.db import models
from django.contrib.auth.models import User

ROLE_CHOICES = (
    ('Student', 'Student'),
    ('Admin', 'Admin'),
)

CLASS_CHOICES = (
    ('9th', '9th'),
    ('10th', '10th'),
)

SUBJECT_CHOICES = (
    ('Physics', 'Physics'),
    ('Chemistry', 'Chemistry'),
    ('Biology', 'Biology'),
    ('Maths', 'Maths'),
    ('Computer', 'Computer'),
    ('English', 'English'),
    ('Urdu', 'Urdu'),
    ('Islamiat', 'Islamiat'),
    ('Pakistan Studies', 'Pakistan Studies'),
)


class Profile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    role = models.CharField(max_length=10, choices=ROLE_CHOICES)
    class_name = models.CharField(
        max_length=20,
        choices=CLASS_CHOICES,
        blank=True,
        null=True
    )

    def __str__(self):
        return f'{self.user.username} Profile'


class Note(models.Model):
    """Stores metadata for uploaded notes. Searchable text chunks live in DocumentChunk."""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    title = models.CharField(max_length=255)
    subject = models.CharField(max_length=50, choices=SUBJECT_CHOICES)
    class_name = models.CharField(max_length=20, choices=CLASS_CHOICES)
    file = models.FileField(upload_to='notes/')
    # Comma-separated chunk IDs (column name kept from the Pinecone version)
    pinecone_vector_ids = models.TextField(blank=True, default='')
    uploaded_by = models.ForeignKey(
        User, on_delete=models.SET_NULL, null=True, related_name='uploaded_notes'
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def get_vector_ids(self):
        if self.pinecone_vector_ids:
            return [v.strip() for v in self.pinecone_vector_ids.split(',') if v.strip()]
        return []

    def set_vector_ids(self, ids: list):
        self.pinecone_vector_ids = ','.join(ids)

    def __str__(self):
        return f'{self.title} ({self.class_name} – {self.subject})'


class PastPaper(models.Model):
    """Stores metadata for uploaded past papers. Searchable text chunks live in DocumentChunk."""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    title = models.CharField(max_length=255)
    subject = models.CharField(max_length=50, choices=SUBJECT_CHOICES)
    class_name = models.CharField(max_length=20, choices=CLASS_CHOICES)
    year = models.CharField(max_length=10)
    exam_type = models.CharField(max_length=50, default='Board')  # Midterm / Final / Board
    file = models.FileField(upload_to='past_papers/')
    # Comma-separated chunk IDs (column name kept from the Pinecone version)
    pinecone_vector_ids = models.TextField(blank=True, default='')
    uploaded_by = models.ForeignKey(
        User, on_delete=models.SET_NULL, null=True, related_name='uploaded_papers'
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def get_vector_ids(self):
        if self.pinecone_vector_ids:
            return [v.strip() for v in self.pinecone_vector_ids.split(',') if v.strip()]
        return []

    def set_vector_ids(self, ids: list):
        self.pinecone_vector_ids = ','.join(ids)

    def __str__(self):
        return f'{self.subject} {self.year} ({self.exam_type})'


class DocumentChunk(models.Model):
    """One searchable piece of an uploaded note or past paper (see services/vector_store.py)."""
    doc_id = models.CharField(max_length=36, db_index=True)   # Note.id or PastPaper.id
    doc_type = models.CharField(max_length=20)                 # 'note' | 'past_paper'
    title = models.CharField(max_length=255, blank=True, default='')
    chunk_index = models.PositiveIntegerField()
    text = models.TextField()
    embedding = models.BinaryField()                           # 384 float32 values

    class Meta:
        ordering = ['doc_id', 'chunk_index']

    def __str__(self):
        return f'{self.title} #{self.chunk_index}'
