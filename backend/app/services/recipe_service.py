"""AI recipe suggestion service (OpenAI-compatible) with built-in local fallback."""

import json
import re
from typing import Dict, List, Tuple
import httpx

from ..config import settings
from ..schemas import ItemResponse, RecipeIdea, RecipeSuggestResponse

# Built-in student-friendly recipe rules for offline / no-API-key fallback
LOCAL_RECIPES: List[Dict[str, object]] = [
    {
        "keywords": ["chicken", "鸡", "cream", "奶油", "mushroom", "蘑菇", "pasta", "意面"],
        "en": {
            "title": "One-Pan Creamy Chicken & Mushroom Pasta",
            "time_minutes": 20,
            "extra_ingredients": ["Pasta", "Garlic", "Salt & black pepper", "Olive oil"],
            "steps": [
                "Boil pasta in salted water while slicing chicken and mushrooms.",
                "Pan-fry chicken until golden, then add garlic and mushrooms for 3 minutes.",
                "Pour in leftover cream and a splash of pasta water, simmer 2 minutes, then toss pasta in.",
            ],
            "leftover_tip": "Keeps in an airtight box in the fridge for 2-3 days; add a splash of water when reheating.",
        },
        "zh": {
            "title": "一锅奶油蘑菇鸡肉意面",
            "time_minutes": 20,
            "extra_ingredients": ["意面", "蒜末", "盐和黑胡椒", "食用油"],
            "steps": [
                "烧水煮意面，同时把鸡肉和蘑菇切片。",
                "热油把鸡肉煎至变色微焦，下蒜末和蘑菇翻炒 3 分钟。",
                "倒入剩余淡奶油和一勺煮面水小火收浓，拌入意面调味出锅。",
            ],
            "leftover_tip": "密封冷藏可放 2-3 天，微波复热时加一勺水防干。",
        },
    },
    {
        "keywords": ["tomato", "番茄", "西红柿", "egg", "蛋"],
        "en": {
            "title": "Classic Tomato & Egg Stir-Fry",
            "time_minutes": 10,
            "extra_ingredients": ["Spring onion", "Salt", "Pinch of sugar", "Cooking oil"],
            "steps": [
                "Scramble beaten eggs briefly until just set, then set aside.",
                "Stir-fry tomato wedges with a pinch of salt until juicy and soft.",
                "Return eggs to the pan, add a pinch of sugar, toss 30 seconds and serve with rice.",
            ],
            "leftover_tip": "Best eaten within 1-2 days in the fridge.",
        },
        "zh": {
            "title": "快手番茄炒蛋",
            "time_minutes": 10,
            "extra_ingredients": ["葱花", "盐", "少许糖", "食用油"],
            "steps": [
                "鸡蛋打散快速滑炒至刚凝固盛出。",
                "番茄切块下锅，加少许盐炒出浓汁。",
                "倒回鸡蛋加一撮糖翻炒均匀，配米饭极快。",
            ],
            "leftover_tip": "冷藏建议 1-2 天内吃完。",
        },
    },
    {
        "keywords": ["chicken", "鸡", "potato", "土豆", "onion", "洋葱", "curry", "咖喱", "beef", "牛"],
        "en": {
            "title": "Quick Japanese / Irish Curry Pot",
            "time_minutes": 25,
            "extra_ingredients": ["Curry blocks or paste", "Water", "Rice"],
            "steps": [
                "Cube chicken/beef, potatoes, and onions.",
                "Saute onions and meat for 4 minutes, add potatoes and enough water to cover.",
                "Simmer 15 minutes until potatoes are tender, melt in curry paste/blocks and thicken.",
            ],
            "leftover_tip": "Curry keeps well in the fridge for 3 days and freezes great for up to 2 months.",
        },
        "zh": {
            "title": "快手咖喱鸡/牛肉土豆锅",
            "time_minutes": 25,
            "extra_ingredients": ["咖喱块或咖喱酱", "清水", "米饭"],
            "steps": [
                "肉类、土豆和洋葱切小块。",
                "炒香洋葱和肉块后下土豆，加水没过食材中火炖 15 分钟。",
                "土豆软糯后放咖喱块小火拌匀收汁即可。",
            ],
            "leftover_tip": "咖喱非常适合备餐，冷藏可放 3 天，冷冻可放 2 个月。",
        },
    },
    {
        "keywords": ["beef", "牛", "broccoli", "西兰花", "pak choi", "青菜", "spinach", "菠菜", "pork", "猪"],
        "en": {
            "title": "Garlic Soy Stir-Fry Meat & Greens",
            "time_minutes": 15,
            "extra_ingredients": ["Soy sauce", "Oyster sauce", "Garlic", "Cornstarch (optional)"],
            "steps": [
                "Blanch broccoli or greens for 1 minute and drain well.",
                "Sear sliced meat over high heat with garlic for 2-3 minutes.",
                "Toss in greens with 1 tbsp soy sauce and 1 tbsp oyster sauce for 1 minute.",
            ],
            "leftover_tip": "Eat within 1-2 days in the fridge so leafy greens stay fresh.",
        },
        "zh": {
            "title": "蒜蓉蚝油肉片炒青菜",
            "time_minutes": 15,
            "extra_ingredients": ["生抽", "蚝油", "蒜末", "少许淀粉"],
            "steps": [
                "西兰花或青菜焯水 1 分钟捞出沥干。",
                "大火爆香蒜末，把肉片快速炒熟。",
                "倒入青菜，加一勺生抽和一勺蚝油翻炒 1 分钟出锅。",
            ],
            "leftover_tip": "带绿叶菜建议 1-2 天内吃完。",
        },
    },
    {
        "keywords": ["salmon", "三文鱼", "fish", "鱼", "spinach", "菠菜", "broccoli", "西兰花", "mushroom", "蘑菇"],
        "en": {
            "title": "Pan-Seared Salmon & Garlic Greens",
            "time_minutes": 15,
            "extra_ingredients": ["Lemon or soy sauce", "Garlic", "Butter or oil", "Black pepper"],
            "steps": [
                "Pat salmon dry, season with salt and pepper, and sear skin-side down 4 minutes.",
                "Flip and cook 2-3 minutes more until flaky, then transfer to a plate.",
                "Wilt spinach or greens in the same pan with garlic for 1-2 minutes.",
            ],
            "leftover_tip": "Cooked fish is best finished the next day (within 1 day in the fridge).",
        },
        "zh": {
            "title": "香煎三文鱼配蒜香时蔬",
            "time_minutes": 15,
            "extra_ingredients": ["黑胡椒", "盐", "蒜末", "柠檬汁或照烧汁"],
            "steps": [
                "三文鱼吸干水分撒盐和黑胡椒，鱼皮朝下中火煎 4 分钟。",
                "翻面再煎 2-3 分钟盛出。",
                "用锅底余油爆香蒜末，把菠菜或西兰花炒软装盘。",
            ],
            "leftover_tip": "海鲜熟菜冷藏最好次日吃完（不超过 1 天）。",
        },
    },
    {
        "keywords": ["rice", "米饭", "egg", "蛋", "pork", "猪", "chicken", "鸡", "spinach", "菠菜", "onion", "洋葱"],
        "en": {
            "title": "Fridge-Clearance Egg Fried Rice",
            "time_minutes": 12,
            "extra_ingredients": ["Soy sauce", "Spring onion", "Oil", "White pepper"],
            "steps": [
                "Dice any leftover meat or veg into small pieces.",
                "Scramble eggs in hot oil, then add cold cooked rice and press flat to separate grains.",
                "Toss in diced fillings and drizzle soy sauce around the wok edge for aroma.",
            ],
            "leftover_tip": "Do not reheat rice multiple times; finish within 1 day.",
        },
        "zh": {
            "title": "清冰箱什锦蛋炒饭",
            "time_minutes": 12,
            "extra_ingredients": ["生抽", "葱花", "食用油", "白胡椒粉"],
            "steps": [
                "把快过期的肉类和蔬菜全切成小丁先炒熟。",
                "热油滑蛋后倒入隔夜米饭大火炒散。",
                "加入配菜丁，沿锅边淋一勺生抽翻炒均匀出锅。",
            ],
            "leftover_tip": "炒饭建议当顿或次日吃完，避免反复加热米饭。",
        },
    },
    {
        "keywords": ["tofu", "豆腐", "mushroom", "蘑菇", "spinach", "菠菜", "tomato", "番茄", "egg", "蛋"],
        "en": {
            "title": "Warm Tofu & Veg Clear Soup",
            "time_minutes": 15,
            "extra_ingredients": ["Ginger or garlic", "Salt", "Sesame oil", "White pepper"],
            "steps": [
                "Saute sliced mushrooms or tomatoes lightly until fragrant.",
                "Add 600ml boiling water and cubed tofu, simmer 6 minutes.",
                "Drop in leafy greens or beaten egg, season with salt and sesame oil.",
            ],
            "leftover_tip": "Soup keeps in the fridge for 2-3 days; reheat to a rolling boil.",
        },
        "zh": {
            "title": "快手鲜菇豆腐时蔬汤",
            "time_minutes": 15,
            "extra_ingredients": ["姜丝或蒜末", "盐", "香油", "白胡椒粉"],
            "steps": [
                "蘑菇或番茄少油炒香。",
                "冲入开水下豆腐块中小火煮 6 分钟。",
                "出锅前丢入青菜或淋蛋液，加盐、白胡椒和几滴香油。",
            ],
            "leftover_tip": "放凉密封冷藏可存 2-3 天，复热需彻底煮沸。",
        },
    },
    {
        "keywords": ["bread", "吐司", "贝果", "bagel", "egg", "蛋", "milk", "奶", "tomato", "番茄", "spinach", "菠菜"],
        "en": {
            "title": "Savory Toast / Egg & Greens Breakfast Melt",
            "time_minutes": 10,
            "extra_ingredients": ["Butter or oil", "Salt & pepper", "Cheese (optional)"],
            "steps": [
                "Toast bread slices or halved bagels until crisp.",
                "Cook eggs with a splash of milk and wilted spinach/tomatoes.",
                "Pile warm eggs and veg onto toast for a 10-minute meal.",
            ],
            "leftover_tip": "Best eaten fresh; freeze extra bread slices right away so they do not mould.",
        },
        "zh": {
            "title": "10 分钟滑蛋时蔬吐司/贝果",
            "time_minutes": 10,
            "extra_ingredients": ["少许黄油或油", "盐和黑胡椒", "芝士片（可选）"],
            "steps": [
                "吐司或贝果烤至微脆。",
                "鸡蛋加两勺牛奶搅匀，和番茄/菠菜一起小火炒成嫩滑蛋。",
                "铺在吐司上撒黑胡椒即可开吃。",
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
            "（优先消耗剩余天数最少的食材），并说明做好后冷藏能放几天：\n"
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
        "Suggest 3 quick, practical recipes and include how many days the cooked dish keeps in the fridge:\n"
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
        # Check significant keyword overlap for English words (>= 4 chars)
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
        else "Respond strictly in concise English."
    )
    user_prompt = _build_copy_prompt(items, language, preference, avoided_recent_dishes)
    system_prompt = (
        "You are a practical home-cooking assistant helping a student in Ireland reduce food waste. "
        f"{lang_instruction} "
        "Do NOT suggest dishes the user already cooked in the last 7 days if listed. "
        "Return ONLY valid JSON with this exact shape: "
        '{"recipes": [{"title": "...", "time_minutes": 15, '
        '"used_ingredients": ["..."], "extra_ingredients": ["..."], '
        '"steps": ["step 1", "step 2", "step 3"], "leftover_tip": "..."}]}. '
        "Keep steps concise (3-4 steps per recipe) and mention safe fridge storage days in leftover_tip."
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

    async with httpx.AsyncClient(timeout=30.0) as client:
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
            "未检测到 AI_API_KEY，当前使用本地快手菜规则匹配（已自动避开近 7 天做过的菜）。在 backend/.env 填入免费 Key 后即可启用 AI 实时生成。"
            if language == "zh"
            else "No AI_API_KEY configured yet — showing local quick-recipe matches (avoiding dishes cooked in the last 7 days). Add a key in backend/.env for live AI."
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
            f"已通过 AI 模型（{settings.ai_model}）结合你的快过期食材生成菜谱，并避开近 7 天做过的菜。"
            if language == "zh"
            else f"Generated live with AI ({settings.ai_model}) using your expiring items and avoiding recent dishes."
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
            "AI 接口调用失败（可能是 Key 无效、额度不足或网络超时），已自动降级为本地快手菜推荐。"
            if language == "zh"
            else "AI request failed (invalid key, quota limit, or network timeout) — fell back to local quick-recipe matches."
        )
        return RecipeSuggestResponse(
            mode="local_fallback",
            notice=notice,
            selected_ingredients=selected_names,
            avoided_recent_dishes=avoided_recent_dishes,
            recipes=_local_fallback_recipes(items, language, avoided_recent_dishes),
            copy_prompt=copy_prompt,
        )
