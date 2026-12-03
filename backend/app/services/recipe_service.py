"""AI recipe suggestion service (OpenAI-compatible) with detailed prep/marinade/cook steps,
strict ml seasoning measurements, and Indesit 6-level hob heat guidance (levels 1-6)."""

import re
from typing import Dict, List, Tuple

from ..config import settings
from ..schemas import ItemResponse, RecipeIdea, RecipeSuggestResponse
from .ai_client import call_ai_json

# Built-in student-friendly detailed recipes (ml measurements + Indesit 1-6 hob levels)
LOCAL_RECIPES: List[Dict[str, object]] = [
    {
        "keywords": ["chicken", "鸡", "cream", "奶油", "mushroom", "蘑菇", "pasta", "意面"],
        "en": {
            "title": "One-Pan Creamy Chicken & Mushroom Pasta",
            "time_minutes": 25,
            "extra_ingredients": [
                "Pasta 100-120g",
                "Garlic 3 cloves (minced)",
                "Salt 5 ml + Black pepper 2.5 ml",
                "Cooking oil or melted butter 20 ml",
                "Pasta cooking water 80 ml",
            ],
            "prep_steps": [
                "Pat chicken breast dry with kitchen paper and slice across the grain into 1.5cm bite-size strips.",
                "Wipe mushrooms clean (do not soak) and slice 5mm thick; mince 3 cloves of garlic.",
                "Bring a pot of water + 5 ml salt to a boil on Level 6 for the pasta.",
            ],
            "marinade_steps": [
                "Toss chicken strips with 2.5 ml salt, 2.5 ml black pepper, and 5 ml oil; marinate 10 minutes while pasta water heats.",
            ],
            "steps": [
                "Boil pasta on Level 5 for 1 minute less than pack time; save 80 ml starchy pasta water before draining.",
                "Heat 15 ml oil in a wide pan on Level 5. Sear chicken in a single layer 2-3 min per side until golden and cooked through, then remove to a plate.",
                "Drop to Level 3, add garlic and mushrooms + 2.5 ml salt; saute 3-4 min until mushrooms brown and dry out.",
                "Drop to Level 2, pour in leftover cream + 60 ml pasta water, simmer 2 min until thickened, then toss in chicken and pasta for 1 min.",
            ],
            "leftover_tip": "Keeps in an airtight box in the fridge for 2-3 days; add 20 ml water before microwaving so the sauce stays silky.",
        },
        "zh": {
            "title": "一锅奶油蘑菇鸡肉意面",
            "time_minutes": 25,
            "extra_ingredients": [
                "意面 100–120g",
                "大蒜 3 瓣（切末）",
                "盐 5 ml + 黑胡椒粉 2.5 ml",
                "食用油 20 ml",
                "煮面水 80 ml",
            ],
            "prep_steps": [
                "鸡胸肉用厨房纸吸干表面水分，逆着纹理切成 1.5cm 宽的厚片或小块（更容易煎嫩）。",
                "蘑菇用湿厨房纸擦净切 5mm 厚片（别泡水以免出水多）；大蒜 3 瓣拍扁切末。",
                "另起一锅接足量水加 5 ml 盐，Indesit 电磁炉开 6 档 烧开准备煮意面。",
            ],
            "marinade_steps": [
                "鸡肉加 2.5 ml 盐、2.5 ml 黑胡椒粉、5 ml 食用油抓匀，静置腌制 10 分钟（正好趁这段时间煮意面）。",
            ],
            "steps": [
                "意面下沸水转 5 档 按包装少煮 1 分钟，捞出前留 80 ml 煮面水备用。",
                "平底锅开 5 档 烧热 15 ml 油，鸡肉平铺进去先别急着翻，每面煎 2–3 分钟至表面微焦熟透后盛出。",
                "调到 3 档 用底油下蒜末炒香 15 秒，倒入蘑菇加 2.5 ml 盐炒 3–4 分钟，把蘑菇水分炒干至微黄。",
                "调到 2 档 倒入剩余淡奶油和 60 ml 煮面水咕嘟 2 分钟收浓，倒回鸡肉和意面翻拌 1 分钟挂满酱汁出锅。",
            ],
            "leftover_tip": "密封冷藏可放 2–3 天，微波复热时加 20 ml 清水搅匀，奶油酱就不干。",
        },
    },
    {
        "keywords": ["tomato", "番茄", "西红柿", "egg", "蛋"],
        "en": {
            "title": "Juicy Tomato & Egg Stir-Fry",
            "time_minutes": 12,
            "extra_ingredients": [
                "Spring onion 1 stalk",
                "Salt 2.5 ml + Sugar 2.5 ml",
                "Cooking oil 30 ml",
                "Warm water 45 ml",
            ],
            "prep_steps": [
                "Wash tomatoes and cut into bite-size wedges (keep the juice).",
                "Chop spring onion, separating white stems from green tops.",
            ],
            "marinade_steps": [
                "Beat 3 eggs in a bowl with 1.25 ml salt and 15 ml warm water (keeps the scrambled eggs fluffy and tender).",
            ],
            "steps": [
                "Heat 20 ml oil on Level 5 until hot. Pour in eggs, wait 10 seconds for edges to puff, gently fold 20 seconds until 80% set, and scoop out.",
                "Add 10 ml oil and spring onion whites on Level 3 for 10 seconds, then add tomatoes + 2.5 ml salt.",
                "Stir-fry and press tomatoes gently on Level 4 for 2-3 min until soft and saucy (add 30 ml warm water if dry).",
                "Add 2.5 ml sugar, return eggs, switch to Level 5 and toss 20 seconds, top with green spring onions and serve.",
            ],
            "leftover_tip": "Best eaten within 1-2 days in the fridge.",
        },
        "zh": {
            "title": "浓汁快手番茄炒蛋",
            "time_minutes": 12,
            "extra_ingredients": [
                "小葱 1 根（葱白葱绿分开）",
                "盐 3.75 ml + 白糖 2.5 ml",
                "食用油 30 ml",
                "温水 45 ml",
            ],
            "prep_steps": [
                "番茄洗净去蒂切滚刀块（切出来的汁水留着别倒）。",
                "小葱洗净切葱花，葱白和葱绿分开放。",
            ],
            "marinade_steps": [
                "碗里打入 3 个鸡蛋，加 1.25 ml 盐和 15 ml 温水充分搅散（加水炒出来的蛋更蓬松嫩滑）。",
            ],
            "steps": [
                "热锅倒 20 ml 油，开 5 档 烧热，倒入蛋液静置 10 秒等边缘鼓起，用铲子轻推炒 20 秒至八分熟立刻盛出。",
                "锅里补 10 ml 油，调 3 档 下葱白爆香 10 秒，倒入番茄块和 2.5 ml 盐翻炒。",
                "调 4 档 翻炒并拿铲子轻轻压番茄 2–3 分钟炒出浓红汁水（太干就补 30 ml 温水）。",
                "加 2.5 ml 白糖中和酸味，倒回鸡蛋开 5 档 翻拌 20 秒让蛋吸饱汤汁，撒葱绿出锅。",
            ],
            "leftover_tip": "冷藏建议 1–2 天内吃完。",
        },
    },
    {
        "keywords": ["chicken", "鸡", "potato", "土豆", "onion", "洋葱", "curry", "咖喱", "beef", "牛"],
        "en": {
            "title": "One-Pot Japanese / Irish Curry Pot",
            "time_minutes": 30,
            "extra_ingredients": [
                "Curry blocks (2-3 cubes) or 30 ml curry paste",
                "Boiling water 450 ml",
                "Cooking oil 15 ml",
                "Soy sauce 5 ml + Black pepper 2.5 ml",
            ],
            "prep_steps": [
                "Cut chicken or beef into 2.5cm cubes and pat dry.",
                "Peel potatoes and cut into 3cm chunks (soak in water 5 min to rinse excess starch); slice onion into strips.",
            ],
            "marinade_steps": [
                "Toss meat cubes with 5 ml soy sauce and 2.5 ml black pepper for 8-10 minutes.",
            ],
            "steps": [
                "Heat 15 ml oil on Level 3. Saute sliced onions 4-5 min until soft and lightly golden.",
                "Raise to Level 5, add meat cubes and sear 3 min until surface changes color.",
                "Add drained potato chunks and 450 ml boiling water. Bring to a simmer, cover, and drop to Level 2-3 for 15 min until potatoes pierce easily with a fork.",
                "Drop to Level 1, dissolve curry blocks/paste completely, then cook uncovered on Level 2 for 3-4 min stirring frequently until glossy and thick.",
            ],
            "leftover_tip": "Curry keeps great in the fridge for 3 days and freezes up to 2 months.",
        },
        "zh": {
            "title": "一锅浓香咖喱鸡/牛肉土豆锅",
            "time_minutes": 30,
            "extra_ingredients": [
                "咖喱块 2–3 块（或咖喱酱 30 ml）",
                "开水 450 ml",
                "食用油 15 ml",
                "生抽 5 ml + 黑胡椒粉 2.5 ml",
            ],
            "prep_steps": [
                "鸡肉或牛肉切成 2.5cm 见方的小块，厨房纸吸干血水。",
                "土豆去皮切 3cm 滚刀块，用清水泡 5 分钟洗去多余淀粉防粘锅；洋葱切丝或小块。",
            ],
            "marinade_steps": [
                "肉块加 5 ml 生抽、5 ml 料酒（没有可省）、2.5 ml 黑胡椒粉抓匀腌制 10 分钟去腥增香。",
            ],
            "steps": [
                "锅热倒 15 ml 油，开 3 档 先炒洋葱 4–5 分钟至变软发甜、边缘微黄。",
                "调到 5 档 倒入腌好的肉块，翻炒 3 分钟至表面全部变色微焦。",
                "下沥干的土豆块翻炒 1 分钟，倒入 450 ml 开水刚好没过食材，烧沸后盖盖调 2–3 档 炖 15 分钟至筷子轻松扎透土豆。",
                "调到 1 档 放入咖喱块搅匀至完全融化，再开 2 档 不停搅拌熬 3–4 分钟至汤汁浓稠挂勺即可。",
            ],
            "leftover_tip": "非常适合备餐，冷藏可放 3 天，冷冻可存 2 个月。",
        },
    },
    {
        "keywords": ["beef", "牛", "broccoli", "西兰花", "pak choi", "青菜", "spinach", "菠菜", "pork", "猪"],
        "en": {
            "title": "Garlic Soy Stir-Fry Meat & Greens",
            "time_minutes": 18,
            "extra_ingredients": [
                "Soy sauce 22.5 ml + Oyster sauce 15 ml",
                "Cornstarch 5 ml + Water 45 ml",
                "Garlic 3 cloves (sliced)",
                "Cooking oil 30 ml",
            ],
            "prep_steps": [
                "Slice beef or pork thinly across the grain so it stays tender.",
                "Cut broccoli into small florets (or separate pak choi leaves) and blanch in boiling water on Level 6 for 60 seconds, then drain thoroughly.",
                "Slice 3 cloves of garlic.",
            ],
            "marinade_steps": [
                "Mix sliced meat with 15 ml soy sauce, 5 ml cornstarch, and 15 ml water; massage until absorbed, then seal with 5 ml oil and marinate 10 min.",
                "Mix the stir-fry sauce in a cup: 7.5 ml soy sauce + 15 ml oyster sauce + 30 ml water.",
            ],
            "steps": [
                "Heat 25 ml oil on Level 6. Spread meat slices and sear 1.5-2 min until just browned, then scoop out immediately.",
                "Drop to Level 3, fry garlic slices 15 seconds until fragrant.",
                "Raise to Level 6, toss in drained greens for 45 seconds, then return meat and pour in the mixed sauce.",
                "Stir-fry briskly on Level 6 for 30-45 seconds until sauce coats everything evenly, then plate immediately.",
            ],
            "leftover_tip": "Eat within 1-2 days in the fridge so leafy greens keep their color and crunch.",
        },
        "zh": {
            "title": "蒜蓉蚝油滑嫩肉片炒青菜",
            "time_minutes": 18,
            "extra_ingredients": [
                "生抽 22.5 ml + 蚝油 15 ml",
                "玉米淀粉 5 ml + 清水 45 ml",
                "大蒜 3 瓣（切片）",
                "食用油 30 ml",
            ],
            "prep_steps": [
                "牛肉或猪肉逆着纹路切成 2–3mm 薄片（顺纹切容易嚼不动）。",
                "西兰花掰成一口大小（或青菜洗净切段），烧一锅水开 6 档 沸腾后加 5 ml 油和 2.5 ml 盐，焯水 1 分钟捞出彻底沥干；蒜切薄片。",
            ],
            "marinade_steps": [
                "肉片加 15 ml 生抽、5 ml 淀粉、15 ml 清水抓匀至水分被吸干，再倒 5 ml 食用油拌匀锁水，腌制 10 分钟。",
                "调碗汁：7.5 ml 生抽 + 15 ml 蚝油 + 30 ml 清水搅匀备用（下锅不手忙脚乱）。",
            ],
            "steps": [
                "热锅倒 25 ml 油，开 6 档 烧热后下肉片快速滑散，翻炒 1.5–2 分钟至刚变色成熟立刻盛出（久炒会老）。",
                "调回 3 档 用余油爆香蒜片 15 秒。",
                "开回 6 档 倒入沥干的西兰花/青菜快炒 45 秒，倒回肉片并沿锅边淋入调好的碗汁。",
                "保持 6 档 翻炒 30–45 秒让酱汁裹匀挂亮立刻出锅。",
            ],
            "leftover_tip": "带绿叶菜建议 1–2 天内吃完。",
        },
    },
    {
        "keywords": ["salmon", "三文鱼", "fish", "鱼", "spinach", "菠菜", "broccoli", "西兰花", "mushroom", "蘑菇"],
        "en": {
            "title": "Crispy-Skin Pan-Seared Salmon & Garlic Greens",
            "time_minutes": 18,
            "extra_ingredients": [
                "Salt 2.5 ml + Black pepper 2.5 ml",
                "Garlic 2 cloves (minced)",
                "Lemon juice 10 ml or Soy/teriyaki sauce 15 ml",
                "Cooking oil 15 ml",
            ],
            "prep_steps": [
                "Blot salmon fillets completely dry with kitchen paper (dry skin = crispy skin and no splatter).",
                "Wash spinach/greens and shake dry; mince 2 cloves of garlic.",
            ],
            "marinade_steps": [
                "Coat all sides of salmon evenly with 2.5 ml salt and 2.5 ml black pepper; rest 5-10 min.",
            ],
            "steps": [
                "Heat 15 ml oil in a non-stick pan on Level 4. Place salmon skin-side down, press gently for 10 seconds so it stays flat, and sear undisturbed for 4 minutes.",
                "Flip carefully and cook on Level 3-4 for another 2-3 minutes until opaque halfway up the sides and flaky; transfer to a warm plate.",
                "Keep on Level 3, saute garlic 15 seconds in the same pan, then toss in spinach/greens with 1.25 ml salt for 1-2 minutes until just wilted.",
                "Plate greens beside salmon and drizzle with 10 ml lemon juice or 15 ml soy/teriyaki sauce.",
            ],
            "leftover_tip": "Cooked fish is best finished the next day (within 1 day in the fridge).",
        },
        "zh": {
            "title": "脆皮香煎三文鱼配蒜香时蔬",
            "time_minutes": 18,
            "extra_ingredients": [
                "盐 3.75 ml + 黑胡椒粉 2.5 ml",
                "大蒜 2 瓣（切末）",
                "柠檬汁 10 ml 或 生抽/照烧汁 15 ml",
                "食用油 15 ml",
            ],
            "prep_steps": [
                "三文鱼用厨房纸彻底吸干两面水分（表面干爽才不会溅油，鱼皮也能煎脆）。",
                "菠菜或西兰花洗净沥干；大蒜 2 瓣切末。",
            ],
            "marinade_steps": [
                "三文鱼两面均匀抹 2.5 ml 盐和 2.5 ml 黑胡椒粉，静置腌 5–10 分钟即可（鱼肉鲜嫩不需要重口腌）。",
            ],
            "steps": [
                "不粘锅开 4 档 加 15 ml 油，鱼皮朝下放入三文鱼，用铲子轻压 10 秒防卷曲，保持 4 档 别乱翻煎满 4 分钟至鱼皮金黄酥脆。",
                "小心翻面调 3–4 档 再煎 2–3 分钟，侧面看鱼肉变粉白、筷子轻拨能分层即熟，立刻盛盘防煎柴。",
                "不用洗锅，调 3 档 下蒜末炒香 15 秒，倒入菠菜或西兰花加 1.25 ml 盐翻炒 1–2 分钟至断生。",
                "时蔬摆在三文鱼旁，淋 10 ml 柠檬汁或 15 ml 照烧汁/生抽开吃。",
            ],
            "leftover_tip": "海鲜熟菜冷藏最好次日吃完（不超过 1 天）。",
        },
    },
    {
        "keywords": ["rice", "米饭", "egg", "蛋", "pork", "猪", "chicken", "鸡", "spinach", "菠菜", "onion", "洋葱"],
        "en": {
            "title": "Fridge-Clearance Wok Egg Fried Rice",
            "time_minutes": 15,
            "extra_ingredients": [
                "Cold cooked rice 1 large bowl",
                "Soy sauce 20 ml",
                "Spring onion 1 stalk + White pepper 1.25 ml",
                "Cooking oil 30 ml",
            ],
            "prep_steps": [
                "Dice any leftover meat and veg into small 1cm cubes so everything cooks evenly.",
                "Loosen cold cooked rice gently with a spoon so there are no big clumps; chop spring onion finely.",
            ],
            "marinade_steps": [
                "Beat 2 eggs with 1.25 ml salt; if using raw diced meat, toss it with 7.5 ml soy sauce and 1.25 ml pepper for 5 minutes.",
            ],
            "steps": [
                "Heat 15 ml oil on Level 5-6; stir-fry diced meat/veg 2 min until cooked through, then remove to a bowl.",
                "Add 15 ml oil on Level 5, scramble eggs 20 seconds until softly set, then immediately add loosened rice.",
                "Press and toss rice on Level 5 for 2-3 minutes until grains separate and lightly toast.",
                "Return diced fillings, drizzle 15-20 ml soy sauce around the hot pan edge, add 1.25 ml white pepper and spring onion, toss 30 seconds on Level 6 and serve.",
            ],
            "leftover_tip": "Do not reheat rice multiple times; finish within 1 day.",
        },
        "zh": {
            "title": "粒粒分明清冰箱蛋炒饭",
            "time_minutes": 15,
            "extra_ingredients": [
                "隔夜冷藏米饭 1 大碗",
                "生抽 20 ml",
                "葱花 1 根 + 白胡椒粉 1.25 ml",
                "食用油 30 ml",
            ],
            "prep_steps": [
                "把冰箱里要消耗的肉类和蔬菜全部切成 1cm 小丁（切小块才熟得快、和米饭搭）。",
                "冷米饭先用勺子大致压散，避免下锅结大块；小葱切葱花。",
            ],
            "marinade_steps": [
                "2 个鸡蛋打散加 1.25 ml 盐；如果用的是生肉丁，加 7.5 ml 生抽和 1.25 ml 胡椒粉抓匀腌 5 分钟。",
            ],
            "steps": [
                "热锅倒 15 ml 油开 5–6 档 把肉丁和配菜丁炒熟约 2 分钟，盛出备用。",
                "锅里再放 15 ml 油保持 5 档，下蛋液快速滑炒 20 秒刚凝固就立刻倒入冷米饭。",
                "保持 5 档 用铲背把米饭压散翻炒 2–3 分钟，炒到米粒蓬松跳动、表面微干香。",
                "倒回配菜丁，调 6 档 沿锅边淋入 15–20 ml 生抽激出锅气，撒 1.25 ml 白胡椒粉和葱花翻匀 30 秒出锅。",
            ],
            "leftover_tip": "炒饭建议当顿或次日吃完，避免反复加热米饭。",
        },
    },
    {
        "keywords": ["tofu", "豆腐", "mushroom", "蘑菇", "spinach", "菠菜", "tomato", "番茄", "egg", "蛋"],
        "en": {
            "title": "Warm Tofu, Mushroom & Greens Clear Soup",
            "time_minutes": 15,
            "extra_ingredients": [
                "Boiling water 650 ml",
                "Ginger 2 slices or garlic 2 cloves",
                "Salt 3.75 ml + White pepper 1.25 ml",
                "Cooking oil 5 ml + Sesame oil 2.5 ml",
            ],
            "prep_steps": [
                "Drain tofu and cut into 2cm cubes; slice mushrooms or tomatoes; wash leafy greens.",
                "Slice ginger or smash garlic; beat 1 egg if adding egg ribbons.",
            ],
            "marinade_steps": [
                "No marinating needed — season at the end so tofu and mushrooms stay clean and sweet.",
            ],
            "steps": [
                "Heat 5 ml oil on Level 3, saute ginger/garlic 15 seconds, then stir-fry mushrooms or tomatoes on Level 4 for 2 minutes until fragrant.",
                "Pour in 650 ml boiling water and gently slide in tofu cubes; bring to boil on Level 5 then drop to Level 3 covered for 5-6 minutes.",
                "Drop in leafy greens for 45 seconds; if adding egg, drop to Level 2 and slowly drizzle beaten egg in.",
                "Turn hob off (Level 0), add 3.75 ml salt, 1.25 ml white pepper, and 2.5 ml sesame oil.",
            ],
            "leftover_tip": "Soup keeps in the fridge for 2-3 days; reheat to a rolling boil.",
        },
        "zh": {
            "title": "鲜掉眉鲜菇豆腐时蔬汤",
            "time_minutes": 15,
            "extra_ingredients": [
                "开水 650 ml",
                "姜 2 片 或 蒜 2 瓣",
                "盐 3.75 ml + 白胡椒粉 1.25 ml",
                "食用油 5 ml + 香油 2.5 ml",
            ],
            "prep_steps": [
                "豆腐控水切 2cm 小块；蘑菇切片或番茄切块；青菜洗净沥干。",
                "切 2 片姜丝或蒜末；如果想加蛋花提前打散 1 个鸡蛋。",
            ],
            "marinade_steps": [
                "清汤类无需腌制，出锅前统一按毫升加盐和白胡椒粉最鲜甜。",
            ],
            "steps": [
                "锅里放 5 ml 油开 3 档 爆香姜丝/蒜末 15 秒，下蘑菇或番茄调 4 档 炒软出香约 2 分钟。",
                "直接冲入 650 ml 开水，轻轻推入豆腐块，开 5 档 烧滚后盖盖转 3 档 煮 5–6 分钟让汤变鲜。",
                "丢入青菜烫 45 秒；如果加鸡蛋就调到 2 档 沿着筷子细细淋入蛋液等 10 秒成形。",
                "关火（0 档）加 3.75 ml 盐、1.25 ml 白胡椒粉和 2.5 ml 香油搅匀即可喝。",
            ],
            "leftover_tip": "放凉密封冷藏可存 2–3 天，复热需彻底煮沸。",
        },
    },
    {
        "keywords": ["bread", "吐司", "贝果", "bagel", "egg", "蛋", "milk", "奶", "tomato", "番茄", "spinach", "菠菜"],
        "en": {
            "title": "10-Min Soft Scrambled Egg & Greens Toast Melt",
            "time_minutes": 10,
            "extra_ingredients": [
                "Cooking oil or melted butter 15 ml",
                "Fresh milk 30 ml",
                "Salt 1.25 ml + Black pepper 1.25 ml",
                "Cheese slice (optional)",
            ],
            "prep_steps": [
                "Slice bagels in half (or grab 2 bread slices) and chop tomatoes/spinach into small pieces.",
            ],
            "marinade_steps": [
                "Whisk 2-3 eggs with 30 ml fresh milk and 1.25 ml salt for ultra-creamy cafe-style eggs.",
            ],
            "steps": [
                "Toast bread/bagel in a toaster or dry pan on Level 3 for 2 minutes until crisp.",
                "Saute tomatoes and spinach in 7.5 ml oil on Level 4 for 1-2 minutes until tender, then scoop out.",
                "Drop to Level 2, add remaining 7.5 ml oil, pour in egg-milk mixture and fold slowly for 1-2 minutes until softly set and glossy.",
                "Pile greens and creamy eggs onto warm toast, sprinkle 1.25 ml black pepper and eat hot.",
            ],
            "leftover_tip": "Best eaten fresh; freeze extra bread slices right away so they do not mould.",
        },
        "zh": {
            "title": "10 分钟早午餐滑蛋时蔬吐司/贝果",
            "time_minutes": 10,
            "extra_ingredients": [
                "食用油或黄油 15 ml",
                "鲜牛奶 30 ml",
                "盐 1.25 ml + 黑胡椒粉 1.25 ml",
                "芝士片（可选）",
            ],
            "prep_steps": [
                "贝果对半切开（或准备 2 片吐司）；番茄切小丁、菠菜洗净控干。",
            ],
            "marinade_steps": [
                "碗里打 2–3 个鸡蛋，加入 30 ml 牛奶和 1.25 ml 盐充分搅匀（牛奶能让滑蛋像咖啡馆一样嫩）。",
            ],
            "steps": [
                "吐司或贝果放烤面包机，或平底锅开 3 档 干烙 2 分钟至微脆。",
                "锅放 7.5 ml 油开 4 档 把番茄丁和菠菜炒软约 1–2 分钟盛出。",
                "调到 2 档 放剩下 7.5 ml 油，倒入牛奶蛋液，全程 2 档 用铲子从边缘往中间慢慢推折 1–2 分钟，表面还带一点湿润光泽就立刻关火。",
                "把时蔬和嫩滑蛋堆到热吐司上，撒 1.25 ml 黑胡椒趁热吃。",
            ],
            "leftover_tip": "吐司现吃最好；吃不完的整袋面包建议直接转冷冻保存。",
        },
    },
]


