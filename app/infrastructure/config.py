import os
from typing import Dict
from dotenv import load_dotenv

load_dotenv()


def parse_tokens() -> Dict[str, str]:
    tokens_str = os.getenv("RESSO_TOKENS", "")
    if tokens_str:
        result = {}
        for pair in tokens_str.split(","):
            pair = pair.strip()
            if ":" in pair:
                token, username = pair.split(":", 1)
                result[token.strip()] = username.strip()
        return result

    single_token = os.getenv("RESSO_TOKEN", "")
    if single_token:
        username = os.getenv("RESSO_USERNAME", "admin")
        return {single_token.strip(): username}

    return {}


class Settings:
    host: str = os.getenv("HOST", "0.0.0.0")
    port: int = int(os.getenv("PORT", "5445"))
    database_url: str = os.getenv("DATABASE_URL", "sqlite+aiosqlite:///./resso.db")
    cors_origins: str = os.getenv("CORS_ORIGINS", "*")
    log_level: str = os.getenv("LOG_LEVEL", "INFO")
    tokens: Dict[str, str] = parse_tokens()


settings = Settings()
