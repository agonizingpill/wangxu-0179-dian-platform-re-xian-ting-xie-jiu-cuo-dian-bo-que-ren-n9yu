"""同音加权纠错。业务写入与关联状态变更共享一个事务。"""
import json
import hashlib
from domain.hearings import HearingsRecord as Model
from runtime.validation import require, shape, check

TABLE = 'hearings'
COMMAND = 'resolve'
TITLE = '同音加权纠错'
INPUTS = {
    'hearing': 'str',
    'call_id': 'str',
}
OUTPUTS = ['options', 'costs', 'prompt', 'snapshot']


def apply(_u, body):
    shape(body, INPUTS)
    hearing = check('hearing', body['hearing'], str)
    call_id = check('call_id', body['call_id'], str)
    one = _u.one
    rows = _u.rows
    old = _u.one(TABLE, hearing)
    require(not old or old['call_id'] == call_id, 'different_call')
    call = one('utterances', call_id)
    require(call and call['intent'] == 'request', 'not_a_request')
    phones = {s['glyph']: s['syllable'] for s in rows('sounds')}
    phrase = call['phrase']
    costs = {}
    for song in rows('tracks'):
        if not song['available']:
            continue
        title = song['title']
        prev = [2 * i for i in range(len(title) + 1)]
        for i, a in enumerate(phrase, 1):
            cur = [2 * i]
            for j, b in enumerate(title, 1):
                edit = 0 if a == b else 1 if a in phones and phones[a] == phones.get(b) else 3
                cur.append(min(cur[-1] + 2, prev[j] + 2, prev[j - 1] + edit))
            prev = cur
        if prev[-1] <= max(1, len(title) // 2):
            costs[song['track']] = prev[-1]
    best_cost = min(costs.values(), default=None)
    options = sorted((k for k, v in costs.items() if v == best_cost))
    prompt = len(options) != 1 or costs[options[0]] != 0
    snapshot = hashlib.sha256(json.dumps([rows('sounds'), rows('tracks')], sort_keys=True).encode()).hexdigest()
    return _u.save(TABLE, {
        'hearing': hearing,
        'call_id': call_id,
        'options': options,
        'costs': costs,
        'prompt': prompt,
        'snapshot': snapshot,
    })
