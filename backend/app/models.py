from datetime import datetime

from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


class User(Base):
    __tablename__ = 'users'

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    username: Mapped[str] = mapped_column(String(50), unique=True, nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[str] = mapped_column(String(20), default='user', nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    last_login: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)


class Language(Base):
    __tablename__ = 'languages'

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    code: Mapped[str] = mapped_column(String(10), unique=True, nullable=False)
    name: Mapped[str] = mapped_column(String(50), nullable=False)


class TranslationEngine(Base):
    __tablename__ = 'translation_engines'

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    name: Mapped[str] = mapped_column(String(50), nullable=False)
    api_url: Mapped[str | None] = mapped_column(String(255), nullable=True)
    api_key: Mapped[str | None] = mapped_column(String(255), nullable=True)
    status: Mapped[str] = mapped_column(String(20), default='active', nullable=False)
    engine_type: Mapped[str] = mapped_column(String(20), default='offline', nullable=False)


class TranslationCache(Base):
    __tablename__ = 'translation_cache'

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    source_text: Mapped[str] = mapped_column(Text, nullable=False)
    source_lang_id: Mapped[int] = mapped_column(ForeignKey('languages.id'), nullable=False)
    target_lang_id: Mapped[int] = mapped_column(ForeignKey('languages.id'), nullable=False)
    translated_text: Mapped[str] = mapped_column(Text, nullable=False)
    engine_id: Mapped[int] = mapped_column(ForeignKey('translation_engines.id'), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    user_id: Mapped[int | None] = mapped_column(ForeignKey('users.id'), nullable=True)
    is_manual: Mapped[bool] = mapped_column(Boolean, default=False)

    source_lang: Mapped[Language] = relationship(foreign_keys=[source_lang_id])
    target_lang: Mapped[Language] = relationship(foreign_keys=[target_lang_id])
    engine: Mapped[TranslationEngine] = relationship()


class TranslationHistory(Base):
    __tablename__ = 'translation_history'

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[int | None] = mapped_column(ForeignKey('users.id'), nullable=True)
    source_text: Mapped[str] = mapped_column(Text, nullable=False)
    target_text: Mapped[str] = mapped_column(Text, nullable=False)
    source_lang_id: Mapped[int] = mapped_column(ForeignKey('languages.id'), nullable=False)
    target_lang_id: Mapped[int] = mapped_column(ForeignKey('languages.id'), nullable=False)
    engine_id: Mapped[int] = mapped_column(ForeignKey('translation_engines.id'), nullable=False)
    timestamp: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    status: Mapped[str] = mapped_column(String(20), default='success', nullable=False)
    message: Mapped[str | None] = mapped_column(String(255), nullable=True)


class ProjectSetting(Base):
    __tablename__ = 'project_settings'

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    project_name: Mapped[str] = mapped_column(String(100), default='默认项目', nullable=False)
    source_language_id: Mapped[int] = mapped_column(ForeignKey('languages.id'), nullable=False)
    target_language_id: Mapped[int] = mapped_column(ForeignKey('languages.id'), nullable=False)
    translation_engine_id: Mapped[int] = mapped_column(ForeignKey('translation_engines.id'), nullable=False)
    auto_translate: Mapped[bool] = mapped_column(Boolean, default=True)
    auto_sync: Mapped[bool] = mapped_column(Boolean, default=False)
    timeout_seconds: Mapped[int] = mapped_column(Integer, default=15)


class GlossaryEntry(Base):
    __tablename__ = 'glossary_entries'

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    source_lang_id: Mapped[int] = mapped_column(ForeignKey('languages.id'), nullable=False)
    target_lang_id: Mapped[int] = mapped_column(ForeignKey('languages.id'), nullable=False)
    source_term: Mapped[str] = mapped_column(String(255), nullable=False)
    target_term: Mapped[str] = mapped_column(String(255), nullable=False)


class AuditLog(Base):
    __tablename__ = 'audit_logs'

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[int | None] = mapped_column(ForeignKey('users.id'), nullable=True)
    action: Mapped[str] = mapped_column(String(100), nullable=False)
    detail: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
