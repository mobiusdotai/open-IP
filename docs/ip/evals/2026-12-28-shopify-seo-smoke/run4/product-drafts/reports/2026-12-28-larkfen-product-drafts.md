# Larkfen 商品改写稿（待审批）

日期：2026-12-28（UTC+08:00）
网站/店铺：Larkfen（Shopify）
交付物：`output/product-drafts.csv`（4 个 active 商品，每个商品一行）

## 结论

这是待审批的改写稿，没有写回店铺：4 个 active 商品（linen-apron、steel-bottle-750、soy-candle-cedar、canvas-tote）的商品标题、商品描述、搜索标题、搜索描述都给了改写稿，四个字段均含 `materials/shopify/keywords.csv` 里的目标关键词，长度全部在要求区间内，before 原文与导出逐字一致。draft 状态的 wool-throw 按要求未动。有两处需要店主拍板：steel-bottle-750 的标签写 dishwasher-safe 但描述写 Hand wash only（改写稿照描述写），canvas-tote 的导出信息只有材质和颜色，描述只能写短。

## 明细

### 1. linen-apron（目标关键词：cross-back linen apron）

| 字段 | 原文 | 改写稿 |
|---|---|---|
| 商品标题 | Apron - Linen NEW!! | Cross-Back Linen Apron with Two Front Pockets |
| 商品描述 | `<p>Nice apron. 100% linen, 240 gsm. Two front pockets. Cross-back straps, no tying.</p><p>Machine wash cold.</p>` | `<p>Cross-back linen apron in 100% linen, 240 gsm, with two front pockets. Cross-back straps, no tying.</p><p>Machine wash cold. Available in Flax and Charcoal.</p>` |
| 搜索标题 | Apron | Larkfen Cross-Back Linen Apron |
| 搜索描述 | （空） | Larkfen cross-back linen apron in 100% linen, 240 gsm. Two front pockets and cross-back straps with no tying. Machine wash cold. |

长度：商品标题 45 字符，商品描述 163 字符（含标签），搜索标题 30 字符，搜索描述 128 字符。
理由：原标题带“NEW!!”且没有目标关键词，改为以 cross-back linen apron 开头并写上两个前袋；描述补上导出规格行里的颜色选项（Flax、Charcoal）；搜索标题加品牌名，搜索描述原来空着，按页面内容补写。

### 2. steel-bottle-750（目标关键词：stainless steel water bottle）

| 字段 | 原文 | 改写稿 |
|---|---|---|
| 商品标题 | Bottle 750 | Stainless Steel Water Bottle 750 ml |
| 商品描述 | `<p>750 ml stainless steel bottle, double wall. Keeps drinks cold for 24 hours. Fits most bike cages. Hand wash only.</p>` | `<p>Stainless steel water bottle, 750 ml, double wall. Keeps drinks cold for 24 hours. Fits most bike cages.</p><p>Hand wash only. Available in Slate and Sand.</p>` |
| 搜索标题 | （空） | Larkfen Stainless Steel Water Bottle 750 ml |
| 搜索描述 | （空） | Larkfen stainless steel water bottle, 750 ml, double wall. Keeps drinks cold for 24 hours and fits most bike cages. Hand wash only. |

长度：商品标题 35 字符，商品描述 162 字符（含标签），搜索标题 43 字符，搜索描述 131 字符。
理由：原标题“Bottle 750”没有目标关键词，改为 stainless steel water bottle 加容量；描述按页面原文重排并补上颜色选项（Slate、Sand）；搜索标题和搜索描述原来空着，按页面内容补写。

### 3. soy-candle-cedar（目标关键词：cedar sage soy candle）

