import csv
import io
import logging
import re
from datetime import datetime

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from fastapi.responses import StreamingResponse
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_db
from app.core.security import create_access_token, verify_password
from app.models import (
    Language,
    ProjectSetting,
    TranslationCache,
    TranslationEngine,
    TranslationHistory,
    User,
)
from app.schemas import (
    BatchTranslateRequest,
    CacheOut,
    CacheUpdate,
    EngineCreate,
    EngineOut,
    EngineUpdate,
    EplanExtractResult,
    HistoryOut,
    LanguageOut,
    LoginRequest,
    ProjectSettingsOut,
    ProjectSettingsUpdate,
    TokenResponse,
    TranslateRequest,
    TranslateResult,
)
from app.services.translator import translate_text, write_audit_log

logger = logging.getLogger(__name__)
router = APIRouter()


def get_first_project_setting(db: Session) -> ProjectSetting | None:
    return db.execute(select(ProjectSetting).order_by(ProjectSetting.id.asc())).scalars().first()


@router.post('/auth/login', response_model=TokenResponse)
def login(payload: LoginRequest, db: Session = Depends(get_db)):
    user = db.execute(select(User).where(User.username == payload.username)).scalar_one_or_none()
    if user is None or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=401, detail='用户名或密码错误')

    user.last_login = datetime.utcnow()
    write_audit_log(db, user.id, '用户登录', f'用户 {user.username} 登录成功')
    db.commit()

    token = create_access_token(subject=user.username)
    return TokenResponse(access_token=token, user=user)


