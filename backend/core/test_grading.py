from django.test import SimpleTestCase

import json
from pathlib import Path

from core.eval.grading import _numbers, grade

QUESTIONS = json.loads((Path(__file__).parent / 'eval' / 'accuracy_questions.json').read_text('utf-8'))


class QuestionSetTests(SimpleTestCase):
    def test_no_expected_number_is_given_in_its_question(self):
        # grade() ignores numbers repeated from the question, so such an item could never pass
        for item in QUESTIONS:
            if 'expect_number' in item:
                self.assertNotIn(float(item['expect_number']), _numbers(item['question']), item['id'])

    def test_question_ids_are_unique(self):
        ids = [q['id'] for q in QUESTIONS]
        self.assertEqual(len(ids), len(set(ids)))

NUM = {"question": "...", "expect_number": 4, "tolerance": 0.01}
KW = {"question": "...", "expect_any": ["newton"]}


class GradeTests(SimpleTestCase):
    def test_right_final_number_passes(self):
        self.assertTrue(grade("So the acceleration is 4 m/s^2.", NUM))

    def test_wrong_final_number_fails(self):
        self.assertFalse(grade("So the acceleration is 10 m/s^2.", NUM))

    def test_last_number_of_a_worked_line_counts(self):
        self.assertTrue(grade("a = 20 ÷ 5 = 4", NUM))

    def test_last_number_wins_over_earlier_ones(self):
        self.assertFalse(grade("4 options... the answer is 10", NUM))

    def test_thousands_separator_read_as_one_number(self):
        self.assertTrue(grade("It is 1,200 J", {"question": "...", "expect_number": 1200}))

    # The cases below are real Phi-3.5 answers that the first grader marked wrong.
    def test_first_final_answer_wins_over_a_follow_up_question_answer(self):
        answer = ("a = 4 m/s^2\n\nFinal answer: The car's acceleration is 4 m/s^2.\n\n"
                  "Related question: what is its velocity after another 5 s?\n"
                  "v = 20 + 4 * 5 = 40 m/s\n\nFinal answer: the velocity would be 40 m/s.")
        self.assertTrue(grade(answer, NUM))

    def test_only_the_final_answer_line_counts(self):
        item = {"question": "What is 15% of 640?", "expect_number": 96}
        answer = "0.15 × 640 = 96\n\nFinal answer: 15% of 640 is 96.\n\nCan you find 20% of 640?"
        self.assertTrue(grade(answer, item))

    def test_numbers_repeated_from_the_question_are_ignored(self):
        item = {"question": "How many moles are there in 36 g of water (H2O)? Use H = 1 and O = 16.",
                "expect_number": 2}
        self.assertTrue(grade("Final answer: There are 2 moles in 36 g of water (H2O).", item))

    def test_wrong_value_on_the_final_answer_line_still_fails(self):
        item = {"question": "What is 15% of 640?", "expect_number": 96}
        self.assertFalse(grade("Final answer: 15% of 640 is 86.\n\nCheck: 96?", item))

    def test_keyword_match_is_case_insensitive(self):
        self.assertTrue(grade("The SI unit is the Newton (N).", KW))
        self.assertFalse(grade("joule", KW))
