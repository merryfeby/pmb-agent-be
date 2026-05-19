from pydantic_settings import BaseSettings

class Settings(BaseSettings):
  DB_HOST: str
  DB_PORT: int
  DB_NAME: str
  DB_USER: str
  DB_PASSWORD: str

  GOOGLE_API_KEY: str

  SECRET_KEY: str

  DATABASE_URL: str
  SUPABASE_URL: str
  SUPABASE_KEY: str
  SUPABASE_BUCKET_NAME: str

  class Config:
    env_file = ".env"


settings = Settings()