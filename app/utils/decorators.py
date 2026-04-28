from functools import wraps
from flask import request, jsonify
from flask_jwt_extended import verify_jwt_in_request, get_jwt_identity
from app.extensions import db
from app.models.user import User
from app.utils.response import APIResponse


def token_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        try:
            verify_jwt_in_request()
            current_user_id = get_jwt_identity()
            current_user = User.query.get(current_user_id)
            if not current_user:
                return jsonify(APIResponse.error('用户不存在', 401)), 401
            return f(current_user, *args, **kwargs)
        except Exception as e:
            return jsonify(APIResponse.error('无效的token', 401)), 401
    return decorated


def validate_json(required_fields=None):
    def decorator(f):
        @wraps(f)
        def decorated(*args, **kwargs):
            if not request.is_json:
                return jsonify(APIResponse.error('请求必须是JSON格式', 400)), 400
            
            data = request.get_json()
            
            if required_fields:
                missing = [field for field in required_fields if field not in data]
                if missing:
                    return jsonify(APIResponse.error(
                        f'缺少必要字段: {", ".join(missing)}', 400
                    )), 400
            
            return f(*args, **kwargs)
        return decorated
    return decorator
