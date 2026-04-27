from flask import request, jsonify
from app.routes import api_blueprint
from app.extensions import db
from app.models.recommendation import UserPreference
from app.utils.response import APIResponse
from app.utils.decorators import token_required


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
    
    preference = UserPreference.query.filter_by(
        id=preference_id,
        user_id=current_user.id
    ).first()
    
    if not preference:
        return jsonify(APIResponse.error('偏好记录不存在', 404)), 404
    
    if 'preference_score' in data:
        score = data['preference_score']
        if -5 <= score <= 5:
            preference.preference_score = score
    
    db.session.commit()
    
    return jsonify(APIResponse.success(preference.to_dict(), '偏好更新成功'))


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
