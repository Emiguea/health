from flask import request, jsonify
from sqlalchemy import text
from app.routes import api_blueprint
from app.extensions import db
from app.models.recommendation import UserPreference
from app.utils.response import APIResponse
from app.utils.decorators import token_required
from datetime import datetime


@api_blueprint.route('/preferences', methods=['GET'])
@token_required
def get_user_preferences(current_user):
    page = request.args.get('page', 1, type=int)
    page_size = request.args.get('page_size', 20, type=int)
    sort_by = request.args.get('sort_by', 'score')
    
    query = UserPreference.query.filter_by(user_id=current_user.id)
    
    if sort_by == 'score':
        query = query.order_by(UserPreference.preference_score.desc())
    elif sort_by == 'frequency':
        query = query.order_by(UserPreference.frequency.desc())
    elif sort_by == 'recent':
        query = query.order_by(UserPreference.last_interaction.desc().nullslast())
    
    pagination = query.paginate(page=page, per_page=page_size, error_out=False)
    
    preferences = [p.to_dict() for p in pagination.items]
    
    preferred = [p for p in preferences if p['preference_score'] > 0]
    disliked = [p for p in preferences if p['preference_score'] < 0]
    
    return jsonify(APIResponse.success({
        'preferences': preferences,
        'preferred': preferred[:10],
        'disliked': disliked[:10],
        'pagination': {
            'page': page,
            'page_size': page_size,
            'total': pagination.total
        }
    }))


@api_blueprint.route('/preferences/<int:preference_id>', methods=['PUT'])
@token_required
def update_preference(current_user, preference_id):
    data = request.get_json()
    
    if 'preference_score' not in data:
        return jsonify(APIResponse.error('缺少 preference_score 字段', 400)), 400
    
    score = data['preference_score']
    if score < -5 or score > 5:
        return jsonify(APIResponse.error('preference_score 必须在 -5 到 5 之间', 400)), 400
    
    try:
        stmt = text("""
            UPDATE user_preferences 
            SET preference_score = :score, updated_at = NOW()
            WHERE id = :id AND user_id = :user_id
        """)
        
        result = db.session.execute(stmt, {
            'id': preference_id,
            'user_id': current_user.id,
            'score': score
        })
        
        db.session.commit()
        
        if result.rowcount == 0:
            return jsonify(APIResponse.error('偏好记录不存在', 404)), 404
        
        preference = UserPreference.query.filter_by(
            id=preference_id,
            user_id=current_user.id
        ).first()
        
        return jsonify(APIResponse.success(preference.to_dict(), '偏好更新成功'))
        
    except Exception as e:
        db.session.rollback()
        return jsonify(APIResponse.error(f'更新失败: {str(e)}', 500)), 500


@api_blueprint.route('/preferences/ingredient/<string:ingredient_name>', methods=['GET'])
@token_required
def get_ingredient_preference(current_user, ingredient_name):
    preference = UserPreference.query.filter_by(
        user_id=current_user.id,
        ingredient_name=ingredient_name
    ).first()
    
    if not preference:
        return jsonify(APIResponse.success({
            'ingredient_name': ingredient_name,
            'preference_score': 0,
            'exists': False
        }))
    
    return jsonify(APIResponse.success({
        **preference.to_dict(),
        'exists': True
    }))


@api_blueprint.route('/preferences/statistics', methods=['GET'])
@token_required
def get_preference_statistics(current_user):
    from sqlalchemy import func
    
    total_preferences = UserPreference.query.filter_by(
        user_id=current_user.id
    ).count()
    
    positive_count = UserPreference.query.filter(
        UserPreference.user_id == current_user.id,
        UserPreference.preference_score > 0
    ).count()
    
    negative_count = UserPreference.query.filter(
        UserPreference.user_id == current_user.id,
        UserPreference.preference_score < 0
    ).count()
    
    top_preferred = UserPreference.query.filter(
        UserPreference.user_id == current_user.id,
        UserPreference.preference_score > 0
    ).order_by(UserPreference.preference_score.desc()).limit(5).all()
    
    top_disliked = UserPreference.query.filter(
        UserPreference.user_id == current_user.id,
        UserPreference.preference_score < 0
    ).order_by(UserPreference.preference_score.asc()).limit(5).all()
    
    return jsonify(APIResponse.success({
        'summary': {
            'total': total_preferences,
            'positive': positive_count,
            'negative': negative_count,
            'neutral': total_preferences - positive_count - negative_count
        },
        'top_preferred': [p.to_dict() for p in top_preferred],
        'top_disliked': [p.to_dict() for p in top_disliked]
    }))
