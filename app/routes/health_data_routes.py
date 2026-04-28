from datetime import datetime
from flask import request, jsonify
from sqlalchemy import text
from app.routes import api_blueprint
from app.extensions import db
from app.models.chronic_condition import (
    UserHealthData, ChronicCondition, ForbiddenIngredient,
    RestrictedNutrient, ReplacementRule, UserConditionOverride
)
from app.models.recipe import Recipe
from app.utils.response import APIResponse
from app.utils.decorators import validate_json, token_required
from app.services.chronic_diet_service import chronic_diet_service


@api_blueprint.route('/health-data', methods=['GET'])
@token_required
def get_health_data(current_user):
    health_data = UserHealthData.query.filter_by(
        user_id=current_user.id
    ).order_by(UserHealthData.created_at.desc()).first()
    
    if not health_data:
        return jsonify(APIResponse.success({
            'has_data': False,
            'health_data': None,
            'risk_assessment': []
        }))
    
    return jsonify(APIResponse.success({
        'has_data': True,
        'health_data': health_data.to_dict()
    }))


@api_blueprint.route('/health-data/history', methods=['GET'])
@token_required
def get_health_data_history(current_user):
    page = request.args.get('page', 1, type=int)
    page_size = request.args.get('page_size', 10, type=int)
    
    query = UserHealthData.query.filter_by(
        user_id=current_user.id
    ).order_by(UserHealthData.created_at.desc())
    
    pagination = query.paginate(page=page, per_page=page_size, error_out=False)
    
    history = [hd.to_dict() for hd in pagination.items]
    
    return jsonify(APIResponse.paginate(
        history, page, page_size, pagination.total
    ))


@api_blueprint.route('/health-data', methods=['POST'])
@token_required
@validate_json(required_fields=[])
def submit_health_data(current_user):
    data = request.get_json()
    
    health_data = UserHealthData(
        user_id=current_user.id,
        systolic_bp=data.get('systolic_bp'),
        diastolic_bp=data.get('diastolic_bp'),
        fasting_blood_glucose=data.get('fasting_blood_glucose'),
        postprandial_blood_glucose=data.get('postprandial_blood_glucose'),
        hba1c=data.get('hba1c'),
        uric_acid=data.get('uric_acid'),
        total_cholesterol=data.get('total_cholesterol'),
        triglycerides=data.get('triglycerides'),
        hdl_cholesterol=data.get('hdl_cholesterol'),
        ldl_cholesterol=data.get('ldl_cholesterol'),
        serum_creatinine=data.get('serum_creatinine'),
        egfr=data.get('egfr'),
        bmi=data.get('bmi'),
        waist_circumference=data.get('waist_circumference'),
        has_hypertension=data.get('has_hypertension', False),
        has_diabetes=data.get('has_diabetes', False),
        has_hyperlipidemia=data.get('has_hyperlipidemia', False),
        has_gout=data.get('has_gout', False),
        has_ckd=data.get('has_ckd', False),
        hypertension_grade=data.get('hypertension_grade'),
        diabetes_type=data.get('diabetes_type'),
        ckd_stage=data.get('ckd_stage'),
        measurement_date=data.get('measurement_date'),
        data_source=data.get('data_source', 'manual'),
        notes=data.get('notes')
    )
    
    db.session.add(health_data)
    db.session.commit()
    
    conditions = chronic_diet_service.get_user_conditions(current_user.id)
    
    return jsonify(APIResponse.success({
        'health_data': health_data.to_dict(),
        'detected_conditions': conditions,
        'message': '健康数据提交成功'
    }), 201)


