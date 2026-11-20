import os
from pathlib import Path
from dotenv import load_dotenv
from pydantic_settings import BaseSettings

BASE_DIR = Path(__file__).resolve().parent.parent

for _env_path in [BASE_DIR / ".env", BASE_DIR.parent / ".env", Path.cwd() / ".env", Path.cwd() / "backend" / ".env"]:
    if _env_path.is_file():
        load_dotenv(_env_path, override=False)

class Settings(BaseSettings):
    PROJECT_NAME: str = "AgriGuard"
    VERSION: str = "1.0.0"
    API_V1_STR: str = "/api"

    # Security
    SECRET_KEY: str = os.getenv("SECRET_KEY", "agriguard_super_secure_jwt_secret_key_production_2026_salt")
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24  # 24 hours

    # Database
    DATABASE_URL: str = os.getenv("DATABASE_URL", f"sqlite:///{BASE_DIR / 'agriguard.db'}")

    # ── Yahan add karo Sentinel Hub / Copernicus credentials ──
    SENTINEL_HUB_CLIENT_ID: str | None = os.getenv("SENTINEL_HUB_CLIENT_ID")
    SENTINEL_HUB_CLIENT_SECRET: str | None = os.getenv("SENTINEL_HUB_CLIENT_SECRET")

    # File Storage
    UPLOAD_DIR: str = str(BASE_DIR / "uploads")
    MAX_UPLOAD_SIZE_MB: int = 25
    ALLOWED_IMAGE_EXTENSIONS: list[str] = [".jpg", ".jpeg", ".png", ".webp", ".tif", ".tiff"]

    # External APIs (Real endpoints, all publicly accessible without hardcoding private secrets)
    OPEN_METEO_FORECAST_URL: str = "https://api.open-meteo.com/v1/forecast"
    OPEN_METEO_ARCHIVE_URL: str = "https://archive-api.open-meteo.com/v1/archive"
    OPEN_METEO_FLOOD_URL: str = "https://flood-api.open-meteo.com/v1/flood"
    SOILGRIDS_REST_URL: str = "https://rest.isric.org/soilgrids/v2.0/properties/query"
    EARTH_SEARCH_STAC_URL: str = "https://earth-search.aws.element84.com/v1/search"
    PLANETARY_COMPUTER_STAC_URL: str = "https://planetarycomputer.microsoft.com/api/stac/v1/search"

    # Feature Flags
    ENABLE_DUAL_POL_FLOOD: bool = os.getenv("ENABLE_DUAL_POL_FLOOD", "true").lower() in ("true", "1", "t", "yes")
    ENABLE_FLOOD_UNET: bool = os.getenv("ENABLE_FLOOD_UNET", "true").lower() in ("true", "1", "t", "yes")

    # Live geospatial feeds
    USGS_EARTHQUAKE_FEED_URL: str = os.getenv(
        "USGS_EARTHQUAKE_FEED_URL",
        "https://earthquake.usgs.gov/fdsnws/event/1/query",
    )
    USGS_EARTHQUAKE_RADIUS_KM: float = float(os.getenv("USGS_EARTHQUAKE_RADIUS_KM", "50"))
    FLOOD_RELIEF_THRESHOLD_PCT: float = float(os.getenv("FLOOD_RELIEF_THRESHOLD_PCT", "15.0"))
    HEAVY_RAIN_24H_THRESHOLD_MM: float = float(
        os.getenv("HEAVY_RAIN_24H_THRESHOLD_MM", "64.5")
    )
    NOMINATIM_REVERSE_URL: str = os.getenv(
        "NOMINATIM_REVERSE_URL",
        "https://nominatim.openstreetmap.org/reverse",
    )
    CHROMA_SCHEMES_DIR: str = os.getenv(
        "CHROMA_SCHEMES_DIR",
        str(BASE_DIR / "app" / "data" / "chroma_schemes"),
    )

    class Config:
        env_file = ".env"
        extra = "allow"

settings = Settings()