from pathlib import Path

from django.core.files import File
from django.core.management.base import BaseCommand

from core.models import PastPaper
from core.services.vector_store import index_document

SAMPLES_DIR = Path(__file__).resolve().parents[3] / 'samples'

# The sample content that comes with the project (backend/samples). A fresh install starts with an
# empty database, so this adds it to the app; uploads of your own work the same way.
SAMPLE_PAPERS = [
    {
        'file': 'past_papers/Physics_9_Board_2024_sample.pdf',
        'title': 'Physics Board 2024 (sample)',
        'subject': 'Physics',
        'class_name': '9th',
        'year': '2024',
        'exam_type': 'Board',
    },
]


class Command(BaseCommand):
    help = 'Add the sample past paper(s) that come with the project. Safe to run more than once.'

    def handle(self, *args, **options):
        for sample in SAMPLE_PAPERS:
            title = sample['title']
            if PastPaper.objects.filter(title=title).exists():
                self.stdout.write(f'Sample past paper "{title}" is already in the app.')
                continue
            source = SAMPLES_DIR / sample['file']
            paper = PastPaper(**{k: v for k, v in sample.items() if k != 'file'})
            with source.open('rb') as f:
                paper.file.save(source.name, File(f), save=True)
            try:
                index_document(paper.file.path, str(paper.id), 'past_paper', title)
            except Exception as e:
                self.stdout.write(self.style.WARNING(
                    f'Could not read "{title}" into the knowledge base yet ({e}); '
                    'it will be read on first use.'))
            self.stdout.write(self.style.SUCCESS(f'Added the sample past paper "{title}".'))
