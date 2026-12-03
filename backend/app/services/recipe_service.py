"""AI recipe suggestion service (OpenAI-compatible) with detailed prep/marinade/cook steps
and built-in local fallback."""

import json
import re
from typing import Dict, List, Tuple
import httpx

from ..config import settings
from ..schemas import ItemResponse, RecipeIdea, RecipeSuggestResponse

# Built-in student-friendly detailed recipes for offline / no-API-key fallback
LOCAL_RECIPES: List[Dict[str, object]] = [
    {
        "keywords": ["chicken", "鸡", "cream", "奶油", "mushroom", "蘑菇", "pasta", "意面"],
        "en": {
            "title": "One-Pan Creamy Chicken & Mushroom Pasta",
            "time_minutes": 25,
            "extra_ingredients": [
                "Pasta 100-120g",
                "Garlic 3 cloves (minced)",
                "Salt 1 tsp + Black pepper 1/2 tsp",
                "Olive oil or butter 1.5 tbsp",
                "Soy sauce or paprika (optional, 1/2 tsp)",
            ],
            "prep_steps": [
                "Pat chicken breast dry with kitchen paper and slice across the grain into 1.5cm bite-size strips.",
                "Wipe mushrooms clean (do not soak) and slice 5mm thick; mince 3 cloves of garlic.",
                "Bring a pot of salted water to a rolling boil for the pasta.",
            ],
            "marinade_steps": [
                "Toss chicken strips with 1/2 tsp salt, 1/2 tsp black pepper, and 1 tsp olive oil; let sit 10 minutes while pasta water boils.",
            ],
            "steps": [
                "Cook pasta 1 minute less than package directions; scoop out half a mug of starchy pasta water before draining.",
                "Heat 1 tbsp oil in a wide pan over medium-high heat. Sear chicken in a single layer 2-3 min per side until golden and cooked through, then transfer to a plate.",
                "Lower to medium heat, add garlic and mushrooms with a pinch of salt; saute 3-4 min until mushrooms brown and release moisture.",
                "Pour in leftover cream + 3-4 tbsp pasta water, simmer gently 2 min until thickened, then return chicken and pasta to coat evenly for 1 min.",
            ],
            "leftover_tip": "Keeps in an airtight box in the fridge for 2-3 days; add 1-2 tbsp water before microwaving so the cream sauce stays silky.",
        },
        "zh": {
            "title": "一锅奶油蘑菇鸡肉意面",
            "time_minutes": 25,
            "extra_ingredients": [
                "意面 100–120g",
                "大蒜 3 瓣（切末）",
                "盐 1 小勺 + 黑胡椒半小勺",
                "橄榄油或黄油 1.5 勺",
                "煮面水 半碗",
            ],
            "prep_steps": [
                "鸡胸肉用厨房纸吸干表面水分，逆着纹理切成 1.5cm 宽的厚片或小块（更容易煎嫩）。",
                "蘑菇用湿厨房纸擦净切 5mm 厚片（别泡水以免出水多）；大蒜 3 瓣拍扁切末。",
                "另起一锅接足量水加 1 小勺盐烧开准备煮意面。",
            ],
            "marinade_steps": [
                "鸡肉加半小勺盐、半小勺黑胡椒粉、1 小勺食用油抓匀，静置腌制 10 分钟（正好趁这段时间煮意面）。",
            ],
            "steps": [
                "意面下沸水按包装少煮 1 分钟（带一点硬芯），捞出前盛半碗煮面水备用。",
                "平底锅中大火烧热 1 勺油，鸡肉平铺进去先别急着翻，每面煎 2–3 分钟至表面微焦熟透后盛出。",
                "转中火用锅底余油下蒜末炒香 15 秒，倒入蘑菇加一撮盐中火炒 3–4 分钟，把蘑菇水分炒干并微黄。",
                "转小火倒入剩余淡奶油和 3–4 勺煮面水咕嘟 2 分钟收浓，倒回鸡肉和意面翻拌 1 分钟挂满酱汁，撒黑胡椒出锅。",
            ],
            "leftover_tip": "密封冷藏可放 2–3 天，微波复热时加 1–2 勺清水搅匀，奶油酱就不干。",
        },
    },
    {
        "keywords": ["tomato", "番茄", "西红柿", "egg", "蛋"],
        "en": {
            "title": "Juicy Tomato & Egg Stir-Fry",
            "time_minutes": 12,
            "extra_ingredients": [
                "Spring onion 1 stalk",
                "Salt 1/2 tsp + Sugar 1/2 tsp",
                "Cooking oil 2 tbsp",
                "Warm water 2 tbsp",
            ],
            "prep_steps": [
                "Wash tomatoes and cut into bite-size wedges (keep the juice).",
                "Chop spring onion, separating white stems from green tops.",
            ],
            "marinade_steps": [
                "Beat 3 eggs in a bowl with a small pinch of salt and 1 tbsp warm water (keeps the scrambled eggs fluffy and tender).",
            ],
            "steps": [
                "Heat 1.5 tbsp oil over medium-high heat until shimmering. Pour in eggs, wait 10 seconds for edges to puff, gently fold 20 seconds until 80% set, and scoop out.",
                "Add 1/2 tbsp oil and spring onion whites over medium heat for 10 seconds, then add tomatoes + 1/2 tsp salt.",
                "Stir-fry and press tomatoes gently for 2-3 min until soft and saucy (add 2 tbsp warm water if dry).",
                "Add 1/2 tsp sugar to balance acidity, return eggs, toss 20 seconds over high heat, top with green spring onions and serve.",
            ],
            "leftover_tip": "Best eaten within 1-2 days in the fridge.",
        },
        "zh": {
            "title": "浓汁快手番茄炒蛋",
            "time_minutes": 12,
            "extra_ingredients": [
                "小葱 1 根（葱白葱绿分开）",
                "盐 半小勺 + 白糖 半小勺",
                "食用油 2 勺",
                "温水 2 勺",
            ],
            "prep_steps": [
                "番茄洗净去蒂切滚刀块（切出来的汁水留着别倒）。",
                "小葱洗净切葱花，葱白和葱绿分开放。",
            ],
            "marinade_steps": [
                "碗里打入 3 个鸡蛋，加一小撮盐和 1 勺温水充分搅散（加少许水炒出来的蛋更蓬松嫩滑）。",
            ],
            "steps": [
                "热锅倒 1.5 勺油，中大火烧到微微冒烟，倒入蛋液静置 10 秒等边缘鼓起，用铲子轻推炒 20 秒至八分熟立刻盛出。",
                "锅里补半勺油，转中火下葱白爆香 10 秒，倒入番茄块和半小勺盐翻炒。",
                "中火翻炒并拿铲子轻轻压番茄 2–3 分钟炒出浓红汁水（太干就补 2 勺温水）。",
                "加半小勺白糖中和酸味，倒回鸡蛋大火翻拌 20 秒让蛋吸饱汤汁，撒葱绿出锅。",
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
                "Curry blocks (2-3 cubes) or 2 tbsp curry paste",
                "Water 450ml",
                "Cooking oil 1 tbsp",
                "Soy sauce 1 tsp + Black pepper",
            ],
            "prep_steps": [
                "Cut chicken or beef into 2.5cm cubes and pat dry.",
                "Peel potatoes and cut into 3cm chunks (soak in water 5 min to rinse excess starch); slice onion into strips.",
            ],
            "marinade_steps": [
                "Toss meat cubes with 1 tsp soy sauce and a pinch of black pepper for 8-10 minutes.",
            ],
            "steps": [
                "Heat 1 tbsp oil over medium heat. Saute sliced onions 4-5 min until soft and lightly golden.",
                "Raise to medium-high, add meat cubes and sear 3 min until surface changes color.",
                "Add drained potato chunks and 450ml boiling water (just covering ingredients). Simmer covered on medium-low for 15 min until potatoes pierce easily with a fork.",
                "Turn heat to lowest setting, dissolve curry blocks/paste completely, then simmer uncovered 3-4 min stirring frequently until glossy and thick.",
            ],
            "leftover_tip": "Curry keeps great in the fridge for 3 days and freezes up to 2 months.",
        },
        "zh": {
            "title": "一锅浓香咖喱鸡/牛肉土豆锅",
            "time_minutes": 30,
            "extra_ingredients": [
                "咖喱块 2–3 块（或咖喱酱 2 大勺）",
                "开水 450ml",
                "食用油 1 勺",
                "生抽 1 小勺 + 黑胡椒少许",
            ],
            "prep_steps": [
                "鸡肉或牛肉切成 2.5cm 见方的小块，厨房纸吸干血水。",
                "土豆去皮切 3cm 滚刀块，用清水泡 5 分钟洗去多余淀粉防粘锅；洋葱切丝或小块。",
            ],
            "marinade_steps": [
                "肉块加 1 小勺生抽、半勺料酒（没有可省）、少许黑胡椒抓匀腌制 10 分钟去腥增香。",
            ],
            "steps": [
                "锅热倒 1 勺油，中火先炒洋葱 4–5 分钟至变软发甜、边缘微黄。",
                "转中大火倒入腌好的肉块，翻炒 3 分钟至表面全部变色微焦。",
                "下沥干的土豆块翻炒 1 分钟，倒入 450ml 开水刚好没过食材，盖盖中小火炖 15 分钟至筷子能轻松扎透土豆。",
                "关火或调最小火放入咖喱块搅匀至完全融化，再开小火不停搅拌熬 3–4 分钟至汤汁浓稠挂勺即可。",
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
                "Soy sauce 1.5 tbsp + Oyster sauce 1 tbsp",
                "Cornstarch 1 tsp + Water 2 tbsp",
                "Garlic 3 cloves (sliced)",
                "Cooking oil 2 tbsp",
            ],
            "prep_steps": [
                "Slice beef or pork thinly across the grain so it stays tender.",
                "Cut broccoli into small florets (or separate pak choi leaves) and blanch in boiling salted water for 60 seconds, then drain thoroughly.",
                "Slice 3 cloves of garlic.",
            ],
            "marinade_steps": [
                "Mix sliced meat with 1 tbsp soy sauce, 1 tsp cornstarch, and 1 tbsp water; massage until absorbed, then seal with 1 tsp oil and marinate 10 min.",
                "Stir 1/2 tbsp soy sauce + 1 tbsp oyster sauce + 2 tbsp water in a small cup as the stir-fry sauce.",
            ],
            "steps": [
                "Heat 1.5 tbsp oil in a hot wok/pan over high heat. Spread meat slices and sear 1.5-2 min until just browned, then scoop out immediately.",
                "Lower to medium heat, fry garlic slices 15 seconds until fragrant.",
                "Turn to high heat, toss in drained greens for 45 seconds, then return meat and pour in the mixed sauce.",
                "Stir-fry briskly for 30-45 seconds until sauce coats everything evenly, then plate immediately.",
            ],
            "leftover_tip": "Eat within 1-2 days in the fridge so leafy greens keep their color and crunch.",
        },
        "zh": {
            "title": "蒜蓉蚝油滑嫩肉片炒青菜",
            "time_minutes": 18,
            "extra_ingredients": [
                "生抽 1.5 勺 + 蚝油 1 勺",
                "玉米淀粉 1 小勺 + 清水 3 勺",
                "大蒜 3 瓣（切片）",
                "食用油 2 勺",
            ],
            "prep_steps": [
                "牛肉或猪肉逆着纹路切成 2–3mm 薄片（顺纹切容易嚼不动）。",
                "西兰花掰成一口大小（或青菜洗净切段），烧一锅开水加几滴油和一点盐，焯水 1 分钟捞出彻底沥干；蒜切薄片。",
            ],
            "marinade_steps": [
                "肉片加 1 勺生抽、1 小勺淀粉、1 勺清水抓匀至水分被吸干，再倒 1 小勺油拌匀锁水，腌制 10 分钟。",
                "调碗汁：半勺生抽 + 1 勺蚝油 + 2 勺清水搅匀备用（炒的时候不手忙脚乱）。",
            ],
            "steps": [
                "热锅倒 1.5 勺油，大火烧热后下肉片快速滑散，翻炒 1.5–2 分钟至刚变色成熟立刻盛出（久炒会老）。",
                "转中小火用余油爆香蒜片 15 秒。",
                "转大火倒入沥干的西兰花/青菜快炒 45 秒，倒回肉片并沿锅边淋入调好的碗汁。",
                "大火翻炒 30–45 秒让酱汁裹匀挂亮立刻出锅。",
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
                "Salt 1/2 tsp + Black pepper 1/2 tsp",
                "Garlic 2 cloves (minced)",
                "Lemon wedge or 1 tbsp soy/teriyaki sauce",
                "Oil or butter 1 tbsp",
            ],
            "prep_steps": [
                "Blot salmon fillets completely dry with kitchen paper (dry skin = crispy skin and no oil splatter).",
                "Wash spinach/greens and shake dry; mince 2 cloves of garlic.",
            ],
            "marinade_steps": [
                "Season all sides of salmon evenly with 1/2 tsp salt and 1/2 tsp freshly cracked black pepper; rest 5-10 min at room temperature.",
            ],
            "steps": [
                "Heat 1 tbsp oil in a non-stick pan over medium heat. Place salmon skin-side down, press gently for 10 seconds so it stays flat, and sear undisturbed for 4 minutes.",
                "Flip carefully and cook another 2-3 minutes until opaque halfway up the sides and flaky; transfer salmon to a warm plate.",
                "In the same pan over medium heat, saute garlic 15 seconds, then toss in spinach/greens with a pinch of salt for 1-2 minutes until just wilted.",
                "Plate greens beside salmon and finish with a squeeze of lemon or drizzle of soy/teriyaki sauce.",
            ],
            "leftover_tip": "Cooked fish is best finished the next day (within 1 day in the fridge).",
        },
        "zh": {
            "title": "脆皮香煎三文鱼配蒜香时蔬",
            "time_minutes": 18,
            "extra_ingredients": [
                "盐 半小勺 + 黑胡椒 半小勺",
                "大蒜 2 瓣（切末）",
                "柠檬角 或 生抽/照烧汁 1 勺",
                "食用油或黄油 1 勺",
            ],
            "prep_steps": [
                "三文鱼用厨房纸彻底吸干两面水分（表面干爽才不会溅油，鱼皮也能煎脆）。",
                "菠菜或西兰花洗净沥干；大蒜 2 瓣切末。",
            ],
            "marinade_steps": [
                "三文鱼两面均匀抹半小勺盐和半小勺黑胡椒粉，静置腌 5–10 分钟即可（鱼肉鲜嫩不需要重口腌）。",
            ],
            "steps": [
                "不粘锅中火加少许油，鱼皮朝下放入三文鱼，用铲子轻压 10 秒防卷曲，中火别乱翻煎满 4 分钟至鱼皮金黄酥脆。",
                "小心翻面再中火煎 2–3 分钟，侧面看鱼肉变粉白、筷子轻拨能分层即熟，立刻盛盘防煎柴。",
                "不用洗锅，转中小火下蒜末炒香 15 秒，倒入菠菜或西兰花加一小撮盐翻炒 1–2 分钟至断生。",
                "时蔬摆在三文鱼旁，挤几滴柠檬汁或淋 1 勺照烧汁/生抽开吃。",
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
                "Soy sauce 1.5 tbsp",
                "Spring onion 1 stalk + White pepper",
                "Cooking oil 2 tbsp",
            ],
            "prep_steps": [
                "Dice any leftover meat and veg into small 1cm cubes so everything cooks evenly.",
                "Loosen cold cooked rice gently with wet hands or a fork so there are no big clumps.",
                "Chop spring onion finely.",
            ],
            "marinade_steps": [
                "Beat 2 eggs with a pinch of salt; if using raw diced meat, toss it with 1/2 tbsp soy sauce and a pinch of pepper for 5 minutes.",
            ],
            "steps": [
                "Heat 1 tbsp oil over high heat; stir-fry diced meat/veg 2 min until cooked through, then remove to a bowl.",
                "Add 1 tbsp oil, scramble eggs 20 seconds until softly set, then immediately add loosened rice.",
                "Press and toss rice over medium-high heat for 2-3 minutes until grains dance separately and lightly toast.",
                "Return diced fillings, drizzle 1.5 tbsp soy sauce around the hot pan edge (for wok aroma), add white pepper and spring onion, toss 30 seconds and serve.",
            ],
            "leftover_tip": "Do not reheat rice multiple times; finish within 1 day.",
        },
        "zh": {
            "title": "粒粒分明清冰箱蛋炒饭",
            "time_minutes": 15,
            "extra_ingredients": [
                "隔夜冷藏米饭 1 大碗",
                "生抽 1.5 勺",
                "葱花 1 根 + 白胡椒粉少许",
                "食用油 2 勺",
            ],
            "prep_steps": [
                "把冰箱里要消耗的肉类和蔬菜全部切成 1cm 小丁（切小块才熟得快、和米饭搭）。",
                "冷米饭先用勺子大致压散，避免下锅结大块；小葱切葱花。",
            ],
            "marinade_steps": [
                "2 个鸡蛋打散加一小撮盐；如果用的是生肉丁，加半勺生抽和少许胡椒粉抓匀腌 5 分钟。",
            ],
            "steps": [
                "热锅 1 勺油大火把肉丁和配菜丁炒熟约 2 分钟，盛出备用。",
                "锅里再放 1 勺油，下蛋液快速滑炒 20 秒刚凝固就立刻倒入冷米饭。",
                "中大火用铲背把米饭压散翻炒 2–3 分钟，炒到米粒蓬松跳动、表面微干香。",
                "倒回配菜丁，沿锅边淋入 1.5 勺生抽激出锅气，撒白胡椒粉和葱花大火翻匀 30 秒出锅。",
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
                "Boiling water 650ml",
                "Ginger 2 slices or garlic 2 cloves",
                "Salt 3/4 tsp + White pepper 1/4 tsp",
                "Sesame oil 1/2 tsp",
            ],
            "prep_steps": [
                "Drain tofu and cut into 2cm cubes; slice mushrooms or tomatoes; wash leafy greens.",
                "Slice ginger or smash garlic; beat 1 egg if adding egg ribbons.",
            ],
            "marinade_steps": [
                "No marinating needed — season at the end so tofu and mushrooms stay sweet and clean.",
            ],
            "steps": [
                "Heat 1 tsp oil over medium heat, saute ginger/garlic 15 seconds, then stir-fry mushrooms or tomatoes 2 minutes until fragrant.",
                "Pour in 650ml boiling water and gently slide in tofu cubes; simmer medium-low 5-6 minutes.",
                "Drop in leafy greens for 45 seconds, then slowly drizzle in beaten egg while stirring gently if using.",
                "Turn off heat, season with salt, white pepper, and 1/2 tsp sesame oil.",
            ],
            "leftover_tip": "Soup keeps in the fridge for 2-3 days; reheat to a rolling boil.",
        },
        "zh": {
            "title": "鲜掉眉鲜菇豆腐时蔬汤",
            "time_minutes": 15,
            "extra_ingredients": [
                "开水 650ml",
                "姜 2 片 或 蒜 2 瓣",
                "盐 3/4 小勺 + 白胡椒粉 少许",
                "香油 半小勺",
            ],
            "prep_steps": [
                "豆腐控水切 2cm 小块；蘑菇切片或番茄切块；青菜洗净沥干。",
                "切 2 片姜丝或蒜末；如果想加蛋花提前打散 1 个鸡蛋。",
            ],
            "marinade_steps": [
                "清汤类无需腌制，出锅前统一加盐和白胡椒粉最鲜甜。",
            ],
            "steps": [
                "锅里放 1 小勺油，中小火爆香姜丝/蒜末 15 秒，下蘑菇或番茄中火炒软出香约 2 分钟。",
                "直接冲入 650ml 开水，轻轻推入豆腐块，中小火盖盖煮 5–6 分钟让汤变鲜。",
                "丢入青菜烫 45 秒，如果加鸡蛋就关最小火沿着筷子细细淋入蛋液等 10 秒成形。",
                "关火加盐、白胡椒粉和半小勺香油搅匀即可喝。",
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
                "Butter or oil 1 tbsp",
                "Milk 2 tbsp",
                "Salt & cracked black pepper",
                "Cheese slice (optional)",
            ],
            "prep_steps": [
                "Slice bagels in half (or grab 2 bread slices) and chop tomatoes/spinach into small pieces.",
            ],
            "marinade_steps": [
                "Whisk 2-3 eggs with 2 tbsp fresh milk and a pinch of salt for ultra-creamy cafe-style eggs.",
            ],
            "steps": [
                "Toast bread/bagel until golden and crisp.",
                "Saute tomatoes and spinach in 1/2 tbsp butter over medium heat for 1-2 minutes until tender, then push to the side.",
                "Lower heat to low, add remaining butter, pour in egg-milk mixture and fold slowly with a spatula for 1-2 minutes until softly set and glossy.",
                "Pile greens and creamy eggs onto warm toast, crack black pepper over top and eat hot.",
            ],
            "leftover_tip": "Best eaten fresh; freeze extra bread slices right away so they do not mould.",
        },
        "zh": {
            "title": "10 分钟早午餐滑蛋时蔬吐司/贝果",
            "time_minutes": 10,
            "extra_ingredients": [
                "黄油或食用油 1 勺",
                "鲜牛奶 2 勺",
                "盐和现磨黑胡椒 少许",
                "芝士片（可选）",
            ],
            "prep_steps": [
                "贝果对半切开（或准备 2 片吐司）；番茄切小丁、菠菜洗净控干。",
            ],
            "marinade_steps": [
                "碗里打 2–3 个鸡蛋，加入 2 勺牛奶和一小撮盐充分搅匀（牛奶能让滑蛋像咖啡馆一样嫩）。",
            ],
            "steps": [
                "吐司或贝果放烤面包机或平底锅干烙 2 分钟至微脆。",
                "锅放半勺黄油中火把番茄丁和菠菜炒软约 1–2 分钟盛出。",
                "转小火放剩下一半黄油，倒入牛奶蛋液，全程小火用铲子从边缘往中间慢慢推折 1–2 分钟，表面还带一点湿润光泽就立刻关火。",
                "把时蔬和嫩滑蛋堆到热吐司上，撒黑胡椒趁热吃。",
            ],
            "leftover_tip": "吐司现吃最好；吃不完的整袋面包建议直接转冷冻保存。",
        },
    },
]


