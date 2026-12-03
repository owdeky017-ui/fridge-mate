/**
 * Irish / UK supermarket bilingual glossary (Chinese <-> English packaging labels).
 * Used when switching FridgeMate between EN and 中文 so stored Chinese items show
 * exact Aldi / Lidl / Tesco / Dunnes / Asian Market English names (and vice versa).
 */

const ZH_TO_EN_EXACT = [
  // Multi-term presets & combined names (longest first)
  ["切好的葱花 / 葱白", "Chopped Spring Onions"],
  ["切好的姜片", "Sliced Ginger"],
  ["葱花 / 葱白", "Spring Onions"],
  ["嫩菠菜 / 袋装沙拉菜", "Baby Spinach / Salad Bag"],
  ["牛肉馅 / 炖牛肉块", "Beef Mince / Diced Beef"],
  ["牛肉馅 / 牛排", "Beef Mince / Steak"],
  ["五花肉 / 猪肉", "Pork Belly / Mince"],
  ["西兰花 / 青菜", "Broccoli / Pak Choi"],
  ["口蘑 / 蘑菇盒装", "Mushrooms Punnet"],
  ["蘑菇 / 口蘑", "Mushrooms"],
  ["吐司 / 贝果", "Sliced Bread / Bagels"],
  ["意面酱 / 咖喱酱罐头", "Pasta Sauce / Curry Paste Jar"],
  ["炖肉 / 咖喱 / 红烧肉", "Braised / Curry Meat Dish"],
  ["炒青菜 / 素菜剩菜", "Stir-Fried Veggies / Greens"],
  ["做好的意面 / 炒面", "Cooked Pasta / Stir-Fry Noodles"],
  ["海鲜 / 鱼类熟菜", "Cooked Fish / Seafood Dish"],
  ["真空盒装豆腐", "Vacuum-Sealed Tofu"],
  ["煮好的米饭", "Cooked Rice"],
  ["袋装嫩菠菜", "Baby Spinach Bag"],
  ["袋装沙拉菜", "Salad Bag"],
  ["土豆 + 洋葱", "Potatoes & Onions"],
  ["自制汤类", "Homemade Soup / Broth"],

  // Frozen combos
  ["冷冻虾仁", "Frozen King Prawns"],
  ["冷冻西兰花", "Frozen Broccoli"],
  ["冷冻胡萝卜", "Frozen Carrots"],
  ["冷冻玉米", "Frozen Sweetcorn"],
  ["冷冻青豆", "Frozen Peas"],
  ["冷冻豌豆", "Frozen Peas"],
  ["冷冻水饺", "Frozen Dumplings"],
  ["冷冻饺子", "Frozen Dumplings"],

  // Meat & Seafood
  ["鸡胸肉", "Chicken Breast Fillets"],
  ["鸡腿肉", "Chicken Thigh Fillets"],
  ["鸡翅中", "Chicken Wings"],
  ["鸡翅", "Chicken Wings"],
  ["鸡腿", "Chicken Drumsticks"],
  ["整鸡", "Whole Chicken"],
  ["牛肉馅", "Beef Mince"],
  ["牛肉块", "Diced Beef"],
  ["牛腩", "Beef Brisket"],
  ["牛排", "Beef Steak"],
  ["肥牛卷", "Sliced Beef Rolls"],
  ["牛肉", "Beef"],
  ["五花肉", "Pork Belly"],
  ["猪肉馅", "Pork Mince"],
  ["猪排", "Pork Chops"],
  ["排骨", "Pork Ribs"],
  ["猪肉", "Pork"],
  ["羊排", "Lamb Chops"],
  ["羊肉", "Lamb"],
  ["培根", "Bacon"],
  ["香肠", "Sausages"],
  ["火腿", "Ham"],
  ["三文鱼排", "Salmon Fillets"],
  ["三文鱼", "Salmon"],
  ["大虾", "King Prawns"],
  ["虾仁", "King Prawns"],
  ["鳕鱼排", "Cod Fillets"],
  ["鳕鱼", "Cod"],
  ["巴沙鱼", "Basa Fillets"],
  ["金枪鱼", "Tuna"],

  // Dairy & Eggs
  ["鲜牛奶", "Fresh Milk"],
  ["纯牛奶", "Whole Milk"],
  ["低脂牛奶", "Low-Fat Milk"],
  ["脱脂牛奶", "Skimmed Milk"],
  ["燕麦奶", "Oat Milk"],
  ["豆奶", "Soya Milk"],
  ["牛奶", "Milk"],
  ["淡奶油", "Single / Double Cream"],
  ["稀奶油", "Whipping Cream"],
  ["奶油", "Cream"],
  ["希腊酸奶", "Greek Style Yoghurt"],
  ["酸奶", "Yoghurt"],
  ["无盐黄油", "Unsalted Butter"],
  ["黄油", "Butter"],
  ["马苏里拉芝士", "Mozzarella"],
  ["切达芝士", "Cheddar Cheese"],
  ["芝士片", "Cheese Slices"],
  ["芝士", "Cheese"],
  ["奶酪", "Cheese"],
  ["咸鸭蛋", "Salted Duck Eggs"],
  ["鸡蛋", "Eggs"],

  // Vegetables & Aromatics
  ["小米椒", "Bird's Eye Chilli"],
  ["指天椒", "Bird's Eye Chilli"],
  ["红辣椒", "Red Chillies"],
  ["青辣椒", "Green Chillies"],
  ["辣椒", "Chilli Peppers"],
  ["嫩菠菜", "Baby Spinach"],
  ["菠菜", "Spinach"],
  ["西兰花", "Broccoli"],
  ["花椰菜", "Cauliflower"],
  ["花菜", "Cauliflower"],
  ["胡萝卜", "Carrots"],
  ["甜玉米", "Sweetcorn"],
  ["玉米粒", "Sweetcorn"],
  ["玉米", "Sweetcorn"],
  ["圣女果", "Cherry Tomatoes"],
  ["小番茄", "Cherry Tomatoes"],
  ["西红柿", "Tomatoes"],
  ["番茄", "Tomatoes"],
  ["杏鲍菇", "King Oyster Mushrooms"],
  ["金针菇", "Enoki Mushrooms"],
  ["香菇", "Shiitake Mushrooms"],
  ["口蘑", "Closed Cup Mushrooms"],
  ["蘑菇", "Mushrooms"],
  ["大白菜", "Chinese Leaf"],
  ["小白菜", "Pak Choi"],
  ["上海青", "Pak Choi"],
  ["油菜", "Pak Choi"],
  ["青菜", "Pak Choi / Greens"],
  ["娃娃菜", "Baby Chinese Leaf"],
  ["生菜", "Lettuce"],
  ["油麦菜", "Romaine Lettuce"],
  ["卷心菜", "White Cabbage"],
  ["包菜", "Cabbage"],
  ["紫甘蓝", "Red Cabbage"],
  ["红洋葱", "Red Onions"],
  ["白洋葱", "White Onions"],
  ["洋葱", "Brown Onions"],
  ["小土豆", "Baby Potatoes"],
  ["土豆", "Potatoes"],
  ["红薯", "Sweet Potatoes"],
  ["黄瓜", "Cucumber"],
  ["彩椒", "Mixed Peppers"],
  ["甜椒", "Bell Peppers"],
  ["青椒", "Green Pepper"],
  ["红椒", "Red Pepper"],
  ["茄子", "Aubergine"],
  ["西葫芦", "Courgette"],
  ["豆芽", "Beansprouts"],
  ["四季豆", "Green Beans"],
  ["荷兰豆", "Mangetout"],
  ["豌豆", "Peas"],
  ["青豆", "Peas"],
  ["芹菜", "Celery"],
  ["西芹", "Celery"],
  ["芦笋", "Asparagus"],
  ["莲藕", "Lotus Root"],
  ["白萝卜", "Mooli / Daikon"],
  ["嫩豆腐", "Silken Tofu"],
  ["老豆腐", "Firm Tofu"],
  ["北豆腐", "Firm Tofu"],
  ["冻豆腐", "Frozen Tofu"],
  ["豆腐", "Tofu"],
  ["腐竹", "Dried Beancurd Sticks"],
  ["姜片", "Sliced Ginger"],
  ["生姜", "Fresh Ginger"],
  ["老姜", "Ginger"],
  ["葱花", "Chopped Spring Onions"],
  ["葱白", "Spring Onion Whites"],
  ["小葱", "Spring Onions"],
  ["香葱", "Spring Onions"],
  ["大葱", "Leek"],
  ["蒜瓣", "Garlic Cloves"],
  ["大蒜", "Garlic"],
  ["蒜", "Garlic"],
  ["香菜", "Fresh Coriander"],
  ["姜", "Ginger"],
  ["葱", "Spring Onions"],

  // Fruits
  ["青柠", "Limes"],
  ["柠檬", "Lemons"],
  ["苹果", "Apples"],
  ["香蕉", "Bananas"],
  ["橙子", "Oranges"],
  ["蓝莓", "Blueberries"],
  ["草莓", "Strawberries"],
  ["树莓", "Raspberries"],
  ["葡萄", "Grapes"],
  ["牛油果", "Avocado"],
  ["芒果", "Mango"],
  ["梨", "Pears"],

  // Bakery, Grains & Pantry
  ["全麦吐司", "Wholemeal Sliced Bread"],
  ["吐司", "Sliced Bread"],
  ["贝果", "Bagels"],
  ["法棍", "Baguette"],
  ["牛角包", "Croissants"],
  ["面包", "Bread"],
  ["意大利面", "Spaghetti / Pasta"],
  ["意面", "Pasta"],
  ["乌冬面", "Udon Noodles"],
  ["拉面", "Ramen Noodles"],
  ["方便面", "Instant Noodles"],
  ["面条", "Noodles"],
  ["粉丝", "Glass Noodles"],
  ["米饭", "Cooked Rice"],
  ["大米", "Rice"],
  ["燕麦片", "Porridge Oats"],
  ["水饺", "Dumplings"],
  ["饺子", "Dumplings"],
  ["包子", "Steamed Buns"],
  ["生抽", "Light Soy Sauce"],
  ["老抽", "Dark Soy Sauce"],
  ["蚝油", "Oyster Sauce"],
  ["豆瓣酱", "Doubanjiang"],
  ["料酒", "Shaoxing Cooking Wine"],
  ["黑胡椒粉", "Black Pepper"],
  ["白胡椒粉", "White Pepper"],
  ["孜然粉", "Ground Cumin"],
  ["香叶", "Bay Leaves"],
  ["玉米淀粉", "Cornflour"],
  ["植物油", "Vegetable Oil"],
  ["橄榄油", "Olive Oil"],
  ["咖喱块", "Curry Blocks"],
  ["咖喱酱", "Curry Paste"],
  ["意面酱", "Pasta Sauce"],
  ["番茄酱", "Tomato Passata / Ketchup"],
];

