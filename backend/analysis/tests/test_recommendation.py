from django.test import SimpleTestCase

from ..recommendation import recommend_plan


def plan(strategy, remaining=0, major=0, changes=1, status='resolved', unclear=0):
    return {
        'strategy': strategy, 'status': status,
        'changes': [{'package': f'p{n}', 'major': n < major} for n in range(changes)],
        'remaining': [
            {'package': 'demo', 'judgement': 'affected', 'evidence_ids': [f'GHSA-{n}']} for n in range(remaining)
        ] + [
            {'package': 'demo', 'judgement': 'unknown', 'evidence_ids': [f'GHSA-u{n}']} for n in range(unclear)
        ],
    }


class RecommendPlanTests(SimpleTestCase):
    def test_fewer_remaining_vulnerabilities_wins_even_with_a_major_change(self):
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

    def test_reason_states_the_difference_that_decided(self):
        for plans, chosen, reason in [
            ([plan('keep_major', remaining=3), plan('resolve_all', remaining=1)], 'resolve_all',
             '남는 취약점이 1개로, 주 버전 유지 안의 3개보다 적습니다.'),
            ([plan('keep_major', unclear=2), plan('resolve_all', unclear=1, changes=5)], 'resolve_all',
             '두 안에 남는 취약점 수가 같고, 해당하는지 판정하지 못한 취약점은 1개로 주 버전 유지 안의 2개보다 적습니다.'),
            ([plan('keep_major'), plan('resolve_all', major=1)], 'keep_major',
             '두 안에 남는 취약점 수가 같아, 주 버전이 변경되는 패키지가 적은 쪽을 골랐습니다.'),
            ([plan('keep_major', changes=3), plan('resolve_all', changes=2)], 'resolve_all',
             '두 안에 남는 취약점 수가 같아, 변경하는 패키지가 적은 쪽을 골랐습니다.'),
            ([plan('keep_major'), plan('resolve_all')], 'keep_major',
             '두 안에 남는 취약점 수와 바꾸는 패키지 수가 같습니다.'),
            ([plan('keep_major'), plan('resolve_all', status='conflict')], 'keep_major',
             '다른 안은 함께 설치되는 조합을 확인하지 못했습니다.'),
        ]:
            with self.subTest(reason=reason):
                result = recommend_plan(plans)
                self.assertEqual((result['strategy'], result['reasons'][0]), (chosen, reason))

    def test_same_vulnerability_in_two_databases_counts_once(self):
        def with_ids(strategy, *ids, major=0):
            return {**plan(strategy, major=major), 'remaining': [
                {'package': 'demo', 'version': version, 'judgement': 'affected', 'evidence_ids': list(ids)}
                for version in ('1.0', '1.1')]}  # 환경마다 버전이 달라 나뉜 항목
        plans = [with_ids('keep_major', 'GHSA-1', 'PYSEC-1'), with_ids('resolve_all', 'GHSA-1', major=1)]
        result = recommend_plan(plans)
        self.assertEqual(
            (result['strategy'], result['remaining_vulnerabilities'], result['remaining_records']), ('keep_major', 1, 2))
        self.assertIn('두 안에 남는 취약점 수가 같아', result['reasons'][0])

        # 분석 항목에서 서로 다른 취약점인 것을 알면 따로 센다.
        result = recommend_plan(plans, {'demo': {'GHSA-1': 'GHSA-1', 'PYSEC-1': 'PYSEC-1'}})
        self.assertEqual(result['strategy'], 'resolve_all')
        self.assertEqual(result['reasons'][0], '남는 취약점이 1개로, 주 버전 유지 안의 2개보다 적습니다.')