@api_blueprint.route('/health-data/<int:health_data_id>', methods=['PUT'])
@token_required
def update_health_data(current_user, health_data_id):
    health_data = UserHealthData.query.filter_by(
        id=health_data_id,
        user_id=current_user.id
    ).first()
    
    if not health_data:
        return jsonify(APIResponse.error('健康数据记录不存在', 404)), 404
    
    data = request.get_json()
    
    updatable_fields = [
        'systolic_bp', 'diastolic_bp',
        'fasting_blood_glucose', 'postprandial_blood_glucose', 'hba1c',
        'uric_acid',
        'total_cholesterol', 'triglycerides', 'hdl_cholesterol', 'ldl_cholesterol',
        'serum_creatinine', 'egfr',
        'bmi', 'waist_circumference',
        'has_hypertension', 'has_diabetes', 'has_hyperlipidemia', 'has_gout', 'has_ckd',
        'hypertension_grade', 'diabetes_type', 'ckd_stage',
        'measurement_date', 'data_source', 'notes'
    ]
    
    for field in updatable_fields:
        if field in data:
            setattr(health_data, field, data[field])
    
    db.session.commit()
    
    return jsonify(APIResponse.success(health_data.to_dict(), '健康数据更新成功'))


@api_blueprint.route('/health-data/<int:health_data_id>', methods=['DELETE'])
@token_required
def delete_health_data(current_user, health_data_id):
    health_data = UserHealthData.query.filter_by(
        id=health_data_id,
        user_id=current_user.id
    ).first()
    
    if not health_data:
        return jsonify(APIResponse.error('健康数据记录不存在', 404)), 404
    
    db.session.delete(health_data)
    db.session.commit()
    
    return jsonify(APIResponse.success(None, '健康数据删除成功'))


@api_blueprint.route('/conditions', methods=['GET'])
def get_all_conditions():
    conditions = ChronicCondition.query.filter_by(
        is_active=True
    ).order_by(ChronicCondition.sort_order).all()
    
    result = []
    for condition in conditions:
        cond_dict = condition.to_dict()
        
        forbidden_ings = ForbiddenIngredient.query.filter_by(
            condition_id=condition.id
        ).all()
        cond_dict['forbidden_ingredients'] = [f.to_dict() for f in forbidden_ings]
        
        restricted_nutrients = RestrictedNutrient.query.filter_by(
            condition_id=condition.id
        ).all()
        cond_dict['restricted_nutrients'] = [n.to_dict() for n in restricted_nutrients]
        
        replacements = ReplacementRule.query.filter_by(
            condition_id=condition.id
        ).order_by(ReplacementRule.priority.desc()).all()
        cond_dict['replacement_rules'] = [r.to_dict() for r in replacements]
        
        result.append(cond_dict)
    
    return jsonify(APIResponse.success(result))


@api_blueprint.route('/conditions/my', methods=['GET'])
@token_required
def get_my_conditions(current_user):
    conditions = chronic_diet_service.get_user_conditions(current_user.id)
    
    return jsonify(APIResponse.success({
        'conditions': conditions,
        'count': len(conditions)
    }))


@api_blueprint.route('/conditions/overrides', methods=['POST'])
@token_required
@validate_json(required_fields=['condition_code', 'override_type'])
def add_condition_override(current_user):
    data = request.get_json()
    
    override = UserConditionOverride(
        user_id=current_user.id,
        condition_code=data['condition_code'],
        override_type=data['override_type'],
        ingredient_name=data.get('ingredient_name'),
        custom_restriction=data.get('custom_restriction'),
        notes=data.get('notes')
    )
    
    db.session.add(override)
    db.session.commit()
    
    return jsonify(APIResponse.success(override.to_dict(), '自定义规则添加成功')), 201


@api_blueprint.route('/conditions/overrides/<int:override_id>', methods=['DELETE'])
@token_required
def delete_condition_override(current_user, override_id):
    override = UserConditionOverride.query.filter_by(
        id=override_id,
        user_id=current_user.id
    ).first()
    
    if not override:
        return jsonify(APIResponse.error('自定义规则不存在', 404)), 404
    
    override.is_active = False
    db.session.commit()
    
    return jsonify(APIResponse.success(None, '自定义规则已禁用'))


@api_blueprint.route('/conditions/overrides', methods=['GET'])
@token_required
def get_my_overrides(current_user):
    overrides = UserConditionOverride.query.filter_by(
        user_id=current_user.id,
        is_active=True
    ).all()
    
    return jsonify(APIResponse.success([o.to_dict() for o in overrides]))
