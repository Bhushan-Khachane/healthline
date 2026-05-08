from typing import List, Optional

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # Environment
    environment: str = "development"
    debug: bool = True
    allowed_origins: str = "http://localhost:3000,http://localhost:8000"

    # Database
    database_url: str = "postgresql+asyncpg://healthline:healthline@postgres:5432/healthline"
    database_pool_size: int = 20
    database_max_overflow: int = 10

    # Redis
    redis_url: str = "redis://redis:6379/0"
    redis_pool_size: int = 50

    # MinIO
    minio_endpoint: str = "minio:9000"
    minio_access_key: str = "minioadmin"
    minio_secret_key: str = "minioadmin"
    minio_bucket_name: str = "healthline-media"
    minio_secure: bool = False

    # HealthLine Main WABA (for discovery/onboarding)
    healthline_main_waba_access_token: str = ""
    healthline_main_phone_number_id: str = ""
    healthline_main_app_secret: str = ""

    # Generic WhatsApp settings (fallback / legacy)
    whatsapp_access_token: str = ""
    whatsapp_phone_number_id: str = ""
    whatsapp_business_account_id: str = ""
    whatsapp_webhook_secret: str = ""
    whatsapp_verify_token: str = "healthline_webhook_verify_token"
    whatsapp_api_version: str = "v19.0"
    whatsapp_app_secret: str = ""

    # LLM
    ollama_base_url: str = "http://localhost:11434"
    ollama_model: str = "kimi-k2.6:cloud"
    ollama_embed_model: str = "nomic-embed-text"
    gemini_api_key: str = ""
    sarvam_api_key: str = ""

    # Payments
    razorpay_key_id: str = ""
    razorpay_key_secret: str = ""
    razorpay_webhook_secret: str = ""

    # Auth
    jwt_secret_key: str = "change-me-in-production"
    jwt_algorithm: str = "HS256"
    jwt_expiration_hours: int = 24
    encryption_key: str = ""

    # External APIs
    openfda_api_key: str = ""
    google_maps_api_key: str = ""

    # Monitoring
    log_level: str = "INFO"
    sentry_dsn: Optional[str] = None

    # Celery
    celery_broker_url: str = "redis://redis:6379/0"
    celery_result_backend: str = "redis://redis:6379/0"

    # Phase 2: AI Calling
    exotel_api_key: str = ""
    exotel_api_token: str = ""
    exotel_account_sid: str = ""
    exotel_virtual_number: str = "+91XXXXXXXXXX"
    exotel_subdomain: str = "api.exotel.com"
    pipecat_host: str = "0.0.0.0"
    pipecat_port: int = 8765

    # Phase 2B: Email
    sendgrid_api_key: str = ""
    from_email: str = "hello@healthline.in"
    from_name: str = "HealthLine"

    # Phase 4C: ABDM
    abdm_client_id: str = ""
    abdm_client_secret: str = ""
    abdm_gateway_url: str = "https://dev.abdm.gov.in/gateway"
    abdm_hip_id: str = ""
    abdm_hiu_id: str = ""

    # Feature Flags
    enable_ai_calling: bool = False
    enable_email: bool = False
    enable_abdm: bool = False
    enable_pro_subscriptions: bool = False
    enable_corporate_module: bool = False
    simulate_calls: bool = False

    @property
    def allowed_origins_list(self) -> List[str]:
        return [origin.strip() for origin in self.allowed_origins.split(",")]

    @property
    def whatsapp_api_base(self) -> str:
        return f"https://graph.facebook.com/{self.whatsapp_api_version}"


settings = Settings()
