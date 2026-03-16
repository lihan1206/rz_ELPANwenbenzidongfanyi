from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.security import get_password_hash
from app.db.base import Base
from app.db.session import engine
from app.models import (
    GlossaryEntry,
    Language,
    ProjectSetting,
    TranslationEngine,
    User,
)


def init_db() -> None:
    Base.metadata.create_all(bind=engine)
    with Session(engine) as db:
        seed_languages(db)
        seed_users(db)
        seed_engines_and_settings(db)
        seed_glossary(db)
        db.commit()


def seed_languages(db: Session) -> None:
    existing = db.execute(select(Language)).scalars().all()
    if existing:
        return
    languages = [
        Language(code='zh', name='中文'),
        Language(code='en', name='英文'),
        Language(code='de', name='德语'),
    ]
    db.add_all(languages)


def seed_users(db: Session) -> None:
    admin = db.execute(select(User).where(User.username == 'admin')).scalar_one_or_none()
    if admin:
        return
    db.add(
        User(
            username='admin',
            password_hash=get_password_hash('123456'),
            role='admin',
            created_at=datetime.utcnow(),
        )
    )


def seed_engines_and_settings(db: Session) -> None:
    engine_row = db.execute(
        select(TranslationEngine).where(TranslationEngine.name == '离线词典引擎').order_by(TranslationEngine.id.asc())
    ).scalars().first()
    if engine_row is None:
        engine_row = TranslationEngine(
            name='离线词典引擎',
            api_url='offline://dictionary',
            status='active',
            engine_type='offline',
        )
        db.add(engine_row)
        db.flush()

    http_engine = db.execute(
        select(TranslationEngine).where(TranslationEngine.name == '通用HTTP翻译引擎').order_by(TranslationEngine.id.asc())
    ).scalars().first()
    if http_engine is None:
        db.add(
            TranslationEngine(
                name='通用HTTP翻译引擎',
                api_url='',
                api_key='',
                status='inactive',
                engine_type='http',
            )
        )

    settings = db.execute(select(ProjectSetting).order_by(ProjectSetting.id.asc())).scalars().all()
    if settings:
        # 历史数据可能存在重复配置，保留最早一条并清理其余记录，避免启动报错
        for duplicate in settings[1:]:
            db.delete(duplicate)
        return

    zh = db.execute(select(Language).where(Language.code == 'zh')).scalar_one()
    en = db.execute(select(Language).where(Language.code == 'en')).scalar_one()

    db.add(
        ProjectSetting(
            project_name='EPLAN示例项目',
            source_language_id=en.id,
            target_language_id=zh.id,
            translation_engine_id=engine_row.id,
            auto_translate=True,
            auto_sync=False,
            timeout_seconds=15,
        )
    )


def seed_glossary(db: Session) -> None:
    has_data = db.execute(select(GlossaryEntry).order_by(GlossaryEntry.id.asc())).scalars().first()
    if has_data:
        return

    zh = db.execute(select(Language).where(Language.code == 'zh')).scalar_one()
    en = db.execute(select(Language).where(Language.code == 'en')).scalar_one()
    de = db.execute(select(Language).where(Language.code == 'de')).scalar_one()

    entries = [
        GlossaryEntry(source_lang_id=en.id, target_lang_id=zh.id, source_term='Motor', target_term='电机'),
        GlossaryEntry(source_lang_id=en.id, target_lang_id=zh.id, source_term='Switch', target_term='开关'),
        GlossaryEntry(source_lang_id=en.id, target_lang_id=zh.id, source_term='Terminal', target_term='端子'),
        GlossaryEntry(source_lang_id=en.id, target_lang_id=zh.id, source_term='Fuse', target_term='保险丝'),
        GlossaryEntry(source_lang_id=en.id, target_lang_id=zh.id, source_term='Control Cabinet', target_term='控制柜'),
        GlossaryEntry(source_lang_id=de.id, target_lang_id=zh.id, source_term='Motor', target_term='电机'),
        GlossaryEntry(source_lang_id=de.id, target_lang_id=zh.id, source_term='Schalter', target_term='开关'),
        GlossaryEntry(source_lang_id=de.id, target_lang_id=zh.id, source_term='Klemme', target_term='端子'),
    ]
    db.add_all(entries)
