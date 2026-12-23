from contextlib import asynccontextmanager

from fastapi import FastAPI, Response
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app.config import Settings


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = Settings()
    engine = None
    app.state.session_factory = None
    if settings.database_url:
        engine = create_async_engine(settings.database(), pool_pre_ping=True, hide_parameters=True)
        app.state.session_factory = async_sessionmaker(engine, expire_on_commit=False)
    try:
        yield
    finally:
        if engine is not None:
            await engine.dispose()


def create_app() -> FastAPI:
    api = FastAPI(title='DeepSeek 学习助手', version='0.1.0', lifespan=lifespan)

    @api.get('/api/v1/health', tags=['system'])
    async def health(response: Response) -> dict[str, str]:
        """Process liveness only; no database or external model call."""
        response.headers['Cache-Control'] = 'no-store'
        return {'status': 'ok'}

    return api


app = create_app()
