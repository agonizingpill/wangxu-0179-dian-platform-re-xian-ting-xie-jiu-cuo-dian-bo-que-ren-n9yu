"""电台热线听写纠错与点播确认。按命令和资源名称注册业务入口。"""
from domain import pronounce_handler
from domain import list_track_handler
from domain import transcribe_handler
from domain import resolve_handler
from domain import confirm_handler

ACTIONS = {
    'pronounce': pronounce_handler,
    'list_track': list_track_handler,
    'transcribe': transcribe_handler,
    'resolve': resolve_handler,
    'confirm': confirm_handler,
}
TABLES = {module.TABLE: module.Model for module in ACTIONS.values()}
NAME = '电台热线听写纠错与点播确认'
