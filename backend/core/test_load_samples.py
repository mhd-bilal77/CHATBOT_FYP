"""A fresh install has an empty database, so the sample past paper that comes with the project is added
by `manage.py load_samples` (run by setup.bat), ready for practice-paper generation."""
import shutil
import tempfile
from io import StringIO
from pathlib import Path
from unittest import mock

from django.core.management import call_command
from django.test import TestCase, override_settings

from core.models import PastPaper

SAMPLE_TITLE = 'Physics Board 2024 (sample)'


class LoadSamplesTests(TestCase):
    def setUp(self):
        self.media = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.media, ignore_errors=True)
        override = override_settings(MEDIA_ROOT=self.media)
        override.enable()
        self.addCleanup(override.disable)

    def run_command(self, index_count=3):
        out = StringIO()
        with mock.patch('core.management.commands.load_samples.index_document',
                        return_value=index_count) as index:
            call_command('load_samples', stdout=out)
        return index, out.getvalue()

    def test_adds_the_sample_physics_paper_with_its_pdf(self):
        index, out = self.run_command()
        paper = PastPaper.objects.get(title=SAMPLE_TITLE)
        self.assertEqual((paper.subject, paper.class_name, paper.year, paper.exam_type),
                         ('Physics', '9th', '2024', 'Board'))
        self.assertTrue(Path(paper.file.path).is_file())
        self.assertTrue(Path(paper.file.path).is_relative_to(self.media))
        self.assertEqual(index.call_args.args[1:], (str(paper.id), 'past_paper', SAMPLE_TITLE))
        self.assertIn(SAMPLE_TITLE, out)

    def test_running_it_again_adds_nothing(self):
        self.run_command()
        index, out = self.run_command()
        self.assertEqual(PastPaper.objects.filter(title=SAMPLE_TITLE).count(), 1)
        index.assert_not_called()
        self.assertIn('already', out)

    def test_paper_is_kept_when_indexing_fails(self):
        # the generator indexes a paper on first use, so a failure here is only a warning
        out = StringIO()
        with mock.patch('core.management.commands.load_samples.index_document',
                        side_effect=RuntimeError('no search model')):
            call_command('load_samples', stdout=out)
        self.assertTrue(PastPaper.objects.filter(title=SAMPLE_TITLE).exists())
        self.assertIn('first use', out.getvalue())
