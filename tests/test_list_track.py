from tests import StoreCase
from runtime.commands import run, query


class BusinessCases(StoreCase):
    def test_list_track_outcome(self):
        self.before(2)
        result = run(self.path, 'list_track', {'track': 'A', 'title': '青山', 'artist': '南川', 'available': True})
        for column, expected in {'title': '青山'}.items():
            self.assertEqual(expected, result[column])
        self.assertEqual(result, query(self.path, 'tracks', 'A'))

    def test_tracks_filter(self):
        self.before(3)
        items = query(self.path, 'tracks', criteria={'track': 'A'})
        self.assertEqual(1, items['total'])
        self.assertEqual('A', items['items'][0]['track'])

    def test_list_track_idempotent_retry(self):
        self.before(2)
        body = {'track': 'A', 'title': '青山', 'artist': '南川', 'available': True}
        result = run(self.path, 'list_track', body, token='retry')
        snapshot = self.state()
        self.assertEqual(result, run(self.path, 'list_track', body, token='retry'))
        self.assertEqual(snapshot, self.state())

    def test_list_track_stale_write(self):
        self.before(3)
        self.denied('list_track', {'track': 'A', 'title': '青山', 'artist': '南川', 'available': True}, 'outdated', expected=0)

    def test_tracks_history(self):
        self.before(len(self.flow))
        latest = query(self.path, 'tracks', 'A')
        versions = query(self.path, 'tracks', 'A', history=True)
        self.assertEqual(latest, versions[-1]['snapshot'])
        self.assertEqual(list(range(1, latest['rev']+1)), [v['rev'] for v in versions])

    def test_missing_track(self):
        self.before(2)
        body = {'track': 'A', 'title': '青山', 'artist': '南川', 'available': True}
        del body['track']
        self.denied('list_track', body, 'missing')

    def test_duplicate_track_after_3(self):
        self.before(3)
        self.denied('list_track', {'track': 'B', 'title': '青山', 'artist': '南川', 'available': True}, 'duplicate_track')
