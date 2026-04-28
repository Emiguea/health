from app.extensions import db
from app.models.recommendation import UserPreference, AssociationRule
from app.services.hdfs_service import hdfs_service
import json
from datetime import datetime


def run_preference_analysis_job(hdfs_path=None):
    from mapreduce.user_preference_analysis import MRUserPreferenceAnalysis
    
    if hdfs_path is None:
        preference_files = hdfs_service.list_user_preference_files()
        if not preference_files:
            print("No preference files found in HDFS")
            return []
        
        hdfs_path = preference_files[-1]
    
    full_hdfs_path = f'hdfs://{hdfs_path}'
    
    mr_job = MRUserPreferenceAnalysis(args=[full_hdfs_path])
    
    results = []
    with mr_job.make_runner() as runner:
        runner.run()
        for key, value in mr_job.parse_output(runner.cat_output()):
            results.append({
                'user_id': key,
                'ingredient': value['ingredient'],
                'preference_score': value['preference_score'],
                'frequency': value['frequency']
            })
    
    return results


def run_association_rule_job(min_support=0.1, min_confidence=0.5, min_lift=1.0):
    from mapreduce.association_rule_mining import MRAssociationRuleMining
    from app.models.recipe import Recipe
    
    recipes = Recipe.query.all()
    transactions = []
    
    for recipe in recipes:
        ingredients = [ing.ingredient_name for ing in recipe.ingredients]
        if len(ingredients) >= 2:
            transactions.append({
                'recipe_id': recipe.id,
                'ingredients': ingredients
            })
    
    if not transactions:
        print("No recipes with enough ingredients found")
        return []
    
    input_file = '/tmp/recipe_transactions.json'
    with open(input_file, 'w', encoding='utf-8') as f:
        for transaction in transactions:
            f.write(json.dumps(transaction, ensure_ascii=False) + '\n')
    
    mr_job = MRAssociationRuleMining(args=[
        input_file,
        f'--min-support={min_support}',
        f'--min-confidence={min_confidence}',
        f'--min-lift={min_lift}'
    ])
    
    rules = []
    with mr_job.make_runner() as runner:
        runner.run()
        for key, value in mr_job.parse_output(runner.cat_output()):
            rules.append({
                'antecedent': key,
                'consequent': value['consequent'],
                'support': value['support'],
                'confidence': value['confidence'],
                'lift': value['lift']
            })
    
    return rules


def update_user_preferences_from_results(results):
    for result in results:
        user_id = result['user_id']
        ingredient = result['ingredient']
        score = result['preference_score']
        frequency = result['frequency']
        
        existing = UserPreference.query.filter_by(
            user_id=user_id,
            ingredient_name=ingredient
        ).first()
        
        if existing:
            existing.preference_score = score
            existing.frequency = frequency
            existing.updated_at = datetime.utcnow()
        else:
            new_pref = UserPreference(
                user_id=user_id,
                ingredient_name=ingredient,
                preference_score=score,
                frequency=frequency,
                last_interaction=datetime.utcnow()
            )
            db.session.add(new_pref)
    
    db.session.commit()


def update_association_rules_from_results(rules):
    AssociationRule.query.delete()
    
    for rule in rules:
        new_rule = AssociationRule(
            antecedent=rule['antecedent'],
            consequent=rule['consequent'],
            support=rule['support'],
            confidence=rule['confidence'],
            lift=rule['lift']
        )
        db.session.add(new_rule)
    
    db.session.commit()


def run_all_mapreduce_jobs():
    print("Running user preference analysis...")
    preference_results = run_preference_analysis_job()
    if preference_results:
        update_user_preferences_from_results(preference_results)
        print(f"Updated preferences for {len(preference_results)} records")
    else:
        print("No preference analysis results")
    
    print("\nRunning association rule mining...")
    association_rules = run_association_rule_job(
        min_support=0.05,
        min_confidence=0.3,
        min_lift=1.0
    )
    if association_rules:
        update_association_rules_from_results(association_rules)
        print(f"Updated {len(association_rules)} association rules")
    else:
        print("No association rules found")
    
    print("\nMapReduce jobs completed!")


if __name__ == '__main__':
    from app import create_app
    app = create_app()
    
    with app.app_context():
        run_all_mapreduce_jobs()
