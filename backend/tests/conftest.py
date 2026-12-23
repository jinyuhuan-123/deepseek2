import os

import pytest
from sqlalchemy.engine import URL

from app.config import Settings, require_test_database


@pytest.fixture
def mysql_test_url() -> URL:
    raw = os.environ.get('TEST_DATABASE_URL')
    if not raw:
        pytest.fail('Explicit TEST_DATABASE_URL required for MySQL checks')
    url = Settings(database_url=raw, _env_file=None).database()
    require_test_database(url)
    return url
