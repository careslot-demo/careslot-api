# CareSlot config
# TODO: move these to env vars at some point


class Config:
    SECRET_KEY = "careslot-2021-change-me"
    SQLALCHEMY_DATABASE_URI = "postgresql://careslot:Sunr1se!2021@localhost:5432/careslot"
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    DEBUG = False
