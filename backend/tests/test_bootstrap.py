from io import StringIO

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient

from app.config import Settings
from app.main import create_app


def test_liveness_does_not_need_database_or_model():
    with TestClient(create_app()) as client:
        response = client.get('/api/v1/health')
    assert response.status_code == 200
    assert response.json() == {'status': 'ok'}
    assert response.headers['cache-control'] == 'no-store'


def test_missing_database_url_is_explicit(monkeypatch):
    monkeypatch.delenv('DATABASE_URL', raising=False)
    with pytest.raises(ValueError, match='DATABASE_URL'):
        Settings(_env_file=None).database()


def test_invalid_database_url_is_not_echoed():
    with pytest.raises(ValueError) as exc:
        Settings(database_url='mysql://unused:private-test-value@localhost/example').database()
    assert 'private-test-value' not in str(exc.value)


def test_mysql_ddl_offline():
    sql = StringIO()
    cfg = Config('alembic.ini', output_buffer=sql)
    command.upgrade(cfg, 'head', sql=True)
    ddl = sql.getvalue()
    for name in ('users', 'login_sessions', 'conversations', 'messages', 'search_references'):
        assert f'CREATE TABLE {name} (' in ddl
    assert 'UNIQUE (conversation_id, turn_no, attempt_no)' in ddl
    assert 'UNIQUE (conversation_id, request_id)' in ddl
    assert 'FOREIGN KEY(message_id) REFERENCES messages (id)' in ddl