USER_PANTRY_ZH = (
    "生抽、老抽、蚝油、豆瓣酱、料酒、醋、黑胡椒粉、白胡椒粉、"
    "孜然粉、香叶、玉米淀粉、植物油、橄榄油、盐、糖、清水"
)

USER_PANTRY_EN = (
    "light soy sauce, dark soy sauce, oyster sauce, doubanjiang (chili bean paste), "
    "cooking wine, vinegar, black pepper, white pepper, cumin powder, bay leaves, "
    "cornstarch, vegetable oil, olive oil, salt, sugar, water"
)


def _build_copy_prompt(
    items: List[ItemResponse],
    language: str,
    preference: str,
    avoided_recent_dishes: List[str],
) -> str:
    item_lines = [
        f"- {item.name} ({item.storage_zone}, {item.item_state}, {item.portion} left, expires {item.expiry_date}, {item.days_left}d left)"
        for item in items
    ]
    joined = "\n".join(item_lines) if item_lines else "- (no items selected)"
    pref = preference.strip()

    if language == "zh":
        avoid_line = (
            f"\n最近一周已经做过这些菜，请尽量避开、不要重复推荐：{', '.join(avoided_recent_dishes)}"
            if avoided_recent_dishes
            else ""
        )
        extra = f"\n口味/时间要求：{pref}" if pref else ""
        return (
            "我人在爱尔兰，家里只有按毫升（ml）标刻度的量勺，炉灶是 Indesit 6 档电磁炉（1–6 档）。\n"
            f"我家里常备的调料只有：{USER_PANTRY_ZH}。\n"
            "目前冰箱与冷冻室里有这些食材（优先消耗剩余天数最少的）：\n"
            f"{joined}{avoid_line}{extra}\n"
            "请严格遵守以下要求推荐 3 道菜：\n"
            "- 只能使用上面列出的已有食材和我家里常备的调料，绝对不要要求我没有的主食材、酱汁或香料；\n"
            "- 所有调料、油、水全部用毫升（ml）标清（如 2.5 ml / 5 ml / 15 ml，不要写“几勺/适量”）；\n"
            "- 每一步火候直接写明 Indesit 几档（1–2 档小火，3–4 档中火，5–6 档大火）；\n"
            "- 明确拆成：1) 备菜（切法/解冻或直接下锅/焯水）；2) 腌肉或调碗汁（精确 ml 和腌几分钟）；"
            "3) 下锅炒菜/烹调（档位、分钟数、熟度判断）；4) 做好后冷藏可放几天。"
        )

    avoid_line = (
        f"\nDishes I already cooked in the last 7 days (avoid repeating these): {', '.join(avoided_recent_dishes)}"
        if avoided_recent_dishes
        else ""
    )
    extra = f"\nExtra preference: {pref}" if pref else ""
    return (
        "I am cooking at home in Ireland. I only have ml measuring spoons and cook on a 6-level Indesit hob (levels 1-6).\n"
        f"Seasonings I have on hand (ONLY use these): {USER_PANTRY_EN}.\n"
        "Ingredients currently in my fridge & freezer (prioritize soonest expiry):\n"
        f"{joined}{avoid_line}{extra}\n"
        "Suggest 3 practical recipes with these strict rules:\n"
        "- ONLY use the listed kitchen ingredients and seasonings I have on hand. Do NOT require any missing meats, veggies, sauces, or spices.\n"
        "- Give ALL seasonings, oil, and liquids strictly in ml (e.g., 2.5 ml, 5 ml, 15 ml — never tbsp/tsp).\n"
        "- Specify exact Indesit hob levels (Level 1-2 low, Level 3-4 medium, Level 5-6 high) on every cooking step.\n"
        "- Split into: 1) Prep, 2) Marinade / Sauce mix (exact ml & minutes), 3) Cooking (hob level, minutes, doneness cue), 4) Leftover fridge days."
    )


