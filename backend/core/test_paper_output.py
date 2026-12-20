"""The website test (2026-12-20) found Phi-4 writing a second, unrequested batch of questions after
the answer key of a 5-question paper. The paper is cut after the answer to the last question."""
from django.test import SimpleTestCase

from core.views import paper_prompt_rules, trim_paper

QUESTIONS = """1. [MCQ] The SI unit of force is:
   (a) Joule
   (b) Newton

2. [Short Answer] Define momentum.

"""

PAPER = QUESTIONS + """Answer Guidelines:
1. (b) Newton is the SI unit of force.
2. Momentum is mass times velocity.
   p = 2 × 3 = 6 kg m/s"""


class TrimPaperTests(SimpleTestCase):
    def test_extra_batch_after_the_answer_key_is_cut(self):
        extra = ("\n\n---\n\n2. [Short Answer] State the law of conservation of momentum.\n\n"
                 "Answer Guidelines:\nThe total momentum stays the same.")
        self.assertEqual(trim_paper(PAPER + extra, 2), PAPER)

    def test_a_new_question_straight_after_the_last_answer_is_cut(self):
        self.assertEqual(trim_paper(PAPER + "\n3. [MCQ] Which is a vector?\n   (a) mass", 2), PAPER)
        self.assertEqual(trim_paper(PAPER + "\n\n[Long Answer] Explain friction.", 2), PAPER)

    def test_the_last_answer_keeps_all_its_lines(self):
        self.assertEqual(trim_paper(PAPER + "\n   This makes sense.\n", 2), PAPER + "\n   This makes sense.")

    def test_complete_papers_are_unchanged(self):
        self.assertEqual(trim_paper(PAPER, 2), PAPER)
        self.assertEqual(trim_paper("**Answer Guidelines:**".join(PAPER.split("Answer Guidelines:")), 2),
                         "**Answer Guidelines:**".join(PAPER.split("Answer Guidelines:")))

    def test_papers_without_a_full_answer_key_are_unchanged(self):
        self.assertEqual(trim_paper(QUESTIONS, 2), QUESTIONS.strip())
        short = QUESTIONS + "Answer Guidelines:\n1. (b) Newton."
        self.assertEqual(trim_paper(short, 2), short)


class AnswersUnderQuestionsTests(SimpleTestCase):
    """Website test 2: Phi-4 wrote 'Working: ...' (the answer) under short-answer questions,
    where students read it before the answer key. Those lines are removed from the questions."""

    def test_working_and_answer_lines_under_questions_are_removed(self):
        leaky = ("1. [Short Answer] Explain Newton's first law.\n"
                 "   Working: An object stays at rest unless a force acts.\n\n"
                 "2. [MCQ] Unit of force?\n   (a) J\n   (b) N\n   Answer: (b) Newton.\n\n"
                 "Answer Guidelines:\n1. Working: inertia.\n2. Answer: (b)")
        self.assertEqual(trim_paper(leaky, 2),
                         "1. [Short Answer] Explain Newton's first law.\n\n"
                         "2. [MCQ] Unit of force?\n   (a) J\n   (b) N\n\n"
                         "Answer Guidelines:\n1. Working: inertia.\n2. Answer: (b)")

    def test_question_text_that_mentions_answer_is_kept(self):
        text = "1. [Short Answer] Answer the following: what is inertia?\n\nAnswer Guidelines:\n1. Inertia."
        self.assertEqual(trim_paper(text, 1), text)


class PaperPromptTests(SimpleTestCase):
    def test_asks_for_exactly_n_questions_and_to_stop(self):
        rules = paper_prompt_rules(5)
        self.assertIn('exactly 5 questions', rules)
        self.assertIn('stop', rules.lower())

    def test_keeps_answers_out_of_the_questions(self):
        self.assertIn('Do not write answers or working under the questions', paper_prompt_rules(5))
