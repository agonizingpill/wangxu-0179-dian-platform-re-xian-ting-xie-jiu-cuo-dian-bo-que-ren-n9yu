"""热线意图提取的记录、数据约束与检索。"""
from dataclasses import dataclass, asdict, fields
from runtime.validation import check, require
from runtime.codec import decode, encode


@dataclass(slots=True)
class UtterancesRecord:
    call_id: str
    listener: str
    transcript: str
    intent: str
    phrase: str
    rev: int

    identity = 'call_id'
    schema = """
CREATE TABLE IF NOT EXISTS "utterances" (
    "call_id" TEXT NOT NULL PRIMARY KEY CHECK(length(trim("call_id")) > 0),
    "listener" TEXT NOT NULL CHECK(length(trim("listener")) > 0),
    "transcript" TEXT NOT NULL CHECK(length(trim("transcript")) > 0),
    "intent" TEXT NOT NULL CHECK(length(trim("intent")) > 0),
    "phrase" TEXT NOT NULL CHECK(length(trim("phrase")) > 0),
    "rev" INTEGER NOT NULL CHECK(rev > 0)
);
CREATE INDEX IF NOT EXISTS "utterances_listener" ON "utterances"("listener", "call_id");
CREATE INDEX IF NOT EXISTS "utterances_transcript" ON "utterances"("transcript", "call_id");
"""

    def __post_init__(self):
        self.call_id = check('call_id', self.call_id, str)
        self.listener = check('listener', self.listener, str)
        self.transcript = check('transcript', self.transcript, str)
        self.intent = check('intent', self.intent, str)
        self.phrase = check('phrase', self.phrase, str)
        self.rev = check('rev', self.rev, int)
        require(self.rev > 0, 'invalid_revision')

    def as_record(self):
        return asdict(self)

    def difference(self, previous):
        if previous is not None:
            require(previous[self.identity] == self.call_id, 'different_record')
            require(previous['rev'] + 1 == self.rev, 'revision_gap')
        else:
            require(self.rev == 1, 'no_predecessor')
        before = previous or {}
        changes = {}
        for field, value in self.as_record().items():
            if field in ('rev', self.identity):
                continue
            if field not in before or before[field] != value:
                changes[field] = {'from': before.get(field), 'to': value}
        return changes

    def write(self, db):
        parameters = (
            self.call_id,
            self.listener,
            self.transcript,
            self.intent,
            self.phrase,
            self.rev,
        )
        db.execute('''
            INSERT INTO "utterances" ("call_id", "listener", "transcript", "intent", "phrase", "rev")
            VALUES (?, ?, ?, ?, ?, ?)
            ON CONFLICT("call_id") DO UPDATE SET
                "listener" = excluded."listener",
                "transcript" = excluded."transcript",
                "intent" = excluded."intent",
                "phrase" = excluded."phrase",
                "rev" = excluded."rev"
        ''', parameters)

    @classmethod
    def unpack(cls, row):
        return cls(
            call_id=row['call_id'],
            listener=row['listener'],
            transcript=row['transcript'],
            intent=row['intent'],
            phrase=row['phrase'],
            rev=row['rev'],
        ).as_record()

    @classmethod
    def find(cls, db, ref):
        row = db.execute(
            'SELECT * FROM "utterances" WHERE "call_id" = ?', (ref,)
        ).fetchone()
        if row is None:
            return None
        return cls.unpack(row)

    @classmethod
    def scan(cls, db):
        cursor = db.execute('SELECT * FROM "utterances" ORDER BY "call_id"')
        return [cls.unpack(item) for item in cursor]

    @classmethod
    def select(cls, db, criteria, limit, offset):
        kinds = {column.name: column.type for column in fields(cls)}
        clauses = []
        parameters = []
        require(type(criteria) is dict, 'invalid_filter')
        for name, raw in criteria.items():
            require(name in kinds, 'unknown_filter', name)
            kind = kinds[name]
            value = check(name, raw, kind)
            if kind in (dict, list):
                value = encode(value)
            clauses.append(f'"{name}" = ?')
            parameters.append(value)
        condition = ' AND '.join(clauses) or '1'
        source = ' FROM "utterances" WHERE ' + condition
        count = db.execute('SELECT COUNT(*)' + source, parameters).fetchone()[0]
        cursor = db.execute(
            'SELECT *' + source + ' ORDER BY "call_id" LIMIT ? OFFSET ?',
            parameters + [limit, offset],
        )
        items = [cls.unpack(row) for row in cursor]
        end = offset + len(items)
        return {'total': count, 'items': items, 'next': end if end < count else None}
