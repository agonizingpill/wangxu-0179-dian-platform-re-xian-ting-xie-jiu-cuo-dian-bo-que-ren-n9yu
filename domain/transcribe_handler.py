"""热线意图提取。业务写入与关联状态变更共享一个事务。"""
import re
from domain.utterances import UtterancesRecord as Model
from runtime.validation import require, shape, check

TABLE = 'utterances'
COMMAND = 'transcribe'
TITLE = '热线意图提取'
INPUTS = {
    'call_id': 'str',
    'listener': 'str',
    'transcript': 'str',
}
OUTPUTS = ['intent', 'phrase']


def apply(_u, body):
    shape(body, INPUTS)
    call_id = check('call_id', body['call_id'], str)
    listener = check('listener', body['listener'], str)
    transcript = check('transcript', body['transcript'], str)

    old = _u.one(TABLE, call_id)
    require(not old, 'call_exists')
    text = re.sub('[，。！？ ]', '', transcript)
    intent = 'cancel' if any((w in text for w in ('取消', '别放', '不想听'))) else 'request' if any((w in text for w in ('点播', '我想听', '请放'))) else 'clarify'
    phrase = re.sub('^(?:点播|我想听|请放|取消|别放|不想听)', '', text)
    require(0 < len(phrase) <= 60, 'phrase_missing')
    return _u.save(TABLE, {
        'call_id': call_id,
        'listener': listener,
        'transcript': transcript,
        'intent': intent,
        'phrase': phrase,
    })
