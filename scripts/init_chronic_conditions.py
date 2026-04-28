from datetime import datetime
from app import create_app
from app.extensions import db
from app.models.chronic_condition import (
    ChronicCondition, ForbiddenIngredient, RestrictedNutrient, ReplacementRule
)


DEFAULT_CONDITIONS = [
    {
        'condition_code': 'hypertension',
        'condition_name': '高血压',
        'category': '心血管',
        'sort_order': 1,
        'description': '高血压是一种常见的慢性病，需要长期控制饮食和生活方式。',
        'dietary_guidelines': '限制钠盐摄入，每日不超过5克；增加钾摄入；控制总热量和脂肪；戒烟限酒；规律运动。',
        'key_restrictions': '高钠、高脂肪、高胆固醇、酒精、腌制食品',
        'recommended_foods': '新鲜蔬菜、水果、全谷物、低脂乳制品、鱼类、坚果',
        'forbidden_ingredients': [
            {'ingredient_name': '盐', 'ingredient_category': '调味品', 'restriction_level': 'restricted', 
             'reason': '钠摄入过多会导致水钠潴留，升高血压', 'alternative_ingredients': '低钠盐、无盐酱油、天然香料'},
            {'ingredient_name': '酱油', 'ingredient_category': '调味品', 'restriction_level': 'restricted',
             'reason': '酱油含钠量高', 'alternative_ingredients': '无盐酱油、柠檬汁调味'},
            {'ingredient_name': '咸菜', 'ingredient_category': '腌制食品', 'restriction_level': 'forbidden',
             'reason': '咸菜含钠极高', 'alternative_ingredients': '新鲜蔬菜'},
            {'ingredient_name': '腌肉', 'ingredient_category': '腌制食品', 'restriction_level': 'forbidden',
             'reason': '腌肉含钠和胆固醇高', 'alternative_ingredients': '新鲜瘦肉'},
            {'ingredient_name': '火腿', 'ingredient_category': '加工肉制品', 'restriction_level': 'forbidden',
             'reason': '加工肉制品含钠高', 'alternative_ingredients': '新鲜瘦肉'},
            {'ingredient_name': '香肠', 'ingredient_category': '加工肉制品', 'restriction_level': 'forbidden',
             'reason': '加工肉制品含钠高', 'alternative_ingredients': '新鲜瘦肉'},
            {'ingredient_name': '咸鱼', 'ingredient_category': '腌制食品', 'restriction_level': 'forbidden',
             'reason': '咸鱼含钠极高', 'alternative_ingredients': '新鲜鱼类'},
            {'ingredient_name': '味精', 'ingredient_category': '调味品', 'restriction_level': 'restricted',
             'reason': '味精含钠', 'alternative_ingredients': '天然香料如葱、姜、蒜'},
            {'ingredient_name': '鸡精', 'ingredient_category': '调味品', 'restriction_level': 'restricted',
             'reason': '鸡精含钠', 'alternative_ingredients': '天然香料'},
            {'ingredient_name': '动物内脏', 'ingredient_category': '肉类', 'restriction_level': 'restricted',
             'reason': '动物内脏胆固醇含量高', 'alternative_ingredients': '瘦肉、鱼类'},
            {'ingredient_name': '肥肉', 'ingredient_category': '肉类', 'restriction_level': 'forbidden',
             'reason': '肥肉饱和脂肪含量高', 'alternative_ingredients': '瘦肉'},
            {'ingredient_name': '油炸', 'ingredient_category': '烹饪方式', 'restriction_level': 'forbidden',
             'reason': '油炸食品热量高、脂肪高', 'alternative_ingredients': '清蒸、水煮、凉拌'},
            {'ingredient_name': '白酒', 'ingredient_category': '酒精饮料', 'restriction_level': 'forbidden',
             'reason': '过量饮酒会升高血压', 'alternative_ingredients': '少量红酒（需咨询医生）'},
            {'ingredient_name': '啤酒', 'ingredient_category': '酒精饮料', 'restriction_level': 'forbidden',
             'reason': '啤酒含酒精和热量', 'alternative_ingredients': '无'},
        ],
        'restricted_nutrients': [
            {'nutrient_name': '钠', 'max_daily': 2000, 'max_per_meal': 600, 'unit': 'mg',
             'restriction_reason': '钠摄入过多导致水钠潴留，升高血压',
             'tips': '每日食盐不超过5克，避免腌制食品和加工食品'},
            {'nutrient_name': '胆固醇', 'max_daily': 200, 'max_per_meal': 70, 'unit': 'mg',
             'restriction_reason': '高胆固醇会加重动脉粥样硬化',
             'tips': '避免动物内脏、鱼子、蟹黄等高胆固醇食物'},
            {'nutrient_name': '脂肪', 'max_daily': None, 'max_per_meal': None, 'unit': 'g',
             'restriction_reason': '限制总脂肪摄入，尤其是饱和脂肪',
             'tips': '选择植物油，每日用油不超过25克'},
        ],
        'replacement_rules': [
            {'forbidden_ingredient': '盐', 'forbidden_category': '调味品',
             'replacement_ingredient': '低钠盐、无盐酱油', 'replacement_recipe_tags': '低盐,清淡,清蒸',
             'priority': 10, 'replacement_reason': '减少钠摄入，使用低钠盐或天然香料调味'},
            {'forbidden_ingredient': '酱油', 'forbidden_category': '调味品',
             'replacement_ingredient': '无盐酱油、柠檬汁', 'replacement_recipe_tags': '低盐,清蒸,凉拌',
             'priority': 9, 'replacement_reason': '酱油含钠高，可用无盐酱油或柠檬汁替代'},
            {'forbidden_ingredient': '肥肉', 'forbidden_category': '肉类',
             'replacement_ingredient': '瘦肉、鱼类', 'replacement_recipe_tags': '低脂,高蛋白,清蒸',
             'priority': 8, 'replacement_reason': '肥肉饱和脂肪高，选择瘦肉和鱼类'},
            {'forbidden_ingredient': '油炸', 'forbidden_category': '烹饪方式',
             'replacement_ingredient': '清蒸、水煮、凉拌', 'replacement_recipe_tags': '清蒸,水煮,凉拌,低脂',
             'priority': 7, 'replacement_reason': '油炸热量高，选择健康的烹饪方式'},
        ]
    },
    {
        'condition_code': 'diabetes',
        'condition_name': '糖尿病',
        'category': '代谢',
        'sort_order': 2,
        'description': '糖尿病是一种代谢性疾病，需要严格控制碳水化合物的摄入。',
        'dietary_guidelines': '控制总热量；合理分配碳水化合物、蛋白质、脂肪比例；选择低GI（血糖生成指数）食物；定时定量；戒烟限酒。',
        'key_restrictions': '精制糖、精制碳水化合物、高升糖指数食物、甜饮料',
        'recommended_foods': '全谷物、杂豆类、蔬菜、低GI水果、优质蛋白质',
        'forbidden_ingredients': [
            {'ingredient_name': '白糖', 'ingredient_category': '精制糖', 'restriction_level': 'forbidden',
             'reason': '白糖会快速升高血糖', 'alternative_ingredients': '代糖、天然甜味剂如甜菊糖'},
            {'ingredient_name': '红糖', 'ingredient_category': '精制糖', 'restriction_level': 'forbidden',
             'reason': '红糖含蔗糖', 'alternative_ingredients': '无'},
            {'ingredient_name': '冰糖', 'ingredient_category': '精制糖', 'restriction_level': 'forbidden',
             'reason': '冰糖含蔗糖', 'alternative_ingredients': '无'},
            {'ingredient_name': '蜂蜜', 'ingredient_category': '甜味剂', 'restriction_level': 'forbidden',
             'reason': '蜂蜜含糖量高，升糖快', 'alternative_ingredients': '无'},
            {'ingredient_name': '糖果', 'ingredient_category': '甜食', 'restriction_level': 'forbidden',
             'reason': '糖果含大量精制糖', 'alternative_ingredients': '无糖糖果（需注意代糖量）'},
            {'ingredient_name': '巧克力', 'ingredient_category': '甜食', 'restriction_level': 'forbidden',
             'reason': '巧克力含大量糖和脂肪', 'alternative_ingredients': '黑巧克力（70%以上可可，少量）'},
            {'ingredient_name': '蛋糕', 'ingredient_category': '甜食', 'restriction_level': 'forbidden',
             'reason': '蛋糕含大量精制糖和精制面粉', 'alternative_ingredients': '无糖蛋糕（少量）'},
            {'ingredient_name': '甜饮料', 'ingredient_category': '饮料', 'restriction_level': 'forbidden',
             'reason': '甜饮料含大量添加糖', 'alternative_ingredients': '无糖饮料、白开水、淡茶'},
            {'ingredient_name': '可乐', 'ingredient_category': '饮料', 'restriction_level': 'forbidden',
             'reason': '可乐含大量添加糖', 'alternative_ingredients': '无糖可乐（少量）'},
            {'ingredient_name': '白米饭', 'ingredient_category': '主食', 'restriction_level': 'restricted',
             'reason': '白米饭GI较高，需控制量', 'alternative_ingredients': '杂粮饭、糙米饭'},
            {'ingredient_name': '白馒头', 'ingredient_category': '主食', 'restriction_level': 'restricted',
             'reason': '白馒头GI较高', 'alternative_ingredients': '杂粮馒头'},
            {'ingredient_name': '白面包', 'ingredient_category': '主食', 'restriction_level': 'restricted',
             'reason': '白面包GI较高', 'alternative_ingredients': '全麦面包'},
            {'ingredient_name': '糯米', 'ingredient_category': '主食', 'restriction_level': 'forbidden',
             'reason': '糯米GI很高', 'alternative_ingredients': '无'},
            {'ingredient_name': '油炸', 'ingredient_category': '烹饪方式', 'restriction_level': 'forbidden',
             'reason': '油炸食品热量高，不利于血糖控制', 'alternative_ingredients': '清蒸、水煮、凉拌'},
            {'ingredient_name': '动物油', 'ingredient_category': '油脂', 'restriction_level': 'forbidden',
             'reason': '动物油饱和脂肪高', 'alternative_ingredients': '橄榄油、茶籽油'},
        ],
        'restricted_nutrients': [
            {'nutrient_name': '碳水化合物', 'max_daily': None, 'max_per_meal': None, 'unit': 'g',
             'restriction_reason': '控制碳水总量，选择低GI食物',
             'tips': '每日碳水化合物供能比50-60%，选择全谷物、杂豆类'},
            {'nutrient_name': '添加糖', 'max_daily': 25, 'max_per_meal': 10, 'unit': 'g',
             'restriction_reason': '添加糖会快速升高血糖',
             'tips': '避免白糖、红糖、蜂蜜等添加糖'},
            {'nutrient_name': '脂肪', 'max_daily': None, 'max_per_meal': None, 'unit': 'g',
             'restriction_reason': '控制总脂肪摄入，选择健康脂肪',
             'tips': '脂肪供能比20-30%，选择不饱和脂肪酸'},
        ],
        'replacement_rules': [
            {'forbidden_ingredient': '白糖', 'forbidden_category': '精制糖',
             'replacement_ingredient': '甜菊糖、赤藓糖醇', 'replacement_recipe_tags': '无糖,低糖,低GI',
             'priority': 10, 'replacement_reason': '使用代糖替代精制糖，不影响血糖'},
            {'forbidden_ingredient': '白米饭', 'forbidden_category': '主食',
             'replacement_ingredient': '杂粮饭、糙米饭', 'replacement_recipe_tags': '杂粮,低GI,全谷物',
             'priority': 9, 'replacement_reason': '杂粮GI更低，血糖更平稳'},
            {'forbidden_ingredient': '白馒头', 'forbidden_category': '主食',
             'replacement_ingredient': '杂粮馒头', 'replacement_recipe_tags': '杂粮,低GI,全麦',
             'priority': 8, 'replacement_reason': '选择全麦或杂粮主食'},
            {'forbidden_ingredient': '甜饮料', 'forbidden_category': '饮料',
             'replacement_ingredient': '无糖饮料、淡茶', 'replacement_recipe_tags': '无糖,低热量',
             'priority': 7, 'replacement_reason': '避免添加糖摄入'},
        ]
    },
    {
        'condition_code': 'gout',
        'condition_name': '痛风/高尿酸血症',
        'category': '代谢',
        'sort_order': 3,
        'description': '痛风是由于尿酸代谢异常导致的疾病，需要严格控制嘌呤摄入。',
        'dietary_guidelines': '限制高嘌呤食物；增加水分摄入；控制体重；避免酒精；限制果糖摄入。',
        'key_restrictions': '高嘌呤食物、酒精、高果糖食物',
        'recommended_foods': '低嘌呤食物、奶类、蛋类、蔬菜、水果、全谷物',
        'forbidden_ingredients': [
            {'ingredient_name': '动物内脏', 'ingredient_category': '肉类', 'restriction_level': 'forbidden',
             'reason': '动物内脏嘌呤含量极高', 'alternative_ingredients': '瘦肉、蛋类'},
            {'ingredient_name': '猪肝', 'ingredient_category': '肉类', 'restriction_level': 'forbidden',
             'reason': '猪肝嘌呤高', 'alternative_ingredients': '无'},
            {'ingredient_name': '猪肾', 'ingredient_category': '肉类', 'restriction_level': 'forbidden',
             'reason': '猪肾嘌呤高', 'alternative_ingredients': '无'},
            {'ingredient_name': '猪脑', 'ingredient_category': '肉类', 'restriction_level': 'forbidden',
             'reason': '猪脑嘌呤高', 'alternative_ingredients': '无'},
            {'ingredient_name': '海鲜', 'ingredient_category': '水产', 'restriction_level': 'forbidden',
             'reason': '大部分海鲜嘌呤含量高', 'alternative_ingredients': '少量淡水鱼（如鲫鱼、草鱼）'},
            {'ingredient_name': '虾', 'ingredient_category': '水产', 'restriction_level': 'forbidden',
             'reason': '虾嘌呤高', 'alternative_ingredients': '无'},
            {'ingredient_name': '蟹', 'ingredient_category': '水产', 'restriction_level': 'forbidden',
             'reason': '蟹嘌呤高', 'alternative_ingredients': '无'},
            {'ingredient_name': '贝类', 'ingredient_category': '水产', 'restriction_level': 'forbidden',
             'reason': '贝类嘌呤高', 'alternative_ingredients': '无'},
            {'ingredient_name': '沙丁鱼', 'ingredient_category': '水产', 'restriction_level': 'forbidden',
             'reason': '沙丁鱼嘌呤极高', 'alternative_ingredients': '无'},
            {'ingredient_name': '凤尾鱼', 'ingredient_category': '水产', 'restriction_level': 'forbidden',
             'reason': '凤尾鱼嘌呤极高', 'alternative_ingredients': '无'},
            {'ingredient_name': '带鱼', 'ingredient_category': '水产', 'restriction_level': 'restricted',
             'reason': '带鱼嘌呤较高', 'alternative_ingredients': '无'},
            {'ingredient_name': '肉汤', 'ingredient_category': '汤类', 'restriction_level': 'forbidden',
             'reason': '肉汤含大量嘌呤', 'alternative_ingredients': '蔬菜汤、蛋汤'},
            {'ingredient_name': '火锅', 'ingredient_category': '烹饪方式', 'restriction_level': 'forbidden',
             'reason': '火锅汤含大量嘌呤', 'alternative_ingredients': '无'},
            {'ingredient_name': '高汤', 'ingredient_category': '汤类', 'restriction_level': 'forbidden',
             'reason': '高汤含大量嘌呤', 'alternative_ingredients': '无'},
            {'ingredient_name': '浓汤', 'ingredient_category': '汤类', 'restriction_level': 'forbidden',
             'reason': '浓汤含大量嘌呤', 'alternative_ingredients': '无'},
            {'ingredient_name': '啤酒', 'ingredient_category': '酒精饮料', 'restriction_level': 'forbidden',
             'reason': '啤酒含大量嘌呤且抑制尿酸排泄', 'alternative_ingredients': '无'},
            {'ingredient_name': '白酒', 'ingredient_category': '酒精饮料', 'restriction_level': 'forbidden',
             'reason': '酒精抑制尿酸排泄', 'alternative_ingredients': '无'},
            {'ingredient_name': '黄酒', 'ingredient_category': '酒精饮料', 'restriction_level': 'forbidden',
             'reason': '黄酒含嘌呤', 'alternative_ingredients': '无'},
            {'ingredient_name': '芦笋', 'ingredient_category': '蔬菜', 'restriction_level': 'restricted',
             'reason': '芦笋嘌呤较高', 'alternative_ingredients': '其他低嘌呤蔬菜'},
            {'ingredient_name': '菠菜', 'ingredient_category': '蔬菜', 'restriction_level': 'restricted',
             'reason': '菠菜含草酸，可能影响尿酸排泄', 'alternative_ingredients': '其他蔬菜'},
            {'ingredient_name': '黄豆', 'ingredient_category': '豆类', 'restriction_level': 'restricted',
             'reason': '黄豆嘌呤较高', 'alternative_ingredients': '豆制品（嘌呤较低）'},
            {'ingredient_name': '扁豆', 'ingredient_category': '豆类', 'restriction_level': 'restricted',
             'reason': '扁豆嘌呤较高', 'alternative_ingredients': '无'},
            {'ingredient_name': '果糖', 'ingredient_category': '甜味剂', 'restriction_level': 'forbidden',
             'reason': '果糖会升高尿酸', 'alternative_ingredients': '无'},
            {'ingredient_name': '果葡糖浆', 'ingredient_category': '甜味剂', 'restriction_level': 'forbidden',
             'reason': '含大量果糖', 'alternative_ingredients': '无'},
        ],
        'restricted_nutrients': [
            {'nutrient_name': '嘌呤', 'max_daily': 150, 'max_per_meal': 50, 'unit': 'mg',
             'restriction_reason': '嘌呤代谢产生尿酸，高嘌呤食物会升高血尿酸',
             'tips': '避免动物内脏、海鲜、肉汤等高嘌呤食物，选择低嘌呤食物'},
            {'nutrient_name': '蛋白质', 'max_daily': None, 'max_per_meal': None, 'unit': 'g',
             'restriction_reason': '选择优质蛋白质，避免过多蛋白质来自高嘌呤食物',
             'tips': '蛋白质来源以牛奶、鸡蛋、低嘌呤鱼类为主'},
            {'nutrient_name': '脂肪', 'max_daily': None, 'max_per_meal': None, 'unit': 'g',
             'restriction_reason': '控制脂肪摄入，尤其是饱和脂肪',
             'tips': '选择植物油，避免动物脂肪'},
        ],
        'replacement_rules': [
            {'forbidden_ingredient': '海鲜浓汤', 'forbidden_category': '汤类',
             'replacement_ingredient': '冬瓜薏米汤', 'replacement_recipe_tags': '低嘌呤,利尿,清淡',
             'priority': 10, 'replacement_reason': '海鲜浓汤含大量嘌呤，冬瓜薏米汤低嘌呤且有利尿排酸作用'},
            {'forbidden_ingredient': '动物内脏', 'forbidden_category': '肉类',
             'replacement_ingredient': '鸡蛋、牛奶', 'replacement_recipe_tags': '低嘌呤,高蛋白,蛋奶',
             'priority': 9, 'replacement_reason': '动物内脏嘌呤极高，鸡蛋牛奶是优质低嘌呤蛋白质来源'},
            {'forbidden_ingredient': '海鲜', 'forbidden_category': '水产',
             'replacement_ingredient': '鸡蛋、牛奶、少量淡水鱼', 'replacement_recipe_tags': '低嘌呤,蛋奶,淡水鱼',
             'priority': 8, 'replacement_reason': '大部分海鲜嘌呤高，选择低嘌呤蛋白质来源'},
            {'forbidden_ingredient': '肉汤', 'forbidden_category': '汤类',
             'replacement_ingredient': '蔬菜汤、蛋汤', 'replacement_recipe_tags': '低嘌呤,蔬菜,蛋类',
             'priority': 7, 'replacement_reason': '肉汤含大量嘌呤，选择蔬菜汤或蛋汤'},
            {'forbidden_ingredient': '啤酒', 'forbidden_category': '酒精饮料',
             'replacement_ingredient': '白开水、淡茶', 'replacement_recipe_tags': '无酒精,补水',
             'priority': 6, 'replacement_reason': '啤酒含大量嘌呤且抑制尿酸排泄，多喝水促进尿酸排泄'},
        ]
    },
    {
        'condition_code': 'hyperlipidemia',
        'condition_name': '高脂血症',
        'category': '心血管',
        'sort_order': 4,
        'description': '高脂血症是指血脂水平过高，需要控制脂肪和胆固醇摄入。',
        'dietary_guidelines': '限制饱和脂肪和胆固醇摄入；增加膳食纤维；控制总热量；选择健康脂肪。',
        'key_restrictions': '高胆固醇食物、饱和脂肪、反式脂肪',
        'recommended_foods': '全谷物、蔬菜、水果、鱼类、坚果、植物油',
        'forbidden_ingredients': [
            {'ingredient_name': '动物内脏', 'ingredient_category': '肉类', 'restriction_level': 'forbidden',
             'reason': '动物内脏胆固醇含量极高', 'alternative_ingredients': '瘦肉'},
            {'ingredient_name': '鱼子', 'ingredient_category': '水产', 'restriction_level': 'forbidden',
             'reason': '鱼子胆固醇含量极高', 'alternative_ingredients': '无'},
            {'ingredient_name': '蟹黄', 'ingredient_category': '水产', 'restriction_level': 'forbidden',
             'reason': '蟹黄胆固醇含量极高', 'alternative_ingredients': '无'},
            {'ingredient_name': '猪脑', 'ingredient_category': '肉类', 'restriction_level': 'forbidden',
             'reason': '猪脑胆固醇含量极高', 'alternative_ingredients': '无'},
            {'ingredient_name': '肥肉', 'ingredient_category': '肉类', 'restriction_level': 'forbidden',
             'reason': '肥肉饱和脂肪含量高', 'alternative_ingredients': '瘦肉'},
            {'ingredient_name': '猪油', 'ingredient_category': '油脂', 'restriction_level': 'forbidden',
             'reason': '猪油饱和脂肪含量高', 'alternative_ingredients': '橄榄油、茶籽油'},
            {'ingredient_name': '牛油', 'ingredient_category': '油脂', 'restriction_level': 'forbidden',
             'reason': '牛油饱和脂肪含量高', 'alternative_ingredients': '植物油'},
            {'ingredient_name': '羊油', 'ingredient_category': '油脂', 'restriction_level': 'forbidden',
             'reason': '羊油饱和脂肪含量高', 'alternative_ingredients': '植物油'},
            {'ingredient_name': '奶油', 'ingredient_category': '乳制品', 'restriction_level': 'forbidden',
             'reason': '奶油饱和脂肪含量高', 'alternative_ingredients': '低脂奶油（少量）'},
            {'ingredient_name': '黄油', 'ingredient_category': '乳制品', 'restriction_level': 'forbidden',
             'reason': '黄油饱和脂肪含量高', 'alternative_ingredients': '无'},
            {'ingredient_name': '棕榈油', 'ingredient_category': '油脂', 'restriction_level': 'restricted',
             'reason': '棕榈油饱和脂肪含量较高', 'alternative_ingredients': '橄榄油、菜籽油'},
            {'ingredient_name': '椰子油', 'ingredient_category': '油脂', 'restriction_level': 'restricted',
             'reason': '椰子油饱和脂肪含量高', 'alternative_ingredients': '无'},
            {'ingredient_name': '油炸', 'ingredient_category': '烹饪方式', 'restriction_level': 'forbidden',
             'reason': '油炸食品热量高、脂肪高', 'alternative_ingredients': '清蒸、水煮、凉拌、烤'},
            {'ingredient_name': '动物皮', 'ingredient_category': '肉类', 'restriction_level': 'forbidden',
             'reason': '动物皮脂肪含量高', 'alternative_ingredients': '无'},
            {'ingredient_name': '鸡皮', 'ingredient_category': '肉类', 'restriction_level': 'forbidden',
             'reason': '鸡皮脂肪含量高', 'alternative_ingredients': '无'},
            {'ingredient_name': '鸭皮', 'ingredient_category': '肉类', 'restriction_level': 'forbidden',
             'reason': '鸭皮脂肪含量高', 'alternative_ingredients': '无'},
            {'ingredient_name': '鱼籽', 'ingredient_category': '水产', 'restriction_level': 'forbidden',
             'reason': '鱼籽胆固醇含量高', 'alternative_ingredients': '无'},
            {'ingredient_name': '鱿鱼', 'ingredient_category': '水产', 'restriction_level': 'restricted',
             'reason': '鱿鱼胆固醇含量较高', 'alternative_ingredients': '无'},
            {'ingredient_name': '墨鱼', 'ingredient_category': '水产', 'restriction_level': 'restricted',
             'reason': '墨鱼胆固醇含量较高', 'alternative_ingredients': '无'},
        ],
        'restricted_nutrients': [
            {'nutrient_name': '胆固醇', 'max_daily': 200, 'max_per_meal': 70, 'unit': 'mg',
             'restriction_reason': '高胆固醇会加重动脉粥样硬化',
             'tips': '避免动物内脏、鱼子、蟹黄、猪脑等高胆固醇食物'},
            {'nutrient_name': '脂肪', 'max_daily': None, 'max_per_meal': None, 'unit': 'g',
             'restriction_reason': '控制总脂肪摄入，尤其是饱和脂肪和反式脂肪',
             'tips': '脂肪供能比20-30%，饱和脂肪<7%总能量'},
            {'nutrient_name': '饱和脂肪', 'max_daily': None, 'max_per_meal': None, 'unit': 'g',
             'restriction_reason': '饱和脂肪会升高LDL胆固醇',
             'tips': '选择不饱和脂肪酸，减少动物脂肪摄入'},
        ],
        'replacement_rules': [
            {'forbidden_ingredient': '动物内脏', 'forbidden_category': '肉类',
             'replacement_ingredient': '瘦肉、鱼类', 'replacement_recipe_tags': '低脂,高蛋白,清蒸',
             'priority': 10, 'replacement_reason': '动物内脏胆固醇极高，选择瘦肉和鱼类'},
            {'forbidden_ingredient': '肥肉', 'forbidden_category': '肉类',
             'replacement_ingredient': '瘦肉', 'replacement_recipe_tags': '低脂,瘦肉,清蒸',
             'priority': 9, 'replacement_reason': '肥肉饱和脂肪高，选择瘦肉'},
            {'forbidden_ingredient': '猪油', 'forbidden_category': '油脂',
             'replacement_ingredient': '橄榄油、茶籽油', 'replacement_recipe_tags': '橄榄油,茶籽油,健康脂肪',
             'priority': 8, 'replacement_reason': '猪油饱和脂肪高，选择不饱和脂肪酸'},
            {'forbidden_ingredient': '油炸', 'forbidden_category': '烹饪方式',
             'replacement_ingredient': '清蒸、水煮、凉拌', 'replacement_recipe_tags': '清蒸,水煮,凉拌,低脂',
             'priority': 7, 'replacement_reason': '油炸热量高，选择健康烹饪方式'},
        ]
    },
    {
        'condition_code': 'ckd',
        'condition_name': '慢性肾病',
        'category': '肾脏',
        'sort_order': 5,
        'description': '慢性肾病需要根据肾功能阶段调整蛋白质、钠、钾、磷的摄入。',
        'dietary_guidelines': '优质低蛋白饮食；限制钠摄入；根据肾功能调整钾和磷摄入；充足热量。',
        'key_restrictions': '高蛋白、高钠、高钾、高磷',
        'recommended_foods': '优质低蛋白食物（鸡蛋、牛奶、少量瘦肉）、低钠食物',
        'forbidden_ingredients': [
            {'ingredient_name': '黄豆', 'ingredient_category': '豆类', 'restriction_level': 'forbidden',
             'reason': '黄豆是非优质蛋白质，且含磷高', 'alternative_ingredients': '鸡蛋、牛奶'},
            {'ingredient_name': '黑豆', 'ingredient_category': '豆类', 'restriction_level': 'forbidden',
             'reason': '黑豆是非优质蛋白质', 'alternative_ingredients': '无'},
            {'ingredient_name': '赤豆', 'ingredient_category': '豆类', 'restriction_level': 'forbidden',
             'reason': '赤豆是非优质蛋白质', 'alternative_ingredients': '无'},
            {'ingredient_name': '绿豆', 'ingredient_category': '豆类', 'restriction_level': 'forbidden',
             'reason': '绿豆是非优质蛋白质', 'alternative_ingredients': '无'},
            {'ingredient_name': '花生', 'ingredient_category': '坚果', 'restriction_level': 'forbidden',
             'reason': '花生含磷高', 'alternative_ingredients': '无'},
            {'ingredient_name': '核桃', 'ingredient_category': '坚果', 'restriction_level': 'forbidden',
             'reason': '核桃含磷高', 'alternative_ingredients': '无'},
            {'ingredient_name': '杏仁', 'ingredient_category': '坚果', 'restriction_level': 'forbidden',
             'reason': '杏仁含磷高', 'alternative_ingredients': '无'},
            {'ingredient_name': '香蕉', 'ingredient_category': '水果', 'restriction_level': 'forbidden',
             'reason': '香蕉含钾高', 'alternative_ingredients': '苹果、梨'},
            {'ingredient_name': '橙子', 'ingredient_category': '水果', 'restriction_level': 'forbidden',
             'reason': '橙子含钾高', 'alternative_ingredients': '无'},
            {'ingredient_name': '橘子', 'ingredient_category': '水果', 'restriction_level': 'forbidden',
             'reason': '橘子含钾高', 'alternative_ingredients': '无'},
            {'ingredient_name': '柚子', 'ingredient_category': '水果', 'restriction_level': 'forbidden',
             'reason': '柚子含钾高', 'alternative_ingredients': '无'},
            {'ingredient_name': '猕猴桃', 'ingredient_category': '水果', 'restriction_level': 'forbidden',
             'reason': '猕猴桃含钾高', 'alternative_ingredients': '无'},
            {'ingredient_name': '土豆', 'ingredient_category': '蔬菜', 'restriction_level': 'forbidden',
             'reason': '土豆含钾高', 'alternative_ingredients': '冬瓜、丝瓜'},
            {'ingredient_name': '菠菜', 'ingredient_category': '蔬菜', 'restriction_level': 'forbidden',
             'reason': '菠菜含钾和草酸高', 'alternative_ingredients': '无'},
            {'ingredient_name': '香菇', 'ingredient_category': '蔬菜', 'restriction_level': 'forbidden',
             'reason': '香菇含钾和磷高', 'alternative_ingredients': '无'},
            {'ingredient_name': '紫菜', 'ingredient_category': '蔬菜', 'restriction_level': 'forbidden',
             'reason': '紫菜含钾和磷高', 'alternative_ingredients': '无'},
            {'ingredient_name': '海带', 'ingredient_category': '蔬菜', 'restriction_level': 'forbidden',
             'reason': '海带含钾和磷高', 'alternative_ingredients': '无'},
            {'ingredient_name': '酱油', 'ingredient_category': '调味品', 'restriction_level': 'forbidden',
             'reason': '酱油含钠和钾高', 'alternative_ingredients': '低钠酱油'},
            {'ingredient_name': '豆瓣酱', 'ingredient_category': '调味品', 'restriction_level': 'forbidden',
             'reason': '豆瓣酱含钠和钾高', 'alternative_ingredients': '无'},
            {'ingredient_name': '酱菜', 'ingredient_category': '腌制食品', 'restriction_level': 'forbidden',
             'reason': '酱菜含钠高', 'alternative_ingredients': '无'},
            {'ingredient_name': '罐头', 'ingredient_category': '加工食品', 'restriction_level': 'forbidden',
             'reason': '罐头含钠和磷高', 'alternative_ingredients': '无'},
            {'ingredient_name': '加工肉', 'ingredient_category': '加工食品', 'restriction_level': 'forbidden',
             'reason': '加工肉含钠和磷高', 'alternative_ingredients': '新鲜瘦肉'},
        ],
        'restricted_nutrients': [
            {'nutrient_name': '蛋白质', 'max_daily': None, 'max_per_meal': None, 'unit': 'g',
             'restriction_reason': '根据肾功能阶段调整蛋白质摄入量，选择优质蛋白质',
             'tips': '蛋白质0.6-0.8g/kg体重/天，优质蛋白质占50%以上'},
            {'nutrient_name': '钠', 'max_daily': 2000, 'max_per_meal': 600, 'unit': 'mg',
             'restriction_reason': '限制钠摄入，控制水肿和高血压',
             'tips': '每日食盐不超过3克，避免腌制食品'},
            {'nutrient_name': '钾', 'max_daily': 2000, 'max_per_meal': 700, 'unit': 'mg',
             'restriction_reason': '根据肾功能调整钾摄入，避免高钾血症',
             'tips': '避免香蕉、橙子、土豆等高钾食物'},
            {'nutrient_name': '磷', 'max_daily': 800, 'max_per_meal': 300, 'unit': 'mg',
             'restriction_reason': '限制磷摄入，避免高磷血症',
             'tips': '避免坚果、动物内脏、加工食品等高磷食物'},
        ],
        'replacement_rules': [
            {'forbidden_ingredient': '黄豆', 'forbidden_category': '豆类',
             'replacement_ingredient': '鸡蛋、牛奶', 'replacement_recipe_tags': '优质蛋白,低磷,蛋奶',
             'priority': 10, 'replacement_reason': '黄豆是非优质蛋白，鸡蛋牛奶是优质低蛋白来源'},
            {'forbidden_ingredient': '香蕉', 'forbidden_category': '水果',
             'replacement_ingredient': '苹果、梨', 'replacement_recipe_tags': '低钾,低磷,水果',
             'priority': 9, 'replacement_reason': '香蕉含钾高，选择低钾水果'},
            {'forbidden_ingredient': '土豆', 'forbidden_category': '蔬菜',
             'replacement_ingredient': '冬瓜、丝瓜', 'replacement_recipe_tags': '低钾,低磷,蔬菜',
             'priority': 8, 'replacement_reason': '土豆含钾高，选择低钾蔬菜'},
            {'forbidden_ingredient': '坚果', 'forbidden_category': '坚果',
             'replacement_ingredient': '无', 'replacement_recipe_tags': '',
             'priority': 7, 'replacement_reason': '坚果含磷高，肾病患者应避免'},
        ]
    }
]


