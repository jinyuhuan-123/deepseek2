import asyncio

import pytest
from alembic import command
from alembic.autogenerate import compare_metadata
from alembic.config import Config
from alembic.migration import MigrationContext
from sqlalchemy import inspect, select
from sqlalchemy.engine import make_url
from sqlalchemy.ext.asyncio import create_async_engine

from app.config import require_test_database
from app.models import Base, User


@pytest.mark.parametrize('host_and_db', [
    'localhost/student_chat',
    'example.invalid/student_chat_test',
    '127.0.0.1/student_chat_test?unix_socket=/tmp/other',
])
def test_refuse_unsafe_schema(host_and_db):
    with pytest.raises(ValueError):
        require_test_database(make_url('mysql+asyncmy://test@' + host_and_db))


@pytest.mark.mysql
def test_schema_roundtrip(mysql_test_url):
    cfg = Config('alembic.ini')
    cfg.attributes['database_url'] = mysql_test_url
    expected = {'users', 'login_sessions', 'conversations', 'messages', 'search_references'}

    async def verify(phase):
        engine = create_async_engine(mysql_test_url)
        try:
            async with engine.connect() as conn:
                names = await conn.run_sync(lambda db: set(inspect(db).get_table_names()))
                if phase == 'before':
                    assert not names, 'Refusing migration: test database must be empty'
                    return
                if phase == 'down':
                    assert names == {'alembic_version'}
                    return
                assert names - {'alembic_version'} == expected
                diff = await conn.run_sync(lambda db: compare_metadata(
                    MigrationContext.configure(db), Base.metadata
                ))
                assert not diff, diff
                await conn.execute(User.__table__.insert().values(
                    username='学习鲸🐳', username_key='学习鲸🐳', password_hash='test-only'
                ))
                assert await conn.scalar(select(User.username)) == '学习鲸🐳'
                await conn.rollback()
        finally:
            await engine.dispose()

    asyncio.run(verify('before'))
    command.upgrade(cfg, 'head')
    asyncio.run(verify('up'))
    command.downgrade(cfg, 'base')
    asyncio.run(verify('down'))
    command.upgrade(cfg, 'head')
    asyncio.run(verify('up'))
