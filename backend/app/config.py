from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    app_name: str = "VOYNEXA AI"
    app_env: Literal["development", "test", "production"] = "development"
    ai_provider: Literal["auto", "openai", "gemini"] = "auto"
    gemini_api_key: str | None = None
    gemini_model: str = "gemini-3.8-flash"
    openai_api_key: str | None = None
    openai_model: str = "gpt-4o-mini"
    duffel_access_token: str | None = None
    duffel_environment: str = "test"
    geoapify_api_key: str | None = None
    overpass_url: str = "https://overpass-api.de/api/interpreter"
    amadeus_client_id: str | None = None
    amadeus_client_secret: str | None = None
    amadeus_environment: str = "test"
    amadeus_api_base_url: str | None = None
    database_url: str = "sqlite:///./tripmind.db"
    database_path: str = "tripmind.db"
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"
    frontend_url: str = "http://localhost:5173"
    require_auth: bool = False
    google_client_id: str | None = None
    google_client_secret: str | None = None
    google_redirect_uri: str | None = None
    session_secret_key: str | None = None
    session_max_age_seconds: int = 43200
    secure_cookies: bool = False
    transaction_environment: Literal["sandbox"] = "sandbox"
    payment_mode: Literal["sandbox_only"] = "sandbox_only"
    request_timeout_seconds: float = 25.0
    model_config = SettingsConfigDict(env_file=".env", extra="ignore", case_sensitive=False)

    @property
    def cors_origin_list(self) -> list[str]:
        return [x.strip() for x in self.cors_origins.split(",") if x.strip()]

    @property
    def selected_ai_provider(self) -> str | None:
        if self.ai_provider == "gemini":
            return "gemini" if self.gemini_api_key else None
        if self.ai_provider == "openai":
            return "openai" if self.openai_api_key else None
        if self.gemini_api_key:
            return "gemini"
        return "openai" if self.openai_api_key else None

    @property
    def duffel_configured(self) -> bool:
        return bool(self.duffel_access_token)

    @property
    def amadeus_base_url(self) -> str:
        if self.amadeus_api_base_url:
            return self.amadeus_api_base_url.rstrip("/")
        return "https://test.api.amadeus.com" if self.amadeus_environment.casefold() == "test" else "https://api.amadeus.com"

    @property
    def amadeus_configured(self) -> bool:
        return bool(self.amadeus_client_id and self.amadeus_client_secret)

    @property
    def authentication_required(self) -> bool:
        return self.require_auth or self.app_env == "production"

    @property
    def google_oauth_configured(self) -> bool:
        return bool(self.google_client_id and self.google_client_secret)

    def production_configuration_errors(self) -> list[str]:
        if self.app_env != "production":
            return []
        errors = []
        if not self.google_oauth_configured:
            errors.append("GOOGLE_CLIENT_ID and GOOGLE_CLIENT_SECRET must be configured")
        if not self.google_redirect_uri:
            errors.append("GOOGLE_REDIRECT_URI must be configured")
        elif not self.google_redirect_uri.startswith("https://"):
            errors.append("GOOGLE_REDIRECT_URI must use HTTPS in production")
        if not self.session_secret_key or len(self.session_secret_key) < 32:
            errors.append("SESSION_SECRET_KEY must contain at least 32 characters")
        if not self.database_url.startswith(("postgres://", "postgresql://", "postgresql+psycopg://")):
            errors.append("DATABASE_URL must use managed PostgreSQL in production")
        if not self.secure_cookies:
            errors.append("SECURE_COOKIES must be enabled in production")
        if not self.frontend_url.startswith("https://"):
            errors.append("FRONTEND_URL must use HTTPS in production")
        if not self.cors_origin_list or any(not origin.startswith("https://") for origin in self.cors_origin_list):
            errors.append("CORS_ORIGINS must contain only HTTPS origins in production")
        if self.session_max_age_seconds <= 0:
            errors.append("SESSION_MAX_AGE_SECONDS must be positive")
        if self.transaction_environment != "sandbox" or self.payment_mode != "sandbox_only":
            errors.append("Production booking and payment transactions must remain sandbox-only")
        return errors

settings = Settings()
