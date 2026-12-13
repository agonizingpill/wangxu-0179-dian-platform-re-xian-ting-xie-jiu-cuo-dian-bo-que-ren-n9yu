from tests import StoreCase
from runtime.commands import run, query


class BusinessCases(StoreCase):
    def test_pronounce_outcome(self):
        self.before(0)
        result = run(self.path, 'pronounce', {'glyph': '青', 'syllable': 'qing'})
        for column, expected in {'syllable': 'qing'}.items():
            self.assertEqual(expected, result[column])
        self.assertEqual(result, query(self.path, 'sounds', '青'))

    def test_sounds_filter(self):
        self.before(1)
        items = query(self.path, 'sounds', criteria={'glyph': '青'})
        self.assertEqual(1, items['total'])
        self.assertEqual('青', items['items'][0]['glyph'])

    def test_pronounce_idempotent_retry(self):
        self.before(0)
        body = {'glyph': '青', 'syllable': 'qing'}
        result = run(self.path, 'pronounce', body, token='retry')
        snapshot = self.state()
        self.assertEqual(result, run(self.path, 'pronounce', body, token='retry'))
        self.assertEqual(snapshot, self.state())

    def test_pronounce_stale_write(self):
        self.before(1)
        self.denied('pronounce', {'glyph': '青', 'syllable': 'qing'}, 'outdated', expected=0)

    def test_sounds_history(self):
        self.before(len(self.flow))
        latest = query(self.path, 'sounds', '青')
        versions = query(self.path, 'sounds', '青', history=True)
        self.assertEqual(latest, versions[-1]['snapshot'])
        self.assertEqual(list(range(1, latest['rev']+1)), [v['rev'] for v in versions])

    def test_missing_glyph(self):
        self.before(0)
        body = {'glyph': '青', 'syllable': 'qing'}
        del body['glyph']
        self.denied('pronounce', body, 'missing')

    def test_unchanged_sound_after_1(self):
        self.before(1)
        self.denied('pronounce', {'glyph': '青', 'syllable': 'QING'}, 'unchanged_sound')

    def test_empty_initial_after_0(self):
        self.before(0)
        self.denied('pronounce', {'glyph': '青', 'syllable': '4'}, 'empty_initial')
