from django.test import SimpleTestCase

from core.views import _build_system_prompt, paper_token_budget


class SystemPromptTests(SimpleTestCase):
    def test_general_mode_asks_for_care_and_plain_text(self):
        p = _build_system_prompt("GENERAL", "9th", "").lower()
        self.assertIn("step by step", p)
        self.assertIn("not sure", p)
        self.assertIn("latex", p)

    def test_general_mode_follow_up_question_is_left_for_the_student(self):
        # Phi-3.5 answered its own follow-up question, which doubled answer length and wait time
        p = _build_system_prompt("GENERAL", "9th", "").lower()
        self.assertIn("do not answer it", p)

    def test_notes_mode_restricts_to_the_notes(self):
        r = _build_system_prompt("RAG", "9th", "NOTES TEXT")
        self.assertIn("NOTES TEXT", r)
        self.assertIn("only", r.lower())


class PaperTokenBudgetTests(SimpleTestCase):
    def test_budget_grows_with_questions_and_is_capped(self):
        self.assertEqual(paper_token_budget(4), 740)
        self.assertEqual(paper_token_budget(10), 1400)
        self.assertEqual(paper_token_budget(30), 1400)
