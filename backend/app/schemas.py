from datetime import datetime

from pydantic import BaseModel, Field


class LoginRequest(BaseModel):
    username: str = Field(min_length=3, max_length=50)
    password: str = Field(min_length=6, max_length=128)


class UserOut(BaseModel):
    id: int
    username: str
    role: str

    model_config = {'from_attributes': True}


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = 'bearer'
    user: UserOut


class LanguageOut(BaseModel):
    id: int
    code: str
    name: str

    model_config = {'from_attributes': True}


class EngineCreate(BaseModel):
    name: str = Field(min_length=2, max_length=50)
    api_url: str | None = Field(default=None, max_length=255)
    api_key: str | None = Field(default=None, max_length=255)
    status: str = Field(default='active', pattern='^(active|inactive)$')
    engine_type: str = Field(default='offline', pattern='^(offline|http)$')


class EngineUpdate(BaseModel):
    name: str = Field(min_length=2, max_length=50)
    api_url: str | None = Field(default=None, max_length=255)
    api_key: str | None = Field(default=None, max_length=255)
    status: str = Field(default='active', pattern='^(active|inactive)$')
    engine_type: str = Field(default='offline', pattern='^(offline|http)$')


class EngineOut(BaseModel):
    id: int
    name: str
    api_url: str | None
    status: str
    engine_type: str

    model_config = {'from_attributes': True}


class ProjectSettingsOut(BaseModel):
    id: int
    project_name: str
    source_language_id: int
    target_language_id: int
    translation_engine_id: int
    auto_translate: bool
    auto_sync: bool
    timeout_seconds: int

    model_config = {'from_attributes': True}


class ProjectSettingsUpdate(BaseModel):
    project_name: str = Field(min_length=2, max_length=100)
    source_language_id: int
    target_language_id: int
    translation_engine_id: int
    auto_translate: bool = True
    auto_sync: bool = False
    timeout_seconds: int = Field(default=15, ge=3, le=120)


class TranslateRequest(BaseModel):
    source_text: str = Field(min_length=1)
    source_lang_code: str = Field(min_length=2, max_length=10)
    target_lang_code: str = Field(min_length=2, max_length=10)
    engine_id: int


class TranslateResult(BaseModel):
    source_text: str
    translated_text: str
    from_cache: bool


class BatchTranslateRequest(BaseModel):
    source_texts: list[str] = Field(min_length=1)
    source_lang_code: str = Field(min_length=2, max_length=10)
    target_lang_code: str = Field(min_length=2, max_length=10)
    engine_id: int


class CacheOut(BaseModel):
    id: int
    source_text: str
    translated_text: str
    source_lang: str
    target_lang: str
    engine_name: str
    is_manual: bool
    updated_at: datetime


class CacheUpdate(BaseModel):
    translated_text: str = Field(min_length=1)


class HistoryOut(BaseModel):
    id: int
    source_text: str
    target_text: str
    source_lang: str
    target_lang: str
    engine_name: str
    status: str
    message: str | None
    timestamp: datetime


class EplanExtractRequest(BaseModel):
    content: str = Field(min_length=1)


class EplanExtractResult(BaseModel):
    items: list[str]
