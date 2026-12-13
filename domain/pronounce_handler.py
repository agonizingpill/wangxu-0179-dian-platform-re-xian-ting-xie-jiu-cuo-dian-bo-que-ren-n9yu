"""同音字归并。业务写入与关联状态变更共享一个事务。"""
import re
import unicodedata
from domain.sounds import SoundsRecord as Model
from runtime.validation import require, shape, check

TABLE = 'sounds'
COMMAND = 'pronounce'
TITLE = '同音字归并'
INPUTS = {
    'glyph': 'str',
    'syllable': 'str',
}
OUTPUTS = []


def apply(_u, body):
    shape(body, INPUTS)
    glyph = check('glyph', body['glyph'], str)
    syllable = check('syllable', body['syllable'], str)

    old = _u.one(TABLE, glyph)
    require(len(glyph) == 1 and glyph.isalpha(), 'one_character')
    syllable = unicodedata.normalize('NFKC', syllable).casefold()
    if syllable[-1] in '12345':
        syllable = syllable[:-1]
    syllable = syllable.replace('ü', 'v')
    require(syllable, 'empty_initial')
    require(not old or syllable != old['syllable'], 'unchanged_sound')
    require(re.fullmatch('[a-z]{1,8}', syllable), 'invalid_syllable')
    return _u.save(TABLE, {
        'glyph': glyph,
        'syllable': syllable,
    })