def _build_copy_prompt(
    items: List[ItemResponse],
    language: str,
    preference: str,
    avoided_recent_dishes: List[str],
) -> str:
    item_lines = [
        f"- {item.name} ({item.item_state}, {item.portion} left, expires {item.expiry_date}, {item.days_left}d left)"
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
            "我人在爱尔兰，冰箱里有以下快过期的食材/半成品，请帮我推荐 3 道简单快手菜"
            "（优先消耗剩余天数最少的食材）。每道菜请给出具体详细的实操步骤，明确分成："
            "1) 备菜（怎么切、要不要焯水/吸干水）；2) 腌肉或调碗汁（精确到几勺调料、腌几分钟）；"
            "3) 下锅炒菜/烹调（明确火候、每步几分钟和熟度判断）；4) 做好后冷藏可放几天：\n"
            f"{joined}{avoid_line}{extra}"
        )

    avoid_line = (
        f"\nDishes I already cooked in the last 7 days (avoid repeating these): {', '.join(avoided_recent_dishes)}"
        if avoided_recent_dishes
        else ""
    )
    extra = f"\nExtra preference: {pref}" if pref else ""
    return (
        "I am cooking at home in Ireland and want to use up these expiring fridge items first. "
        "Suggest 3 practical recipes with concrete, step-by-step instructions split into: "
        "1) Prep (cutting, blanching, drying), 2) Marinade / Sauce mix (exact spoon amounts & minutes), "
        "3) Cooking (heat level, exact minutes per step, doneness cue), and 4) Leftover fridge days:\n"
        f"{joined}{avoid_line}{extra}"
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


def _extract_json_block(raw_text: str) -> dict:
    cleaned = raw_text.strip()
    fence_match = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", cleaned, re.DOTALL)
    if fence_match:
        cleaned = fence_match.group(1)
    return json.loads(cleaned)


async def _call_ai_recipes(
    items: List[ItemResponse],
    language: str,
    preference: str,
    avoided_recent_dishes: List[str],
) -> List[RecipeIdea]:
    lang_instruction = (
        "Respond strictly in Simplified Chinese (简体中文)."
        if language == "zh"
        else "Respond strictly in clear, practical English."
    )
    user_prompt = _build_copy_prompt(items, language, preference, avoided_recent_dishes)
    system_prompt = (
        "You are a hands-on home-cooking coach helping a student in Ireland cook with expiring fridge ingredients. "
        f"{lang_instruction} "
        "Do NOT suggest dishes the user already cooked in the last 7 days if listed. "
        "Give truly actionable, beginner-friendly instructions with concrete measurements (tbsp/tsp), "
        "cutting/blanching prep, meat marinating or sauce mixing (with minutes), heat levels (high/medium/low), "
        "and exact cooking durations + doneness cues. "
        "Return ONLY valid JSON with this exact shape: "
        '{"recipes": [{"title": "...", "time_minutes": 20, '
        '"used_ingredients": ["..."], "extra_ingredients": ["Soy sauce 1.5 tbsp", "Garlic 3 cloves"], '
        '"prep_steps": ["concrete prep step 1", "prep step 2"], '
        '"marinade_steps": ["concrete marinade or sauce bowl step with spoon amounts and minutes"], '
        '"steps": ["heat/pan step 1 with minutes", "step 2", "step 3", "step 4"], '
        '"leftover_tip": "..."}]}.'
    )

    url = f"{settings.ai_base_url}/chat/completions"
    headers = {
        "Authorization": f"Bearer {settings.ai_api_key}",
        "Content-Type": "application/json",
    }
    body = {
        "model": settings.ai_model,
        "temperature": 0.6,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
    }

    async with httpx.AsyncClient(timeout=45.0) as client:
        response = await client.post(url, headers=headers, json=body)
        response.raise_for_status()
        data = response.json()

    content = data["choices"][0]["message"]["content"]
    parsed = _extract_json_block(content)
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
    return ideas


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
            "未检测到 AI_API_KEY，当前使用本地详细步骤菜谱（已自动避开近 7 天做过的菜）。填入 Gemini Key 后即可启用 AI 实时定制。"
            if language == "zh"
            else "No AI_API_KEY configured yet — showing detailed local recipes (avoiding dishes cooked in the last 7 days). Add a Gemini key for live AI."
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
        ai_recipes = await _call_ai_recipes(
            items, language, preference, avoided_recent_dishes
        )
        notice = (
            f"已通过 AI（{settings.ai_model}）生成从备菜、腌制到下锅的完整步骤，并避开近 7 天做过的菜。"
            if language == "zh"
            else f"Generated detailed prep-to-pan recipes live with AI ({settings.ai_model}), avoiding recent dishes."
        )
        return RecipeSuggestResponse(
            mode="ai",
            notice=notice,
            selected_ingredients=selected_names,
            avoided_recent_dishes=avoided_recent_dishes,
            recipes=ai_recipes,
            copy_prompt=copy_prompt,
        )
    except Exception:
        notice = (
            "AI 接口调用失败（可能是 Key 无效、额度不足或网络超时），已自动降级为本地详细步骤菜谱。"
            if language == "zh"
            else "AI request failed (invalid key, quota limit, or network timeout) — fell back to detailed local recipes."
        )
        return RecipeSuggestResponse(
            mode="local_fallback",
            notice=notice,
            selected_ingredients=selected_names,
            avoided_recent_dishes=avoided_recent_dishes,
            recipes=_local_fallback_recipes(items, language, avoided_recent_dishes),
            copy_prompt=copy_prompt,
        )