def _matches_recent_dish(title_en: str, title_zh: str, recent_dishes: List[str]) -> bool:
    if not recent_dishes:
        return False
    t_en = title_en.lower()
    t_zh = title_zh.lower()
    for dish in recent_dishes:
        d = dish.strip().lower()
        if not d:
            continue
        if d in t_en or d in t_zh or t_en in d or t_zh in d:
            return True
        tokens = [w for w in re.split(r"[\s,/&+-]+", d) if len(w) >= 4]
        if tokens and any(tok in t_en for tok in tokens):
            return True
    return False


def _local_fallback_recipes(
    items: List[ItemResponse], language: str, avoided_recent_dishes: List[str]
) -> List[RecipeIdea]:
    scored: List[Tuple[int, List[str], Dict[str, object]]] = []

    for recipe in LOCAL_RECIPES:
        keywords = [kw.lower() for kw in recipe["keywords"]]  # type: ignore[index]
        matched_names: List[str] = []
        score = 0
        for item in items:
            haystack = f"{item.name} {item.category}".lower()
            if any(kw in haystack for kw in keywords):
                matched_names.append(item.name)
                urgency_bonus = 3 if item.days_left <= 2 else 1
                score += urgency_bonus

        title_en = recipe["en"]["title"]  # type: ignore[index]
        title_zh = recipe["zh"]["title"]  # type: ignore[index]
        if _matches_recent_dish(title_en, title_zh, avoided_recent_dishes):
            score -= 10

        scored.append((score, matched_names, recipe))

    scored.sort(key=lambda entry: entry[0], reverse=True)
    top_entries = scored[:3]

    ideas: List[RecipeIdea] = []
    for _, matched_names, recipe in top_entries:
        localized = recipe["zh" if language == "zh" else "en"]  # type: ignore[index]
        used = matched_names if matched_names else [i.name for i in items[:2]]
        ideas.append(
            RecipeIdea(
                title=localized["title"],
                time_minutes=localized["time_minutes"],
                used_ingredients=used,
                extra_ingredients=localized["extra_ingredients"],
                prep_steps=localized.get("prep_steps", []),
                marinade_steps=localized.get("marinade_steps", []),
                steps=localized["steps"],
                leftover_tip=localized["leftover_tip"],
            )
        )
    return ideas