def init_chronic_conditions():
    app = create_app()
    
    with app.app_context():
        print("开始初始化慢性疾病饮食规则数据...")
        
        existing_conditions = ChronicCondition.query.all()
        existing_codes = {c.condition_code for c in existing_conditions}
        
        new_conditions_count = 0
        updated_conditions_count = 0
        
        for condition_data in DEFAULT_CONDITIONS:
            condition_code = condition_data['condition_code']
            
            if condition_code in existing_codes:
                condition = ChronicCondition.query.filter_by(condition_code=condition_code).first()
                condition.condition_name = condition_data['condition_name']
                condition.category = condition_data['category']
                condition.sort_order = condition_data['sort_order']
                condition.description = condition_data['description']
                condition.dietary_guidelines = condition_data['dietary_guidelines']
                condition.key_restrictions = condition_data['key_restrictions']
                condition.recommended_foods = condition_data['recommended_foods']
                updated_conditions_count += 1
            else:
                condition = ChronicCondition(
                    condition_code=condition_code,
                    condition_name=condition_data['condition_name'],
                    category=condition_data['category'],
                    sort_order=condition_data['sort_order'],
                    description=condition_data['description'],
                    dietary_guidelines=condition_data['dietary_guidelines'],
                    key_restrictions=condition_data['key_restrictions'],
                    recommended_foods=condition_data['recommended_foods']
                )
                db.session.add(condition)
                new_conditions_count += 1
            
            db.session.flush()
            
            ForbiddenIngredient.query.filter_by(condition_id=condition.id).delete()
            
            for ing_data in condition_data.get('forbidden_ingredients', []):
                forbidden = ForbiddenIngredient(
                    condition_id=condition.id,
                    ingredient_name=ing_data['ingredient_name'],
                    ingredient_category=ing_data.get('ingredient_category'),
                    restriction_level=ing_data.get('restriction_level', 'forbidden'),
                    reason=ing_data.get('reason'),
                    alternative_ingredients=ing_data.get('alternative_ingredients')
                )
                db.session.add(forbidden)
            
            RestrictedNutrient.query.filter_by(condition_id=condition.id).delete()
            
            for nut_data in condition_data.get('restricted_nutrients', []):
                nutrient = RestrictedNutrient(
                    condition_id=condition.id,
                    nutrient_name=nut_data['nutrient_name'],
                    max_daily=nut_data.get('max_daily'),
                    max_per_meal=nut_data.get('max_per_meal'),
                    unit=nut_data.get('unit'),
                    restriction_reason=nut_data.get('restriction_reason'),
                    tips=nut_data.get('tips')
                )
                db.session.add(nutrient)
            
            ReplacementRule.query.filter_by(condition_id=condition.id).delete()
            
            for rule_data in condition_data.get('replacement_rules', []):
                rule = ReplacementRule(
                    condition_id=condition.id,
                    forbidden_ingredient=rule_data['forbidden_ingredient'],
                    forbidden_category=rule_data.get('forbidden_category'),
                    replacement_ingredient=rule_data['replacement_ingredient'],
                    replacement_recipe_tags=rule_data.get('replacement_recipe_tags'),
                    priority=rule_data.get('priority', 0),
                    replacement_reason=rule_data.get('replacement_reason')
                )
                db.session.add(rule)
        
        db.session.commit()
        
        print(f"初始化完成！")
        print(f"  - 新增条件: {new_conditions_count} 个")
        print(f"  - 更新条件: {updated_conditions_count} 个")
        print(f"  - 包含条件: {[c['condition_name'] for c in DEFAULT_CONDITIONS]}")


if __name__ == '__main__':
    from app import create_app
    init_chronic_conditions()
