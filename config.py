# CareSlot config.
# Everything comes from environment variables - nothing secret lives in this file.
# In CI/CD the values come from GitHub environment secrets and variables.
import os

DEPLOYED_ENVS = {"staging", "production"}


class Config:
    APP_ENV = os.environ.get("APP_ENV", "development")
    APP_VERSION = os.environ.get("APP_VERSION", "dev")  # git SHA, baked into the image
    SECRET_KEY = os.environ.get("SECRET_KEY")
    SQLALCHEMY_DATABASE_URI = os.environ.get("DATABASE_URL")
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    DEBUG = False
