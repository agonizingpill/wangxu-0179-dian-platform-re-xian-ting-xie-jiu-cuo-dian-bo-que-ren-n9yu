"""听众确认与撤回。业务写入与关联状态变更共享一个事务。"""
import json
import hashlib
from domain.airings import AiringsRecord as Model
from runtime.validation import require, shape, check

TABLE = 'airings'
COMMAND = 'confirm'
TITLE = '听众确认与撤回'
INPUTS = {
    'request_id': 'str',
    'hearing': 'str',
    'listener': 'str',
    'track': 'str',
    'artist': 'str',
    'canceled': 'bool',
}
OUTPUTS = ['position']


def apply(_u, body):
    shape(body, INPUTS)
    request_id = check('request_id', body['request_id'], str)
    hearing = check('hearing', body['hearing'], str)
    listener = check('listener', body['listener'], str)
    track = check('track', body['track'], str)
    artist = check('artist', body['artist'], str)
    canceled = check('canceled', body['canceled'], bool)
    one = _u.one
    rows = _u.rows
    old = _u.one(TABLE, request_id)
    match = one('hearings', hearing)
    require(match and track in match['options'], 'not_an_option')
    require(one('utterances', match['call_id'])['listener'] == listener, 'listener_mismatch')
    if canceled:
        require(old and (not old['canceled']) and ((old['track'], old['hearing'], old['artist']) == (track, hearing, artist)), 'no_live_request')
        position = 0
    else:
        require(not old, 'request_exists')
        latest = hashlib.sha256(json.dumps([rows('sounds'), rows('tracks')], sort_keys=True).encode()).hexdigest()
        require(latest == match['snapshot'], 'resolve_again')
        require(one('tracks', track)['artist'] == artist, 'ask_artist')
        active = [a for a in rows('airings') if not a['canceled']]
        require(not any((one('hearings', a['hearing'])['call_id'] == match['call_id'] for a in active)), 'already_confirmed')
        slots = {a['position'] for a in active}
        position = next((i for i in range(1, len(slots) + 2) if i not in slots))
    return _u.save(TABLE, {
        'request_id': request_id,
        'hearing': hearing,
        'listener': listener,
        'track': track,
        'artist': artist,
        'canceled': canceled,
        'position': position,
    })
