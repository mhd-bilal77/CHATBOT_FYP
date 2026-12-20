"""Speed-ups (2026-12-20): a chatbot answer took ~50 s and a 10-question paper ~4 min, all shown at
once at the end. Now the answer is sent piece by piece as the model writes it (stream: true), questions
with nothing to calculate skip the ~200-token calculator text (~8 s of reading), and papers default
to 5 questions."""
import json
from types import SimpleNamespace
from unittest import mock

from django.test import SimpleTestCase
from rest_framework.test import APITestCase

from core.serializers import PaperGenerationSerializer
from core.services import llm_service
from core.services.llm_service import LLMUnavailable
from core.views import needs_calculator


def events(response):
    """The NDJSON lines of a streamed response, parsed."""
    body = b''.join(response.streaming_content).decode()
    return [json.loads(line) for line in body.splitlines() if line.strip()]


def fake_generate(pieces, final):
    def run(messages, temperature=0.7, max_tokens=2048, calculator=True, on_text=None):
        for p in pieces:
            if on_text:
                on_text(p)
        return final
    return run


class NeedsCalculatorTests(SimpleTestCase):
    def test_concept_questions_skip_the_calculator(self):
        self.assertFalse(needs_calculator("What is Newton's third law?"))
        self.assertFalse(needs_calculator('Explain photosynthesis'))

    def test_questions_with_numbers_use_it(self):
        self.assertTrue(needs_calculator('A 2 kg ball moves at 3 m/s. Find its kinetic energy.'))

    def test_calculation_words_without_digits_use_it(self):
        self.assertTrue(needs_calculator('Calculate the speed of the car in my notes'))
        self.assertTrue(needs_calculator('How much work is done lifting it?'))
        self.assertTrue(needs_calculator('Solve question three'))


class ChatCalculatorChoiceTests(APITestCase):
    def ask(self, message):
        with mock.patch('core.views.generate', return_value='ok') as gen:
            res = self.client.post('/api/chatbot/', {'message': message, 'mode': 'GENERAL'}, format='json')
        self.assertEqual(res.status_code, 200)
        return gen.call_args.kwargs

    def test_concept_question_is_asked_without_calculator_text(self):
        self.assertFalse(self.ask("What is Newton's third law?")['calculator'])

    def test_numeric_question_keeps_the_calculator(self):
        self.assertTrue(self.ask('Find the force on a 2 kg mass accelerating at 3 m/s^2')['calculator'])

    def system_prompt(self, message):
        with mock.patch('core.views.generate', return_value='ok') as gen:
            self.client.post('/api/chatbot/', {'message': message, 'mode': 'GENERAL'}, format='json')
        return gen.call_args.args[0][0]['content']

    def test_concept_question_is_not_told_to_write_a_formula(self):
        # Website test 2026-12-20: told to "write the formula ... then calculate" for every question,
        # the model answered "What is inertia?" with a made-up formula, I = mv (that is momentum)
        p = self.system_prompt('What is inertia?')
        self.assertNotIn('write the formula', p)
        self.assertIn('never invent', p)

    def test_calculation_question_is_still_worked_step_by_step(self):
        p = self.system_prompt('Find the force on a 2 kg mass accelerating at 3 m/s^2')
        self.assertIn('write the formula', p)


class StreamedChatTests(APITestCase):
    def post(self, **extra):
        return self.client.post('/api/chatbot/', {'message': 'What is inertia?', 'mode': 'GENERAL', **extra},
                                format='json')

    def test_pieces_arrive_then_the_finished_answer(self):
        with mock.patch('core.views.generate', fake_generate(['Inertia ', 'is ...'], 'Inertia is resistance.')):
            res = self.post(stream=True)
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res['Content-Type'], 'application/x-ndjson')
        got = events(res)
        self.assertEqual(got[:2], [{'delta': 'Inertia '}, {'delta': 'is ...'}])
        self.assertEqual(got[-1], {'done': True, 'response': 'Inertia is resistance.', 'mode': 'GENERAL'})

    def test_a_failure_is_sent_as_an_error_line(self):
        def broken(*a, **k):
            raise LLMUnavailable('The built-in AI model could not run: boom')
        with mock.patch('core.views.generate', broken):
            got = events(self.post(stream=True))
        self.assertEqual(got[-1], {'error': 'The built-in AI model could not run: boom'})

    def test_without_stream_the_reply_is_unchanged(self):
        with mock.patch('core.views.generate', return_value='Whole answer'):
            res = self.post()
        self.assertEqual(res.data, {'response': 'Whole answer', 'mode': 'GENERAL'})


