from flask import Flask, jsonify
from app.config import config
from app.extensions import init_extensions, db
from app.routes import api_blueprint
from app.utils.response import APIResponse


def create_app(config_name='default'):
    app = Flask(__name__)
    app.config.from_object(config[config_name])
    
    init_extensions(app)
    
    app.register_blueprint(api_blueprint, url_prefix='/api/v1')
    
    register_error_handlers(app)
    
    with app.app_context():
        db.create_all()
    
    return app


def register_error_handlers(app):
    @app.errorhandler(404)
    def not_found_error(error):
        return jsonify(APIResponse.error('资源未找到', 404)), 404
    
    @app.errorhandler(400)
    def bad_request_error(error):
        return jsonify(APIResponse.error('请求参数错误', 400)), 400
    
    @app.errorhandler(500)
    def internal_error(error):
        return jsonify(APIResponse.error('服务器内部错误', 500)), 500
    
    @app.errorhandler(401)
    def unauthorized_error(error):
        return jsonify(APIResponse.error('未授权访问', 401)), 401
    
    @app.errorhandler(403)
    def forbidden_error(error):
        return jsonify(APIResponse.error('禁止访问', 403)), 403
