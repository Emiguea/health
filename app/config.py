import os
from datetime import timedelta


class Config:
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'health-recommendation-secret-key-2024'
    
    SQLALCHEMY_DATABASE_URI = os.environ.get('DATABASE_URI') or \
        'mysql+pymysql://root:password@localhost:3306/health_recommendation'
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ECHO = False
    
    HDFS_NAMENODE_HOST = os.environ.get('HDFS_HOST') or 'localhost'
    HDFS_NAMENODE_PORT = int(os.environ.get('HDFS_PORT') or 9000)
    HDFS_USER = os.environ.get('HDFS_USER') or 'hadoop'
    
    JWT_SECRET_KEY = os.environ.get('JWT_SECRET_KEY') or 'jwt-secret-key-health-2024'
    JWT_ACCESS_TOKEN_EXPIRES = timedelta(hours=24)
    
    RECOMMENDATION_CACHE_TTL = int(os.environ.get('CACHE_TTL') or 3600)
    RECOMMENDATION_COUNT = int(os.environ.get('RECOMMENDATION_COUNT') or 10)
    
    MAPREDUCE_JOB_PATH = os.path.join(os.path.dirname(__file__), '..', 'mapreduce')
    HDFS_RECIPE_PATH = '/user/hadoop/recipes'
    HDFS_USER_PREFERENCE_PATH = '/user/hadoop/user_preferences'
    
    NUTRITION_THRESHOLDS = {
        'calories_min': 100,
        'calories_max': 800,
        'protein_min': 5,
        'fat_max': 50,
        'carbs_max': 100
    }


class DevelopmentConfig(Config):
    DEBUG = True
    SQLALCHEMY_ECHO = True


class ProductionConfig(Config):
    DEBUG = False


class TestingConfig(Config):
    TESTING = True
    SQLALCHEMY_DATABASE_URI = 'sqlite:///:memory:'


config = {
    'development': DevelopmentConfig,
    'production': ProductionConfig,
    'testing': TestingConfig,
    'default': DevelopmentConfig
}
