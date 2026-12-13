from tests import StoreCase
from runtime.commands import run, query


class BusinessCases(StoreCase):
    def test_confirm_outcome(self):
        self.before(7)
        result = run(self.path, 'confirm', {'request_id': 'N', 'hearing': 'R', 'listener': '听众甲', 'track': 'A', 'artist': '南川', 'canceled': False})
        for column, expected in {'position': 1}.items():
            self.assertEqual(expected, result[column])
        self.assertEqual(result, query(self.path, 'airings', 'N'))

    def test_airings_filter(self):
        self.before(8)
        items = query(self.path, 'airings', criteria={'request_id': 'N'})
        self.assertEqual(1, items['total'])
        self.assertEqual('N', items['items'][0]['request_id'])

    def test_confirm_idempotent_retry(self):
        self.before(7)
        body = {'request_id': 'N', 'hearing': 'R', 'listener': '听众甲', 'track': 'A', 'artist': '南川', 'canceled': False}
        result = run(self.path, 'confirm', body, token='retry')
        snapshot = self.state()
        self.assertEqual(result, run(self.path, 'confirm', body, token='retry'))
        self.assertEqual(snapshot, self.state())

    def test_confirm_stale_write(self):
        self.before(8)
        self.denied('confirm', {'request_id': 'N', 'hearing': 'R', 'listener': '听众甲', 'track': 'A', 'artist': '南川', 'canceled': False}, 'outdated', expected=0)

    def test_airings_history(self):
        self.before(len(self.flow))
        latest = query(self.path, 'airings', 'N')
        versions = query(self.path, 'airings', 'N', history=True)
        self.assertEqual(latest, versions[-1]['snapshot'])
        self.assertEqual(list(range(1, latest['rev']+1)), [v['rev'] for v in versions])

    def test_missing_request_id(self):
        self.before(7)
        body = {'request_id': 'N', 'hearing': 'R', 'listener': '听众甲', 'track': 'A', 'artist': '南川', 'canceled': False}
        del body['request_id']
        self.denied('confirm', body, 'missing')

    def test_already_confirmed_after_8(self):
        self.before(8)
        self.denied('confirm', {'request_id': 'N2', 'hearing': 'R', 'listener': '听众甲', 'track': 'B', 'artist': '北河', 'canceled': False}, 'already_confirmed')

    def test_listener_mismatch_after_8(self):
        self.before(8)
        self.denied('confirm', {'request_id': 'N', 'hearing': 'R', 'listener': '听众乙', 'track': 'A', 'artist': '南川', 'canceled': True}, 'listener_mismatch')

    def test_ask_artist_after_6(self):
        self.before(6)
        self.denied('confirm', {'request_id': 'N', 'hearing': 'R', 'listener': '听众甲', 'track': 'A', 'artist': '北河', 'canceled': False}, 'ask_artist')

    def test_resolve_again_after_10(self):
        self.before(10)
        self.denied('confirm', {'request_id': 'M', 'hearing': 'R', 'listener': '听众甲', 'track': 'A', 'artist': '南川', 'canceled': False}, 'resolve_again')