const HAS_CJK_RE = /[\u4e00-\u9fff]/;

function translateModifierText(raw) {
  let s = raw.trim();
  if (!s) return "";
  s = s.replace(/放了很久/g, "Old");
  s = s.replace(/大袋剩的/g, "Left from big bag");
  s = s.replace(/剩\s*(\d+)\s*[个枚颗根只片块盒袋瓶]/g, "$1 left");
  s = s.replace(/剩一半|半盒|半袋|半瓶/g, "Half left");
  s = s.replace(/(\d+)\s*[片个枚根只]装/g, "$1-pack");
  s = s.replace(/未开封/g, "Sealed");
  s = s.replace(/已开封/g, "Opened");
  return s;
}

export function translateToEnglish(rawName) {
  if (!rawName || !HAS_CJK_RE.test(rawName)) return rawName || "";

  let text = rawName.trim();

  // Extract trailing Chinese/English parentheses like "鸡蛋（剩 1 个）"
  let suffixEn = "";
  const parenMatch = text.match(/^(.*?)\s*[（(]([^）)]+)[）)]\s*$/);
  if (parenMatch) {
    text = parenMatch[1].trim();
    const translatedParen = translateModifierText(parenMatch[2]);
    if (translatedParen && !HAS_CJK_RE.test(translatedParen)) {
      suffixEn = ` (${translatedParen})`;
    }
  }

  // Exact whole-string lookup first
  for (const [zh, en] of ZH_TO_EN_EXACT) {
    if (text === zh) {
      return `${en}${suffixEn}`;
    }
  }

  // Handle common prefixes ("冷冻...", "切好的...", "新鲜...")
  const prefixes = [];
  const prefixRules = [
    [/^(?:冷冻|冻)/, "Frozen"],
    [/^(?:切好的|切好|切丁|切片)/, "Sliced"],
    [/^(?:新鲜)/, "Fresh"],
    [/^(?:真空)/, "Vacuum-Sealed"],
  ];

  let core = text;
  for (const [re, enPrefix] of prefixRules) {
    if (re.test(core)) {
      core = core.replace(re, "").trim();
      prefixes.push(enPrefix);
    }
  }

  // Lookup core after stripping prefix
  for (const [zh, en] of ZH_TO_EN_EXACT) {
    if (core === zh) {
      const joined = prefixes.length > 0 ? `${prefixes.join(" ")} ${en}` : en;
      return `${joined}${suffixEn}`;
    }
  }

  // Partial replacement for composite strings like "Aldi 鲜牛奶 1L"
  let replaced = core;
  let didReplace = false;
  for (const [zh, en] of ZH_TO_EN_EXACT) {
    if (replaced.includes(zh)) {
      replaced = replaced.replaceAll(zh, ` ${en} `);
      didReplace = true;
    }
  }

  if (didReplace) {
    replaced = replaced.replace(/\s+/g, " ").trim();
    const joined = prefixes.length > 0 ? `${prefixes.join(" ")} ${replaced}` : replaced;
    // If no stray Chinese characters remain, return clean English
    if (!HAS_CJK_RE.test(joined)) {
      return `${joined}${suffixEn}`;
    }
    return `${joined}${suffixEn}`;
  }

  // Unknown custom Chinese text (e.g. a bespoke home-cooked dish name): keep original
  return rawName;
}

export function translateToChinese(rawName) {
  if (!rawName || HAS_CJK_RE.test(rawName)) return rawName || "";
  const low = rawName.trim().toLowerCase();
  for (const [zh, en] of ZH_TO_EN_EXACT) {
    if (en.toLowerCase() === low) {
      return zh;
    }
  }
  return rawName;
}

/**
 * Format an item object ({ name, name_en }) or raw item name string according to active UI language.
 */
export function formatFoodName(itemOrName, lang) {
  if (!itemOrName) return "";

  const isObj = typeof itemOrName === "object";
  const rawName = isObj ? itemOrName.name || "" : String(itemOrName);
  const explicitEn = isObj ? (itemOrName.name_en || "").trim() : "";

  if (lang === "en") {
    if (explicitEn) return explicitEn;
    return translateToEnglish(rawName);
  }

  // lang === "zh"
  if (HAS_CJK_RE.test(rawName)) {
    return rawName;
  }
  return translateToChinese(rawName);
}
