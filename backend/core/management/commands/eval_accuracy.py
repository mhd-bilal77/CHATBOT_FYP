import json
import time
from pathlib import Path

from django.core.management.base import BaseCommand

from core.eval.grading import grade
from core.services import llm_service

EVAL_DIR = Path(__file__).resolve().parents[2] / 'eval'


class Command(BaseCommand):
    help = ('Ask the built-in AI model 12 class 9/10 questions with known answers and score it. '
            'Takes several minutes; stop the backend server first to free memory.')

    def add_arguments(self, parser):
        parser.add_argument('--model-dir', help='Model folder to test (default: the configured model).')
        parser.add_argument('--no-calculator', action='store_true', help='Let the model do its own arithmetic.')
        parser.add_argument('--label', default='current', help='Name for this run (results-<label>.json).')
        parser.add_argument('--limit', type=int, help='Only the first N questions.')

    def handle(self, *args, **opts):
        from core.views import _build_system_prompt, needs_calculator

        if opts['model_dir']:
            llm_service.LOCAL_DIR = Path(opts['model_dir']).resolve()
        items = json.loads((EVAL_DIR / 'accuracy_questions.json').read_text(encoding='utf-8'))
        items = items[:opts['limit']] if opts['limit'] else items

        results, passed = [], 0
        for item in items:
            t = time.time()
            # Same choices as the chatbot: concept questions get no calculator text or formula steps
            calculation = needs_calculator(item['question'])
            system = _build_system_prompt('GENERAL', '9th', '', calculation)
            answer = llm_service.generate(
                [{'role': 'system', 'content': system},
                 {'role': 'user', 'content': item['question'] +
                  "\nEnd your reply with a line 'Final answer: ...'."}],
                temperature=0.2, max_tokens=500, calculator=calculation and not opts['no_calculator'])
            ok = grade(answer, item)
            passed += ok
            seconds = round(time.time() - t)
            results.append({'id': item['id'], 'question': item['question'], 'answer': answer,
                            'passed': ok, 'seconds': seconds})
            self.stdout.write(f"{'PASS' if ok else 'FAIL'}  {item['id']:<15} {seconds:>4}s")
            self.stdout.flush()

        out = EVAL_DIR / f"results-{opts['label']}.json"
        out.write_text(json.dumps(results, indent=2, ensure_ascii=False), encoding='utf-8')
        self.stdout.write(self.style.SUCCESS(f"Score: {passed}/{len(items)} ({opts['label']}) -> {out.name}"))
