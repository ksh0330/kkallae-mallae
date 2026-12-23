from django.test import SimpleTestCase

from ..recommendation import recommend_plan


def plan(strategy, remaining=0, major=0, changes=1, status='resolved'):
    return {
        'strategy': strategy, 'status': status,
        'changes': [{'package': f'p{n}', 'major': n < major} for n in range(changes)],
        'remaining': [
            {'package': 'demo', 'judgement': 'affected', 'evidence_ids': [f'GHSA-{n}']} for n in range(remaining)
        ],
    }


class RecommendPlanTests(SimpleTestCase):
    def test_fewer_remaining_records_wins_even_with_a_major_change(self):
        result = recommend_plan([plan('keep_major', remaining=3), plan('resolve_all', remaining=1, major=1)])
        self.assertEqual((result['strategy'], result['remaining_records'], result['major_changes']),
                         ('resolve_all', 1, 1))

    def test_tie_prefers_the_smaller_change(self):
        result = recommend_plan([plan('resolve_all', major=1), plan('keep_major')])
        self.assertEqual(result['strategy'], 'keep_major')

    def test_unresolved_plan_is_never_recommended(self):
        result = recommend_plan([plan('keep_major', remaining=2), plan('resolve_all', status='conflict')])
        self.assertEqual(result['strategy'], 'keep_major')
        self.assertIsNone(recommend_plan([plan('keep_major', status='unknown')]))

    def test_nothing_to_change_has_no_recommendation(self):
        self.assertIsNone(recommend_plan([plan('keep_major', changes=0), plan('resolve_all', changes=0)]))
        self.assertIsNone(recommend_plan([]))
