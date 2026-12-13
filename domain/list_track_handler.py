"""曲库可播范围。业务写入与关联状态变更共享一个事务。"""

from domain.tracks import TracksRecord as Model
from runtime.validation import require, shape, check

TABLE = 'tracks'
COMMAND = 'list_track'
TITLE = '曲库可播范围'
INPUTS = {
    'track': 'str',
    'title': 'str',
    'artist': 'str',
    'available': 'bool',
}
OUTPUTS = []


def apply(_u, body):
    shape(body, INPUTS)
    track = check('track', body['track'], str)
    title = check('title', body['title'], str)
    artist = check('artist', body['artist'], str)
    available = check('available', body['available'], bool)
    rows = _u.rows
    save = _u.save
    old = _u.one(TABLE, track)
    require(len(title) <= 60, 'title_length')
    require(not any((t['title'] == title and t['artist'] == artist and (t['track'] != track) for t in rows('tracks'))), 'duplicate_track')
    if old:
        require(old['title'] == title and old['artist'] == artist, 'identity_changed')
    if old and old['available'] and (not available):
        for item in rows('airings'):
            if item['track'] == track and (not item['canceled']):
                item['canceled'] = True
                item['position'] = 0
                save('airings', item)
    return _u.save(TABLE, {
        'track': track,
        'title': title,
        'artist': artist,
        'available': available,
    })
