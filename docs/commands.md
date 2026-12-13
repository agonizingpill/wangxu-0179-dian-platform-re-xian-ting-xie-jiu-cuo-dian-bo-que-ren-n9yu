# 电台热线听写纠错与点播确认接口字段

`POST /login` 接收 role 和 password，取返回的 token 写入 `Authorization: Bearer <token>`。默认会话一小时。`GET /catalog` 列出请求字段。输入不接受多余字段。`list` 是非空字符串的数组，可为空数组。`dict` 是 JSON 对象。时间值由上游提供，示例按同一业务时间基准重放。

`POST /actions/<命令>` 支持可选的 `Idempotency-Key` 与十进制版本头 `If-Match`。同一角色的请求号不可更换内容，重试返回首次提交的回执。读取最新值请查 `GET /records/<表名>?id=<主键>`。省略 id 返回分页结果，支持 limit、after 偏移和 URL 编码的 where 等值过滤 JSON。`GET /history/<表名>?id=<主键>&after=0` 返回版本序列。`GET /changes?after=0` 返回字段差异，后续传入 cursor。viewer 可查当前记录、历史和变更。

### 同音字归并

`POST /actions/pronounce`

请求字段为 glyph (str)，syllable (str)。首字段 `glyph` 是记录标识。响应保留经业务处理的字段，返回版本号 `rev`，结果关注原始字段。

常见拒绝代码包括 `one_character`、`empty_initial`、`unchanged_sound`、`invalid_syllable`。

```json
{
  "glyph": "青",
  "syllable": "qing"
}
```

### 曲库可播范围

`POST /actions/list_track`

请求字段为 track (str)，title (str)，artist (str)，available (bool)。首字段 `track` 是记录标识。响应保留经业务处理的字段，返回版本号 `rev`，结果关注原始字段。

常见拒绝代码包括 `title_length`、`duplicate_track`、`identity_changed`。

```json
{
  "track": "A",
  "title": "青山",
  "artist": "南川",
  "available": true
}
```

### 热线意图提取

`POST /actions/transcribe`

请求字段为 call_id (str)，listener (str)，transcript (str)。首字段 `call_id` 是记录标识。响应保留经业务处理的字段，返回版本号 `rev`，结果关注intent、phrase。

常见拒绝代码包括 `call_exists`、`phrase_missing`。

```json
{
  "call_id": "C",
  "listener": "听众甲",
  "transcript": "我想听清山"
}
```

### 同音加权纠错

`POST /actions/resolve`

请求字段为 hearing (str)，call_id (str)。首字段 `hearing` 是记录标识。响应保留经业务处理的字段，返回版本号 `rev`，结果关注options、costs、prompt、snapshot。

常见拒绝代码包括 `different_call`、`not_a_request`。

```json
{
  "hearing": "R",
  "call_id": "C"
}
```

### 听众确认与撤回

`POST /actions/confirm`

请求字段为 request_id (str)，hearing (str)，listener (str)，track (str)，artist (str)，canceled (bool)。首字段 `request_id` 是记录标识。响应保留经业务处理的字段，返回版本号 `rev`，结果关注position。

常见拒绝代码包括 `not_an_option`、`listener_mismatch`、`no_live_request`、`request_exists`、`resolve_again`。

```json
{
  "request_id": "N",
  "hearing": "R",
  "listener": "听众甲",
  "track": "A",
  "artist": "南川",
  "canceled": false
}
```

## 关联写入

`GET /effects/<表名>?id=<主键>&rev=<版本>` 查询同一命令写入的全部行。`before` 为 0 时代表新记录，`superseded` 表示查询时该版本已被后续业务覆盖。