async def _call_ai_recipes(
    items: List[ItemResponse],
    language: str,
    preference: str,
    avoided_recent_dishes: List[str],
) -> Tuple[List[RecipeIdea], str]:
    lang_instruction = (
        "Respond strictly in Simplified Chinese (简体中文)."
        if language == "zh"
        else "Respond strictly in clear, practical English."
    )
    user_prompt = _build_copy_prompt(items, language, preference, avoided_recent_dishes)
    system_prompt = (
        "You are a hands-on home-cooking coach helping a student in Ireland cook ONLY with what they already have. "
        f"{lang_instruction} "
        "CRITICAL KITCHEN CONSTRAINTS: "
        f"1) STRICT INVENTORY & PANTRY ONLY: You may ONLY use the fridge/freezer ingredients listed by the user plus their exact pantry seasonings ({USER_PANTRY_EN}). "
        "NEVER introduce missing main ingredients, missing sauces (no fish sauce, mirin, teriyaki, butter, cheese, cream, sesame oil unless listed in the user's fridge items!), or missing spices. "
        "2) The user ONLY has milliliter (ml) measuring spoons. Express EVERY seasoning, sauce, oil, salt, sugar, starch, and water amount strictly in ml (e.g., 1.25 ml, 2.5 ml, 5 ml, 15 ml, 30 ml; bay leaves can be counted by piece e.g. '1-2片'). NEVER use 'tbsp', 'tsp', '勺', or vague 'pinch/适量'. "
        "3) The user cooks on a 6-level Indesit electric/induction hob (levels 1 to 6: 1-2 low/simmer, 3-4 medium, 5-6 high/sear). Specify the exact hob level (e.g. '3 档' / 'Level 3', '5-6 档' / 'Level 5-6') on EVERY cooking step. "
        "4) Do NOT suggest dishes the user already cooked in the last 7 days if listed. "
        "5) Prioritize expiring fridge items first, and freely combine with the user's frozen items (like frozen shrimp/veg/aromatics) when helpful. "
        "Return ONLY valid JSON with this exact shape: "
        '{"recipes": [{"title": "...", "time_minutes": 20, '
        '"used_ingredients": ["..."], "extra_ingredients": ["生抽 15 ml", "蚝油 10 ml", "植物油 20 ml"], '
        '"prep_steps": ["concrete prep step 1", "prep step 2"], '
        '"marinade_steps": ["concrete marinade or sauce bowl step with exact ml amounts and minutes"], '
        '"steps": ["cooking step 1 with Indesit hob level (1-6) and exact minutes", "step 2", "step 3", "step 4"], '
        '"leftover_tip": "..."}]}.'
    )

    parsed, used_model = await call_ai_json(
        system_prompt=system_prompt,
        user_prompt=user_prompt,
        temperature=0.6,
        timeout=45.0,
    )
    raw_recipes = parsed.get("recipes", [])

    ideas: List[RecipeIdea] = []
    for entry in raw_recipes[:3]:
        ideas.append(
            RecipeIdea(
                title=str(entry.get("title", "Quick Meal")),
                time_minutes=int(entry.get("time_minutes", 20)),
                used_ingredients=[str(x) for x in entry.get("used_ingredients", [])],
                extra_ingredients=[str(x) for x in entry.get("extra_ingredients", [])],
                prep_steps=[str(x) for x in entry.get("prep_steps", [])],
                marinade_steps=[str(x) for x in entry.get("marinade_steps", [])],
                steps=[str(x) for x in entry.get("steps", [])],
                leftover_tip=str(entry.get("leftover_tip", "")),
            )
        )
    if not ideas:
        raise ValueError("AI returned an empty recipe list.")
    return ideas, used_model


