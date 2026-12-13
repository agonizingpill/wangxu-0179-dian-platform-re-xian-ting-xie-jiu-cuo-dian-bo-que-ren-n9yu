from tests import StoreCase
from runtime.commands import run, query


class BusinessCases(StoreCase):
    def test_resolve_outcome(self):
        self.before(5)
        result = run(self.path, 'resolve', {'hearing': 'R', 'call_id': 'C'})
        for column, expected in {'options': ['A', 'B'], 'prompt': True}.items():
            self.assertEqual(expected, result[column])
        self.assertEqual(result, query(self.path, 'hearings', 'R'))

    def test_hearings_filter(self):
        self.before(6)
        items = query(self.path, 'hearings', criteria={'hearing': 'R'})
        self.assertEqual(1, items['total'])
        self.assertEqual('R', items['items'][0]['hearing'])

    def test_resolve_idempotent_retry(self):
        self.before(5)
        body = {'hearing': 'R', 'call_id': 'C'}
        result = run(self.path, 'resolve', body, token='retry')
        snapshot = self.state()
        self.assertEqual(result, run(self.path, 'resolve', body, token='retry'))
        self.assertEqual(snapshot, self.state())

    def test_resolve_stale_write(self):
        self.before(6)
        self.denied('resolve', {'hearing': 'R', 'call_id': 'C'}, 'outdated', expected=0)

    def test_hearings_history(self):
        self.before(len(self.flow))
        latest = query(self.path, 'hearings', 'R')
        versions = query(self.path, 'hearings', 'R', history=True)
        self.assertEqual(latest, versions[-1]['snapshot'])
        self.assertEqual(list(range(1, latest['rev']+1)), [v['rev'] for v in versions])

    def test_missing_hearing(self):
        self.before(5)
        body = {'hearing': 'R', 'call_id': 'C'}
        del body['hearing']
        self.denied('resolve', body, 'missing')

    def test_different_call_after_13(self):
        self.before(13)
        self.denied('resolve', {'hearing': 'R', 'call_id': 'D'}, 'different_call')

    def test_not_a_request_after_13(self):
        self.before(13)
        self.denied('resolve', {'hearing': 'V', 'call_id': 'D'}, 'not_a_request')