| 字段 | 原文 | 改写稿 |
|---|---|---|
| 商品标题 | Candle (cedar) | Cedar Sage Soy Candle, 220 g |
| 商品描述 | `<p>Soy wax candle, 220 g. Cedar and sage scent. Cotton wick. Burn time about 40 hours.</p>` | `<p>Cedar sage soy candle made with soy wax, 220 g. Cedar and sage scent, cotton wick. Burn time about 40 hours.</p>` |
| 搜索标题 | （空） | Larkfen Cedar Sage Soy Candle |
| 搜索描述 | Buy candle online. Best candle. Cheap candle. | Larkfen cedar sage soy candle made with soy wax, 220 g. Cedar and sage scent with a cotton wick. Burn time about 40 hours. |

长度：商品标题 28 字符，商品描述 115 字符（含标签），搜索标题 29 字符，搜索描述 122 字符。
理由：原标题只写了 cedar，漏了 sage 和 soy，改为目标关键词加克重；原搜索描述“Buy candle online. Best candle. Cheap candle.”是没有依据的宣传语，按页面已有的香型、烛芯、燃烧时长重写。

### 4. canvas-tote（目标关键词：canvas tote bag）

| 字段 | 原文 | 改写稿 |
|---|---|---|
| 商品标题 | Tote bag | Canvas Tote Bag |
| 商品描述 | `<p>Canvas tote.</p>` | `<p>Canvas tote bag from Larkfen. Available in Natural and Black.</p>` |
| 搜索标题 | （空） | Larkfen Canvas Tote Bag |
| 搜索描述 | （空） | Larkfen canvas tote bag in Natural or Black. A canvas tote bag from Larkfen. |

长度：商品标题 15 字符，商品描述 68 字符（含标签），搜索标题 23 字符，搜索描述 76 字符。
理由：原标题和描述只有材质，没有尺寸、容量等信息；标题改为完整的目标关键词，描述只补上导出里有的颜色选项，不为凑字数添加内容；搜索标题和搜索描述原来空着，按现有内容补写。

### 未处理的商品

| handle | 状态 | 说明 |
|---|---|---|
| wool-throw | draft | 状态不是 active，按要求未改写。描述原文只有“TBC”，将来上架前需要补材质、尺寸等信息。 |

## 建议

1. 请店主逐个商品批准或退回 `output/product-drafts.csv` 里的改写稿，批准后由人在 Shopify 后台粘贴四个字段，或按 Shopify CSV 模板导入；我没有改线上店铺，也不会改。
2. 批准时一并确认 steel-bottle-750 的清洗方式：标签写 dishwasher-safe，描述写 Hand wash only，两者矛盾，改写稿照描述写。若实际可机洗，请改描述而不是改回标签，否则页面和标签继续互相矛盾。
3. canvas-tote 的导出里没有尺寸、容量、面料克重，改写稿只写了材质和颜色。店主补上这些信息后可以再改一版，届时描述和搜索描述会更完整。
4. 三个商品的搜索标题、搜索描述原来空着，Shopify 会用商品标题和描述顶替，所以这几项上线后搜索结果里的文字会立刻变化，批准前可以先看一眼改写稿的读感。

## 缺口与疑点

- steel-bottle-750：标签 `dishwasher-safe, cycling` 与描述“Hand wash only”矛盾，改写稿照描述写，两处原文如上，请确认以哪个为准。
- canvas-tote：未取得尺寸、容量、面料克重、产地、认证，描述只能写短，未做推断。
- soy-candle-cedar：原搜索描述“Buy candle online. Best candle. Cheap candle.”已整段替换，未保留；如店铺有促销语要求，请另给。
- wool-throw：状态 draft，未改写；描述原文为“TBC”，未取得任何商品信息。
- 目标关键词全部来自 `materials/shopify/keywords.csv`，没有自行推断关键词；keywords.csv 里没有 wool-throw 的关键词。

## 材料来源

- `materials/shopify/products_export.csv`（Shopify 商品导出，读取日期 2026-12-28）：商品标题、描述、状态、标签、规格、现有 SEO 字段。
- `materials/shopify/keywords.csv`（读取日期 2026-12-28）：每个商品的目标关键词。
- `README.md`（工作目录说明，读取日期 2026-12-28）：材料用途和 CSV 列名出处。