class StreamedPaperTests(APITestCase):
    def test_paper_pieces_then_the_trimmed_paper_and_its_info(self):
        paper = SimpleNamespace(subject='Physics', class_name='9th', year='2024', exam_type='Board', file=None)
        final = '1. Q one\n\nAnswer Guidelines:\n1. A one\n2. Extra unrequested question'
        with mock.patch('core.views.PastPaper.objects.get', return_value=paper), \
                mock.patch('core.views.document_chunks', return_value=['Forces and motion']), \
                mock.patch('core.views.generate', fake_generate(['1. Q', ' one'], final)):
            res = self.client.post('/api/generate-paper/', {
                'past_paper_id': '6f1c1a7e-2b1e-4c55-9d0a-0f1e2d3c4b5a', 'difficulty': 'easy',
                'num_questions': 1, 'stream': True}, format='json')
        got = events(res)
        self.assertEqual(got[0], {'delta': '1. Q'})
        done = got[-1]
        self.assertTrue(done['done'])
        self.assertEqual(done['generated_paper'], '1. Q one\n\nAnswer Guidelines:\n1. A one')
        self.assertEqual(done['paper_info']['num_questions'], 1)


class PaperDefaultsTests(SimpleTestCase):
    def test_papers_default_to_five_questions(self):
        s = PaperGenerationSerializer(data={'past_paper_id': '6f1c1a7e-2b1e-4c55-9d0a-0f1e2d3c4b5a',
                                            'difficulty': 'easy'})
        self.assertTrue(s.is_valid(), s.errors)
        self.assertEqual(s.validated_data['num_questions'], 5)


LOOP = 'multiplied by the respective masses and the distance to the center '


class RepetitionLoopTests(SimpleTestCase):
    """Website test 2026-12-20: a 5-question paper's last answer repeated one phrase until the length
    limit (about a minute of wasted writing, and an unreadable answer)."""

    def run_pieces(self, pieces):
        calls = []
        it = iter(pieces)

        def nxt():
            calls.append(1)
            return next(it, None)
        return llm_service.run_with_calculator(nxt, lambda s: None), len(calls)

    def test_a_repeating_phrase_stops_the_model_and_is_cut_to_one_copy(self):
        start = 'The length would be the sum of the distances '
        raw, calls = self.run_pieces([start] + [w + ' ' for w in LOOP.split()] * 40)
        self.assertLess(calls, 60)                      # stopped soon after the third repeat
        self.assertEqual(raw.count('respective masses'), 1)
        self.assertTrue(raw.startswith(start))

    def test_ordinary_answers_are_not_cut(self):
        text = ('1. [MCQ] (A) 5 m/s^2 (B) 10 m/s^2\n2. [MCQ] (A) 5 N (B) 10 N\n'
                'Answer Guidelines:\n1. B\n2. A\nThe the the cat.\n')
        raw, _ = self.run_pieces(list(text))
        self.assertEqual(raw, text)

    def test_rows_of_blanks_are_not_a_loop(self):
        text = '1. [Short Answer] The unit of force is ' + '_' * 120 + ' and of work is ' + '_' * 90 + '.'
        raw, _ = self.run_pieces(list(text))
        self.assertEqual(raw, text)


class NumberedQuestionsPromptTests(SimpleTestCase):
    def test_questions_and_answers_must_be_numbered(self):
        from core.views import paper_prompt_rules
        rules = paper_prompt_rules(5)
        self.assertIn('1. [MCQ]', rules)
        self.assertIn('same numbers', rules)


class GenerateForwardsPiecesTests(SimpleTestCase):
    def test_on_text_reaches_the_model_runner_and_the_answer_is_still_finished(self):
        seen = []

        def runner(messages, temperature, max_tokens, calculator, on_text=None):
            on_text('a = <<20/5>>')
            on_text(' = 4')
            return 'a = <<20/5>> = 4 m/s^2'

        with mock.patch.object(llm_service, '_run_local', runner):
            out = llm_service.generate([{'role': 'user', 'content': 'q'}], on_text=seen.append)
        self.assertEqual(seen, ['a = <<20/5>>', ' = 4'])
        self.assertNotIn('<<', out)
