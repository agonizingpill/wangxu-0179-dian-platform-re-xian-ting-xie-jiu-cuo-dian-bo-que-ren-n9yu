from tests import StoreCase
from runtime.commands import run, query


class BusinessCases(StoreCase):
    def test_transcribe_outcome(self):
        self.before(4)
        result = run(self.path, 'transcribe', {'call_id': 'C', 'listener': '听众甲', 'transcript': '我想听清山'})
        for column, expected in {'intent': 'request'}.items():
            self.assertEqual(expected, result[column])
        self.assertEqual(result, query(self.path, 'utterances', 'C'))

    def test_utterances_filter(self):
        self.before(5)
        items = query(self.path, 'utterances', criteria={'call_id': 'C'})
        self.assertEqual(1, items['total'])
        self.assertEqual('C', items['items'][0]['call_id'])

    def test_transcribe_idempotent_retry(self):
        self.before(4)
        body = {'call_id': 'C', 'listener': '听众甲', 'transcript': '我想听清山'}
        result = run(self.path, 'transcribe', body, token='retry')
        snapshot = self.state()
        self.assertEqual(result, run(self.path, 'transcribe', body, token='retry'))
        self.assertEqual(snapshot, self.state())

    def test_transcribe_stale_write(self):
        self.before(5)
        self.denied('transcribe', {'call_id': 'C', 'listener': '听众甲', 'transcript': '我想听清山'}, 'outdated', expected=0)

    def test_utterances_history(self):
        self.before(len(self.flow))
        latest = query(self.path, 'utterances', 'C')
        versions = query(self.path, 'utterances', 'C', history=True)
        self.assertEqual(latest, versions[-1]['snapshot'])
        self.assertEqual(list(range(1, latest['rev']+1)), [v['rev'] for v in versions])

    def test_missing_call_id(self):
        self.before(4)
        body = {'call_id': 'C', 'listener': '听众甲', 'transcript': '我想听清山'}
        del body['call_id']
        self.denied('transcribe', body, 'missing')

    def test_call_exists_after_5(self):
        self.before(5)
        self.denied('transcribe', {'call_id': 'C', 'listener': '听众乙', 'transcript': '点播青山'}, 'call_exists')
