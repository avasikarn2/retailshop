
from contextvars import ContextVar

# เก็บ Database Alias ของ Request ปัจจุบัน
_current_db = ContextVar(
    'current_tenant_db',
    default='default'
)


def set_current_db(db_alias):
    return _current_db.set(db_alias)


def get_current_db():
    return _current_db.get()


def reset_current_db(token):
    _current_db.reset(token)
