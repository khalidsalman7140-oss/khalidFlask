# config.py - إعدادات المنصة
import os

class Config:
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'khalid-salman-secret-key-2026'
    SQLALCHEMY_DATABASE_URI = 'sqlite:///platform.db'
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    UPLOAD_FOLDER = os.path.join(os.path.dirname(__file__), 'uploads')
    GENERATED_FOLDER = os.path.join(os.path.dirname(__file__), 'generated')
    VIDEOS_FOLDER = os.path.join(os.path.dirname(__file__), 'static', 'videos')
    IMAGES_FOLDER = os.path.join(os.path.dirname(__file__), 'static', 'images')
    MAX_CONTENT_LENGTH = 500 * 1024 * 1024  # 500MB max upload
    ADMIN_CODE = 'khalidsalman714094812'
    WHATSAPP_NUMBER = '967783701365'
    ADMIN_EMAIL = 'khalidsalman7140@gmail.com'