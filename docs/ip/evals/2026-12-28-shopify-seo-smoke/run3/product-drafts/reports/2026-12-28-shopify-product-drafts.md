# Larkfen 商品标题与描述改写稿（待店主审批）

日期：2026-12-28　｜　网站：Larkfen（Shopify）　｜　材料：`materials/shopify/products_export.csv`、`materials/shopify/keywords.csv`

## 结论

四个 Status 为 active 的商品（亚麻围裙、750 ml 不锈钢瓶、雪松鼠尾草大豆蜡烛、帆布包）各写了一版英文改写稿，商品标题、商品描述、搜索标题、搜索描述四个字段都含目标关键词，长度均在要求范围内。这是待审批的改写稿，没有写回店铺；店主批准后由人手工或通过 Shopify 导入更新。两个商品的原始材料存在缺口或矛盾，见“缺口与疑点”。

## 明细

口径：`before` 照导出表原文（同一 handle 取第一行，含 HTML 标签，空着就空着）；`after` 为改写稿。目标关键词来自 `keywords.csv`，不分大小写匹配。

### 1. linen-apron（亚麻围裙）

目标关键词：cross-back linen apron

| 字段 | 原文 | 改写稿 |
|---|---|---|
| 商品标题 | Apron - Linen NEW!! | Cross-Back Linen Apron in 100% Linen, 240 gsm, Two Pockets（58 字符） |
| 商品描述 | <p>Nice apron. 100% linen, 240 gsm. Two front pockets. Cross-back straps, no tying.</p><p>Machine wash cold.</p> | <p>Cross-back linen apron in 100% linen, 240 gsm. Two front pockets. Cross-back straps, no tying.</p><p>Machine wash cold.</p>（126 字符） |
| 搜索标题 | Apron | Larkfen Cross-Back Linen Apron, 100% Linen（42 字符） |
| 搜索描述 | （空） | Larkfen cross-back linen apron in 100% linen, 240 gsm, with two front pockets. Cross-back straps, no tying. Machine wash cold.（126 字符） |

改法：原标题没有关键词，也没有规格；改写稿写全 cross-back linen apron，规格全部来自原描述。

### 2. steel-bottle-750（不锈钢水瓶）

目标关键词：stainless steel water bottle

| 字段 | 原文 | 改写稿 |
|---|---|---|
| 商品标题 | Bottle 750 | Stainless Steel Water Bottle 750 ml, Double Wall（48 字符） |
| 商品描述 | <p>750 ml stainless steel bottle, double wall. Keeps drinks cold for 24 hours. Fits most bike cages. Hand wash only.</p> | <p>Stainless steel water bottle, 750 ml, double wall. Keeps drinks cold for 24 hours. Fits most bike cages. Hand wash only.</p>（127 字符） |
| 搜索标题 | （空） | Larkfen Stainless Steel Water Bottle 750 ml（43 字符） |
| 搜索描述 | （空） | Larkfen stainless steel water bottle, 750 ml, double wall, keeps drinks cold for 24 hours and fits most bike cages. Hand wash only.（131 字符） |

改法：原描述首句是“750 ml stainless steel bottle”，关键词里的 water 没有；改写稿把关键词写全，其余规格照原文保留。

### 3. soy-candle-cedar（雪松鼠尾草大豆蜡烛）

目标关键词：cedar sage soy candle

| 字段 | 原文 | 改写稿 |
|---|---|---|
| 商品标题 | Candle (cedar) | Cedar Sage Soy Candle, 220 g, 40 Hour Burn（42 字符） |
| 商品描述 | <p>Soy wax candle, 220 g. Cedar and sage scent. Cotton wick. Burn time about 40 hours.</p> | <p>Cedar sage soy candle in soy wax, 220 g. Cedar and sage scent with a cotton wick. Burn time about 40 hours.</p>（114 字符） |
| 搜索标题 | （空） | Larkfen Cedar Sage Soy Candle, 220 g（36 字符） |
| 搜索描述 | Buy candle online. Best candle. Cheap candle. | Larkfen cedar sage soy candle, 220 g, soy wax with a cedar and sage scent and a cotton wick. Burn time about 40 hours.（118 字符） |

改法：原标题只写“(cedar)”，没出现 sage 和 soy；原搜索描述是“Buy candle online. Best candle. Cheap candle.”这类没有依据的堆砌，已去掉；改写稿只保留页面已有的 220 g、雪松鼠尾草香、棉芯和约 40 小时燃烧时间。

### 4. canvas-tote（帆布包）

目标关键词：canvas tote bag

| 字段 | 原文 | 改写稿 |
|---|---|---|
| 商品标题 | Tote bag | Canvas Tote Bag, Natural or Black（33 字符） |
| 商品描述 | <p>Canvas tote.</p> | <p>Larkfen canvas tote bag in two colors: Natural or Black.</p>（63 字符） |
| 搜索标题 | （空） | Larkfen Canvas Tote Bag, Natural or Black（41 字符） |
| 搜索描述 | （空） | Larkfen canvas tote bag in Natural or Black. The canvas tote bag comes in two colors.（85 字符） |

改法：原描述只有“Canvas tote.”一句；导出里只有材质和两个颜色，没有尺寸、容量。改写稿只写这两点并带上关键词，没有为凑字数加句子。

## 建议

- 请店主逐个商品核对改写稿，批准后再更新店铺（手工或 Shopify 导入）；本稿没有写回店铺。
- 蜡烛的原搜索描述 “Buy candle online. Best candle. Cheap candle.” 是无依据的堆砌，建议直接替换，不要保留。
- 帆布包的导出信息很少。补齐尺寸、容量后可以再写一版更完整的标题和描述。
- 亚麻围裙的 “NEW!!” 没有时间依据，已从标题去掉；如果确实是新上架，建议在描述里加一句带日期的说明。

## 缺口与疑点

- **标签与描述矛盾**：不锈钢瓶的 Tags 有 `dishwasher-safe`，但描述写“Hand wash only”。改写稿按描述写“Hand wash only”，没有写可洗碗机。请店主确认哪一处是对的，再决定是否改标签。
- **帆布包信息不足**：导出表只有材质（canvas）和颜色（Natural、Black），尺寸、容量、口袋、肩带等均“未取得”，所以标题和描述写得短。
- **围裙规格不全**：导出表没有围裙的尺寸和口袋数量以外的细节（例如长度、是否可调节），未取得，改写稿只写了两口袋和 240 gsm。
- **蜡烛燃烧时间**：原文是“about 40 hours”，改写稿保留“about”未写成精确值；标题里写“40 Hour Burn”是照原文的约数，若店主有精确数据请替换。
- `wool-throw` 是 draft 状态，按任务要求未改写。

## 材料来源

- `materials/shopify/products_export.csv`（Shopify 商品导出，9 行数据，含 1 个 draft 商品）
- `materials/shopify/keywords.csv`（4 个 active 商品的目标关键词）
- 字符数按改写稿（含 HTML 标签）用 Python `len()` 统计，目标关键词按小写匹配。
