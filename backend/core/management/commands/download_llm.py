import time

from django.core.management.base import BaseCommand

from core.services.llm_service import LOCAL_DIR, download_local_model
from core.services.vector_store import EMBED_DIR, download_embedder


class Command(BaseCommand):
    help = ('Download the built-in AI model (Phi-4-mini, about 4.9 GB) and the search model (about 90 MB) '
            'into backend/llm_model/. Needed once; afterwards the app runs offline. Safe to re-run: it resumes.')

    def handle(self, *args, **options):
        self.stdout.write(f'Downloading the search model into {EMBED_DIR} ...')
        download_embedder()
        self.stdout.write(self.style.SUCCESS('Search model is ready.'))

        self.stdout.write(f'Downloading the built-in AI model into {LOCAL_DIR} ...')
        last = [0.0]

        def progress(done, total):
            now = time.time()
            if now - last[0] >= 5 or done == total:
                last[0] = now
                self.stdout.write(f'  {done / 1e9:5.2f} / {total / 1e9:.2f} GB ({100 * done / total:4.1f}%)')
                self.stdout.flush()

        download_local_model(progress)
        self.stdout.write(self.style.SUCCESS('Built-in AI model is ready.'))
