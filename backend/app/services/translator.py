import logging
import re
from datetime import datetime

import httpx
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import (
    AuditLog,
    GlossaryEntry,
    Language,
    TranslationCache,
    TranslationEngine,
    TranslationHistory,
)

logger = logging.getLogger(__name__)


def write_audit_log(db: Session, user_id: int | None, action: str, detail: str) -> None:
    db.add(AuditLog(user_id=user_id, action=action, detail=detail))


def _record_history(
    db: Session,
    user_id: int | None,
    source_text: str,
    target_text: str,
    source_lang_id: int,
    target_lang_id: int,
    engine_id: int,
    status: str,
    message: str | None = None,
) -> None:
    db.add(
        TranslationHistory(
            user_id=user_id,
            source_text=source_text,
            target_text=target_text,
            source_lang_id=source_lang_id,
            target_lang_id=target_lang_id,
            engine_id=engine_id,
            status=status,
            message=message,
            timestamp=datetime.utcnow(),
        )
    )


def _offline_translate(db: Session, source_text: str, source_lang_id: int, target_lang_id: int, target_code: str) -> str:
    entries = db.execute(
        select(GlossaryEntry).where(
            GlossaryEntry.source_lang_id == source_lang_id,
            GlossaryEntry.target_lang_id == target_lang_id,
        )
    ).scalars().all()

    if not entries:
        return f'{source_text}（{target_code.upper()}待校对）'

    exact_map = {row.source_term.lower(): row.target_term for row in entries}
    exact_hit = exact_map.get(source_text.lower())
    if exact_hit:
        return exact_hit

    translated = source_text
    sorted_entries = sorted(entries, key=lambda item: len(item.source_term), reverse=True)
    for row in sorted_entries:
        translated = re.sub(
            rf'\b{re.escape(row.source_term)}\b',
            row.target_term,
            translated,
            flags=re.IGNORECASE,
        )

    if translated == source_text:
        translated = f'{source_text}（{target_code.upper()}待校对）'
    return translated


def _http_translate(
    source_text: str,
    source_lang_code: str,
    target_lang_code: str,
    engine: TranslationEngine,
    timeout_seconds: int,
) -> str:
    if not engine.api_url:
        raise ValueError('HTTP翻译引擎未配置接口地址')

    payload = {
        'text': source_text,
        'source_lang': source_lang_code,
        'target_lang': target_lang_code,
        'api_key': engine.api_key or '',
    }

    with httpx.Client(timeout=timeout_seconds) as client:
        response = client.post(engine.api_url, json=payload)
        response.raise_for_status()
        data = response.json()

    if isinstance(data, dict):
        if data.get('translated_text'):
            return str(data['translated_text'])
        if data.get('translation'):
            return str(data['translation'])
        nested = data.get('data')
        if isinstance(nested, dict) and nested.get('translatedText'):
            return str(nested['translatedText'])

    raise ValueError('翻译接口返回格式无法识别，请检查接口协议')


def translate_text(
    db: Session,
    source_text: str,
    source_lang_code: str,
    target_lang_code: str,
    engine_id: int,
    user_id: int | None,
    timeout_seconds: int = 15,
) -> tuple[str, bool]:
    source_lang = db.execute(select(Language).where(Language.code == source_lang_code)).scalar_one_or_none()
    target_lang = db.execute(select(Language).where(Language.code == target_lang_code)).scalar_one_or_none()
    if source_lang is None or target_lang is None:
        raise ValueError('语言配置不存在，请先配置语言')

    engine = db.execute(select(TranslationEngine).where(TranslationEngine.id == engine_id)).scalar_one_or_none()
    if engine is None or engine.status != 'active':
        raise ValueError('翻译引擎不可用，请切换可用引擎')

    cache_hit = db.execute(
        select(TranslationCache).where(
            TranslationCache.source_text == source_text,
            TranslationCache.source_lang_id == source_lang.id,
            TranslationCache.target_lang_id == target_lang.id,
        )
    ).scalar_one_or_none()

    if cache_hit:
        _record_history(
            db=db,
            user_id=user_id,
            source_text=source_text,
            target_text=cache_hit.translated_text,
            source_lang_id=source_lang.id,
            target_lang_id=target_lang.id,
            engine_id=cache_hit.engine_id,
            status='success',
            message='缓存命中',
        )
        write_audit_log(db, user_id, '缓存命中', f'文本: {source_text[:80]}')
        db.flush()
        return cache_hit.translated_text, True

    try:
        if engine.engine_type == 'offline':
            translated_text = _offline_translate(
                db=db,
                source_text=source_text,
                source_lang_id=source_lang.id,
                target_lang_id=target_lang.id,
                target_code=target_lang.code,
            )
        else:
            translated_text = _http_translate(
                source_text=source_text,
                source_lang_code=source_lang.code,
                target_lang_code=target_lang.code,
                engine=engine,
                timeout_seconds=timeout_seconds,
            )

        new_cache = TranslationCache(
            source_text=source_text,
            source_lang_id=source_lang.id,
            target_lang_id=target_lang.id,
            translated_text=translated_text,
            engine_id=engine.id,
            user_id=user_id,
            is_manual=False,
        )
        db.add(new_cache)

        _record_history(
            db=db,
            user_id=user_id,
            source_text=source_text,
            target_text=translated_text,
            source_lang_id=source_lang.id,
            target_lang_id=target_lang.id,
            engine_id=engine.id,
            status='success',
        )
        write_audit_log(db, user_id, '执行翻译', f'文本: {source_text[:80]}')
        db.flush()
        return translated_text, False
    except Exception as exc:
        logger.exception('翻译失败: %s', exc)
        _record_history(
            db=db,
            user_id=user_id,
            source_text=source_text,
            target_text='',
            source_lang_id=source_lang.id,
            target_lang_id=target_lang.id,
            engine_id=engine.id,
            status='failed',
            message=str(exc),
        )
        write_audit_log(db, user_id, '翻译失败', f'原因: {exc}')
        db.flush()
        raise
