from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    DATABASE_URL: str = "mysql+pymysql://emotionops_user:changeme@localhost:3306/emotionops"
    SECRET_KEY: str = "dev-only-change-me"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60
    ALGORITHM: str = "HS256"
    ENV: str = "development"

    AWS_S3_BUCKET: str = ""
    AWS_REGION: str = "ap-south-1"


settings = Settings()