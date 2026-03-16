import logging
import time

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import router as api_router
from app.core.config import get_settings
from app.core.logging_config import setup_logging
from app.db.init_db import init_db

setup_logging()
logger = logging.getLogger(__name__)
settings = get_settings()

app = FastAPI(title=settings.app_name)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.frontend_origin],
    allow_credentials=True,
    allow_methods=['*'],
    allow_headers=['*'],
)


@app.on_event('startup')
def on_startup() -> None:
    logger.info('应用启动，开始初始化数据库')
    last_error: Exception | None = None
    for attempt in range(1, 31):
        try:
            init_db()
            logger.info('数据库初始化完成')
            return
        except Exception as exc:
            last_error = exc
            logger.warning('数据库尚未就绪，正在重试 (%s/30): %s', attempt, exc)
            time.sleep(2)
    raise RuntimeError(f'数据库初始化失败: {last_error}')


@app.get('/health')
def health_check():
    return {'status': 'ok', 'service': settings.app_name}


app.include_router(api_router, prefix=settings.api_prefix)
