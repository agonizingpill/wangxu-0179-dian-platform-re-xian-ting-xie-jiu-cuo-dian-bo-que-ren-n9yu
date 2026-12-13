"""同音加权纠错的记录、数据约束与检索。"""
from dataclasses import dataclass, asdict, fields
from runtime.validation import check, require
from runtime.codec import decode, encode


@dataclass(slots=True)
class HearingsRecord:
    hearing: str
    call_id: str
    options: list
    costs: dict
    prompt: bool
    snapshot: str
    rev: int

    identity = 'hearing'
    schema = """
CREATE TABLE IF NOT EXISTS "hearings" (
    "hearing" TEXT NOT NULL PRIMARY KEY CHECK(length(trim("hearing")) > 0),
    "call_id" TEXT NOT NULL CHECK(length(trim("call_id")) > 0),
    "options" TEXT NOT NULL CHECK(json_valid("options") AND json_type("options") = 'array'),
    "costs" TEXT NOT NULL CHECK(json_valid("costs") AND json_type("costs") = 'object'),
    "prompt" INTEGER NOT NULL CHECK("prompt" IN (0, 1)),
    "snapshot" TEXT NOT NULL CHECK(length(trim("snapshot")) > 0),
    "rev" INTEGER NOT NULL CHECK(rev > 0)
);
CREATE INDEX IF NOT EXISTS "hearings_call_id" ON "hearings"("call_id", "hearing");
"""

    def __post_init__(self):
        self.hearing = check('hearing', self.hearing, str)
        self.call_id = check('call_id', self.call_id, str)
        self.options = check('options', self.options, list)
        self.costs = check('costs', self.costs, dict)
        self.prompt = check('prompt', self.prompt, bool)
        self.snapshot = check('snapshot', self.snapshot, str)
        self.rev = check('rev', self.rev, int)
        require(self.rev > 0, 'invalid_revision')

    def as_record(self):
        return asdict(self)

    def difference(self, previous):
        if previous is not None:
            require(previous[self.identity] == self.hearing, 'different_record')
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
            self.hearing,
            self.call_id,
            encode(self.options),
            encode(self.costs),
            self.prompt,
            self.snapshot,
            self.rev,
        )
        db.execute('''
            INSERT INTO "hearings" ("hearing", "call_id", "options", "costs", "prompt", "snapshot", "rev")
            VALUES (?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT("hearing") DO UPDATE SET
                "call_id" = excluded."call_id",
                "options" = excluded."options",
                "costs" = excluded."costs",
                "prompt" = excluded."prompt",
                "snapshot" = excluded."snapshot",
                "rev" = excluded."rev"
        ''', parameters)

    @classmethod
    def unpack(cls, row):
        return cls(
            hearing=row['hearing'],
            call_id=row['call_id'],
            options=decode(row['options']),
            costs=decode(row['costs']),
            prompt=bool(row['prompt']),
            snapshot=row['snapshot'],
            rev=row['rev'],
        ).as_record()

    @classmethod
    def find(cls, db, ref):
        row = db.execute(
            'SELECT * FROM "hearings" WHERE "hearing" = ?', (ref,)
        ).fetchone()
        if row is None:
            return None
        return cls.unpack(row)

    @classmethod
    def scan(cls, db):
        cursor = db.execute('SELECT * FROM "hearings" ORDER BY "hearing"')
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
        source = ' FROM "hearings" WHERE ' + condition
        count = db.execute('SELECT COUNT(*)' + source, parameters).fetchone()[0]
        cursor = db.execute(
            'SELECT *' + source + ' ORDER BY "hearing" LIMIT ? OFFSET ?',
            parameters + [limit, offset],
        )
        items = [cls.unpack(row) for row in cursor]
        end = offset + len(items)
        return {'total': count, 'items': items, 'next': end if end < count else None}
