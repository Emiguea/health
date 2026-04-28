from flask import request, jsonify
from flask_jwt_extended import create_access_token, jwt_required, get_jwt_identity
from sqlalchemy.exc import IntegrityError
from app.routes import api_blueprint
from app.extensions import db
from app.models.user import User, TasteTag, UserTasteTag
from app.utils.response import APIResponse
from app.utils.decorators import validate_json, token_required
from app.utils.atomic_ops import atomic_ops


@api_blueprint.route('/auth/register', methods=['POST'])
@validate_json(required_fields=['username', 'email', 'password'])
def register():
    data = request.get_json()
    
    try:
        user = User(
            username=data['username'],
            email=data['email'],
            age=data.get('age'),
            gender=data.get('gender'),
            height=data.get('height'),
            weight=data.get('weight'),
            dietary_goals=data.get('dietary_goals'),
            health_conditions=data.get('health_conditions')
        )
        user.set_password(data['password'])
        
        db.session.add(user)
        db.session.commit()
        
        access_token = create_access_token(identity=user.id)
        
        return jsonify(APIResponse.success({
            'user': user.to_dict(),
            'access_token': access_token
        }, '注册成功'))
        
    except IntegrityError as e:
        db.session.rollback()
        error_msg = str(e)
        if 'username' in error_msg.lower():
            return jsonify(APIResponse.error('用户名已存在', 400)), 400
        elif 'email' in error_msg.lower():
            return jsonify(APIResponse.error('邮箱已被注册', 400)), 400
        else:
            return jsonify(APIResponse.error('注册失败，请重试', 400)), 400


@api_blueprint.route('/auth/login', methods=['POST'])
@validate_json(required_fields=['username', 'password'])
def login():
    data = request.get_json()
    
    user = User.query.filter_by(username=data['username']).first()
    
    if not user or not user.check_password(data['password']):
        return jsonify(APIResponse.error('用户名或密码错误', 401)), 401
    
    access_token = create_access_token(identity=user.id)
    
    return jsonify(APIResponse.success({
        'user': user.to_dict(),
        'access_token': access_token
    }, '登录成功'))


@api_blueprint.route('/auth/profile', methods=['GET'])
@token_required
def get_profile(current_user):
    taste_tags = [tag.to_dict() for tag in current_user.taste_tags]
    
    profile_data = current_user.to_dict()
    profile_data['taste_tags'] = taste_tags
    
    return jsonify(APIResponse.success(profile_data))


@api_blueprint.route('/auth/profile', methods=['PUT'])
@token_required
def update_profile(current_user):
    data = request.get_json()
    
    allowed_fields = ['age', 'gender', 'height', 'weight', 'dietary_goals', 'health_conditions']
    
    for field in allowed_fields:
        if field in data:
            setattr(current_user, field, data[field])
    
    db.session.commit()
    
    return jsonify(APIResponse.success(current_user.to_dict(), '个人信息更新成功'))


@api_blueprint.route('/taste-tags', methods=['GET'])
def get_all_taste_tags():
    tags = TasteTag.query.all()
    return jsonify(APIResponse.success([tag.to_dict() for tag in tags]))


@api_blueprint.route('/taste-tags', methods=['POST'])
@token_required
@validate_json(required_fields=['tags'])
def add_user_taste_tags(current_user):
    data = request.get_json()
    tags = data['tags']
    
    added_tags = []
    
    for tag_data in tags:
        tag_name = tag_data.get('tag_name')
        if not tag_name:
            continue
        
        try:
            tag_id = atomic_ops.add_taste_tag_atomic(
                user_id=current_user.id,
                tag_name=tag_name,
                tag_category=tag_data.get('tag_category'),
                description=tag_data.get('description'),
                preference_score=tag_data.get('preference_score', 1.0)
            )
            
            user_tag = UserTasteTag.query.filter_by(
                user_id=current_user.id,
                tag_id=tag_id
            ).first()
            
            if user_tag:
                added_tags.append(user_tag.to_dict())
                
        except IntegrityError:
            db.session.rollback()
            continue
    
    return jsonify(APIResponse.success(added_tags, '口味标签添加成功'))


@api_blueprint.route('/taste-tags/<int:tag_id>', methods=['PUT'])
@token_required
def update_user_taste_tag(current_user, tag_id):
    data = request.get_json()
    
    user_tag = UserTasteTag.query.filter_by(
        user_id=current_user.id,
        tag_id=tag_id
    ).first()
    
    if not user_tag:
        return jsonify(APIResponse.error('标签不存在', 404)), 404
    
    if 'preference_score' in data:
        user_tag.preference_score = data['preference_score']
    
    db.session.commit()
    
    return jsonify(APIResponse.success(user_tag.to_dict(), '口味标签更新成功'))


@api_blueprint.route('/taste-tags/<int:tag_id>', methods=['DELETE'])
@token_required
def delete_user_taste_tag(current_user, tag_id):
    user_tag = UserTasteTag.query.filter_by(
        user_id=current_user.id,
        tag_id=tag_id
    ).first()
    
    if not user_tag:
        return jsonify(APIResponse.error('标签不存在', 404)), 404
    
    db.session.delete(user_tag)
    db.session.commit()
    
    return jsonify(APIResponse.success(None, '口味标签删除成功'))