async def suggest_recipes(
    items: List[ItemResponse],
    language: str,
    preference: str,
    avoided_recent_dishes: List[str],
) -> RecipeSuggestResponse:
    copy_prompt = _build_copy_prompt(items, language, preference, avoided_recent_dishes)
    selected_names = [item.name for item in items]

    if not settings.ai_api_key:
        notice = (
            "未检测到 AI_API_KEY，当前使用本地详细菜谱（已按 ml 量勺 + Indesit 1–6 档位标注，并避开近 7 天做过的菜）。填入 Gemini Key 后启用 AI 实时定制。"
            if language == "zh"
            else "No AI_API_KEY configured yet — showing detailed local recipes (ml spoons + Indesit 1-6 hob levels, avoiding recent 7-day dishes)."
        )
        return RecipeSuggestResponse(
            mode="local_fallback",
            notice=notice,
            selected_ingredients=selected_names,
            avoided_recent_dishes=avoided_recent_dishes,
            recipes=_local_fallback_recipes(items, language, avoided_recent_dishes),
            copy_prompt=copy_prompt,
        )

    try:
        ai_recipes, used_model = await _call_ai_recipes(
            items, language, preference, avoided_recent_dishes
        )
        notice = (
            f"已通过 AI（{used_model}）按 ml 量勺与 Indesit 1–6 档位生成完整步骤，并避开近 7 天做过的菜。"
            if language == "zh"
            else f"Generated detailed ml + Indesit 1-6 hob recipes live with AI ({used_model}), avoiding recent dishes."
        )
        return RecipeSuggestResponse(
            mode="ai",
            notice=notice,
            selected_ingredients=selected_names,
            avoided_recent_dishes=avoided_recent_dishes,
            recipes=ai_recipes,
            copy_prompt=copy_prompt,
        )
    except Exception as exc:
        reason = str(exc)
        notice = (
            f"AI 接口调用失败（{reason}），已自动降级为本地详细菜谱（ml 量勺 + Indesit 1–6 档）。"
            if language == "zh"
            else f"AI request failed ({reason}) — fell back to detailed local recipes (ml + Indesit 1-6 hob)."
        )
        return RecipeSuggestResponse(
            mode="local_fallback",
            notice=notice,
            selected_ingredients=selected_names,
            avoided_recent_dishes=avoided_recent_dishes,
            recipes=_local_fallback_recipes(items, language, avoided_recent_dishes),
            copy_prompt=copy_prompt,
        )