@router.get('/languages', response_model=list[LanguageOut])
def list_languages(_: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return db.execute(select(Language).order_by(Language.id.asc())).scalars().all()


@router.get('/engines', response_model=list[EngineOut])
def list_engines(_: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return db.execute(select(TranslationEngine).order_by(TranslationEngine.id.asc())).scalars().all()


@router.post('/engines', response_model=EngineOut)
def create_engine(
    payload: EngineCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    engine = TranslationEngine(**payload.model_dump())
    db.add(engine)
    write_audit_log(db, current_user.id, '创建翻译引擎', f'引擎名称: {payload.name}')
    db.commit()
    db.refresh(engine)
    return engine


@router.put('/engines/{engine_id}', response_model=EngineOut)
def update_engine(
    engine_id: int,
    payload: EngineUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    engine = db.get(TranslationEngine, engine_id)
    if engine is None:
        raise HTTPException(status_code=404, detail='翻译引擎不存在')

    for key, value in payload.model_dump().items():
        setattr(engine, key, value)

    write_audit_log(db, current_user.id, '更新翻译引擎', f'引擎ID: {engine_id}')
    db.commit()
    db.refresh(engine)
    return engine


@router.delete('/engines/{engine_id}')
def delete_engine(
    engine_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    engine = db.get(TranslationEngine, engine_id)
    if engine is None:
        raise HTTPException(status_code=404, detail='翻译引擎不存在')

    setting = db.execute(
        select(ProjectSetting).where(ProjectSetting.translation_engine_id == engine_id)
    ).scalars().first()
    if setting:
        raise HTTPException(status_code=400, detail='当前引擎正在项目配置中使用，无法删除')

    db.delete(engine)
    write_audit_log(db, current_user.id, '删除翻译引擎', f'引擎ID: {engine_id}')
    db.commit()
    return {'message': '删除成功'}


@router.get('/settings/current', response_model=ProjectSettingsOut)
def get_project_settings(_: User = Depends(get_current_user), db: Session = Depends(get_db)):
    setting = get_first_project_setting(db)
    if setting is None:
        raise HTTPException(status_code=404, detail='项目配置不存在')
    return setting


@router.put('/settings/current', response_model=ProjectSettingsOut)
def update_project_settings(
    payload: ProjectSettingsUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    setting = get_first_project_setting(db)
    if setting is None:
        raise HTTPException(status_code=404, detail='项目配置不存在')

    for key, value in payload.model_dump().items():
        setattr(setting, key, value)

    write_audit_log(db, current_user.id, '更新项目设置', f'项目: {payload.project_name}')
    db.commit()
    db.refresh(setting)
    return setting


@router.post('/translate', response_model=TranslateResult)
def single_translate(
    payload: TranslateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    setting = get_first_project_setting(db)
    timeout_seconds = setting.timeout_seconds if setting else 15
    try:
        translated_text, from_cache = translate_text(
            db=db,
            source_text=payload.source_text.strip(),
            source_lang_code=payload.source_lang_code,
            target_lang_code=payload.target_lang_code,
            engine_id=payload.engine_id,
            user_id=current_user.id,
            timeout_seconds=timeout_seconds,
        )
    except Exception as exc:
        db.commit()
        raise HTTPException(status_code=400, detail=f'翻译失败：{exc}') from exc

    db.commit()
    return TranslateResult(
        source_text=payload.source_text,
        translated_text=translated_text,
        from_cache=from_cache,
    )


@router.post('/translate/batch')
def batch_translate(
    payload: BatchTranslateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    setting = get_first_project_setting(db)
    timeout_seconds = setting.timeout_seconds if setting else 15

    results: list[dict] = []
    for text in payload.source_texts:
        stripped = text.strip()
        if not stripped:
            continue
        try:
            translated_text, from_cache = translate_text(
                db=db,
                source_text=stripped,
                source_lang_code=payload.source_lang_code,
                target_lang_code=payload.target_lang_code,
                engine_id=payload.engine_id,
                user_id=current_user.id,
                timeout_seconds=timeout_seconds,
            )
            results.append(
                {
                    'source_text': stripped,
                    'translated_text': translated_text,
                    'from_cache': from_cache,
                    'status': 'success',
                }
            )
        except Exception as exc:
            results.append(
                {
                    'source_text': stripped,
                    'translated_text': '',
                    'from_cache': False,
                    'status': 'failed',
                    'message': str(exc),
                }
            )

    write_audit_log(db, current_user.id, '批量翻译', f'处理文本数量: {len(results)}')
    db.commit()
    return {'items': results}


@router.get('/cache', response_model=list[CacheOut])
def list_cache(
    keyword: str | None = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rows = db.execute(select(TranslationCache).order_by(TranslationCache.updated_at.desc())).scalars().all()

    lang_map = {row.id: row for row in db.execute(select(Language)).scalars().all()}
    engine_map = {row.id: row for row in db.execute(select(TranslationEngine)).scalars().all()}

    data: list[CacheOut] = []
    for row in rows:
        if keyword and keyword.lower() not in row.source_text.lower() and keyword.lower() not in row.translated_text.lower():
            continue
        source_lang = lang_map.get(row.source_lang_id)
        target_lang = lang_map.get(row.target_lang_id)
        engine = engine_map.get(row.engine_id)

        data.append(
            CacheOut(
                id=row.id,
                source_text=row.source_text,
                translated_text=row.translated_text,
                source_lang=source_lang.name if source_lang else '-',
                target_lang=target_lang.name if target_lang else '-',
                engine_name=engine.name if engine else '-',
                is_manual=row.is_manual,
                updated_at=row.updated_at,
            )
        )

    write_audit_log(db, current_user.id, '查看缓存列表', f'返回数量: {len(data)}')
    db.commit()
    return data


@router.put('/cache/{cache_id}', response_model=CacheOut)
def update_cache(
    cache_id: int,
    payload: CacheUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    cache = db.get(TranslationCache, cache_id)
    if cache is None:
        raise HTTPException(status_code=404, detail='缓存记录不存在')

    cache.translated_text = payload.translated_text
    cache.is_manual = True
    cache.updated_at = datetime.utcnow()

    write_audit_log(db, current_user.id, '手动修改翻译', f'缓存ID: {cache_id}')
    db.commit()

    source_lang = db.get(Language, cache.source_lang_id)
    target_lang = db.get(Language, cache.target_lang_id)
    engine = db.get(TranslationEngine, cache.engine_id)

    return CacheOut(
        id=cache.id,
        source_text=cache.source_text,
        translated_text=cache.translated_text,
        source_lang=source_lang.name if source_lang else '-',
        target_lang=target_lang.name if target_lang else '-',
        engine_name=engine.name if engine else '-',
        is_manual=cache.is_manual,
        updated_at=cache.updated_at,
    )


@router.delete('/cache/{cache_id}')
def delete_cache(
    cache_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    cache = db.get(TranslationCache, cache_id)
    if cache is None:
        raise HTTPException(status_code=404, detail='缓存记录不存在')

    db.delete(cache)
    write_audit_log(db, current_user.id, '删除缓存', f'缓存ID: {cache_id}')
    db.commit()
    return {'message': '删除成功'}


@router.get('/history', response_model=list[HistoryOut])
def list_history(
    keyword: str | None = None,
    status: str | None = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rows = db.execute(select(TranslationHistory).order_by(TranslationHistory.timestamp.desc())).scalars().all()
    lang_map = {row.id: row for row in db.execute(select(Language)).scalars().all()}
    engine_map = {row.id: row for row in db.execute(select(TranslationEngine)).scalars().all()}

    data: list[HistoryOut] = []
    for row in rows:
        if keyword and keyword.lower() not in row.source_text.lower() and keyword.lower() not in row.target_text.lower():
            continue
        if status and row.status != status:
            continue

        source_lang = lang_map.get(row.source_lang_id)
        target_lang = lang_map.get(row.target_lang_id)
        engine = engine_map.get(row.engine_id)

        data.append(
            HistoryOut(
                id=row.id,
                source_text=row.source_text,
                target_text=row.target_text,
                source_lang=source_lang.name if source_lang else '-',
                target_lang=target_lang.name if target_lang else '-',
                engine_name=engine.name if engine else '-',
                status=row.status,
                message=row.message,
                timestamp=row.timestamp,
            )
        )

    write_audit_log(db, current_user.id, '查看翻译历史', f'返回数量: {len(data)}')
    db.commit()
    return data


@router.get('/export/cache.csv')
def export_cache_csv(
    _: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rows = db.execute(select(TranslationCache).order_by(TranslationCache.id.asc())).scalars().all()
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(['ID', '原文', '译文', '是否手动修改', '更新时间'])
    for row in rows:
        writer.writerow([
            row.id,
            row.source_text,
            row.translated_text,
            '是' if row.is_manual else '否',
            row.updated_at.strftime('%Y-%m-%d %H:%M:%S'),
        ])

    output.seek(0)
    return StreamingResponse(
        iter([output.getvalue()]),
        media_type='text/csv; charset=utf-8',
        headers={'Content-Disposition': 'attachment; filename=translation_cache.csv'},
    )


@router.post('/eplan/extract', response_model=EplanExtractResult)
async def extract_eplan_text(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    content = (await file.read()).decode('utf-8', errors='ignore')
    patterns = [
        r'Text\s*=\s*"([^"]+)"',
        r'DESCRIPTION\s*=\s*"([^"]+)"',
        r'TITLE\s*=\s*"([^"]+)"',
    ]

    items: list[str] = []
    for pattern in patterns:
        items.extend(re.findall(pattern, content, flags=re.IGNORECASE))

    if not items:
        lines = [line.strip() for line in content.splitlines() if line.strip()]
        items = [line for line in lines if len(line) <= 120][:200]

    unique_items = list(dict.fromkeys(items))
    write_audit_log(db, current_user.id, '提取EPLAN文本', f'文件: {file.filename}, 条数: {len(unique_items)}')
    db.commit()
    return EplanExtractResult(items=unique_items)


@router.get('/dashboard/summary')
def dashboard_summary(
    _: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    total_cache = db.execute(select(func.count(TranslationCache.id))).scalar_one()
    total_history = db.execute(select(func.count(TranslationHistory.id))).scalar_one()
    success_history = db.execute(
        select(func.count(TranslationHistory.id)).where(TranslationHistory.status == 'success')
    ).scalar_one()
    active_engines = db.execute(
        select(func.count(TranslationEngine.id)).where(TranslationEngine.status == 'active')
    ).scalar_one()

    success_rate = round((success_history / total_history) * 100, 2) if total_history else 100
    return {
        '缓存总量': total_cache,
        '历史总量': total_history,
        '成功率': success_rate,
        '可用引擎': active_engines,
    }
