from django.core.management.base import BaseCommand

from core.models import Note, PastPaper
from core.services.vector_store import index_document


class Command(BaseCommand):
    help = 'Rebuild the local knowledge base from every uploaded note and past paper PDF.'

    def handle(self, *args, **options):
        for model, doc_type in ((Note, 'note'), (PastPaper, 'past_paper')):
            for doc in model.objects.all():
                try:
                    count = index_document(doc.file.path, str(doc.id), doc_type, doc.title)
                except Exception as e:
                    self.stdout.write(self.style.ERROR(f'  {doc_type} "{doc.title}": failed ({e})'))
                    continue
                doc.set_vector_ids([f'{doc.id}-chunk-{i}' for i in range(count)])
                doc.save(update_fields=['pinecone_vector_ids'])
                self.stdout.write(f'  {doc_type} "{doc.title}": {count} chunks')
        self.stdout.write(self.style.SUCCESS('Knowledge base rebuilt.'))
