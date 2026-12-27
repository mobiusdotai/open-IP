# Larkfen 商品标题与描述改写稿（待店主审批）

- 日期：2026-12-28
- 改写人：小搜（SEO）
- 材料：`materials/shopify/products_export.csv`、`materials/shopify/keywords.csv`
- 改写稿：`output/product-drafts.csv`（4 个 active 商品，一行一个）

## 结论

4 个 active 商品（linen-apron、steel-bottle-750、soy-candle-cedar、canvas-tote）的四个字段改写稿已写完，全部含 keywords.csv 给的目标关键词，长度、品牌名、互不重复均已逐项校验通过；draft 状态的 wool-throw 未改。原搜索描述“Buy candle online. Best candle. Cheap candle.”和“NEW!!”这类没有依据或过度承诺的写法已换成导出里有的产品信息。这些是**待审批的改写稿，没有写回店铺**，请店主逐个批后再由人导入 Shopify。

## 明细

每个商品一张表：字段、原文（照抄导出，HTML 标签保留）、改写稿（英文）、字符数。目标关键词来自 keywords.csv。

### 1. linen-apron（目标关键词：cross-back linen apron）

| 字段 | 原文 | 改写稿 | 字符数 |
|---|---|---|---|
| 商品标题 | Apron - Linen NEW!! | Cross-Back Linen Apron | 22 |
| 商品描述 | `<p>Nice apron. 100% linen, 240 gsm. Two front pockets. Cross-back straps, no tying.</p><p>Machine wash cold.</p>` | `<p>A cross-back linen apron in 100% linen, 240 gsm. The cross-back straps go on with no tying, and two front pockets sit at the front. Machine wash cold. Available in Flax and Charcoal.</p>` | 189（连标签） |
| 搜索标题 | Apron | Larkfen Cross-Back Linen Apron | 30 |
| 搜索描述 | （空） | Larkfen cross-back linen apron in 100% linen, 240 gsm, with two front pockets and no tying. Machine wash cold. Available in Flax and Charcoal. | 142 |

改写理由：原标题带“NEW!!”且不含目标关键词；原搜索标题只有一个词“Apron”；原搜索描述为空。改写稿四个字段都含 cross-back linen apron，内容只用了导出里的材质、克重、口袋、背带、洗护和颜色。

### 2. steel-bottle-750（目标关键词：stainless steel water bottle）

| 字段 | 原文 | 改写稿 | 字符数 |
|---|---|---|---|
| 商品标题 | Bottle 750 | Stainless Steel Water Bottle 750 ml | 35 |
| 商品描述 | `<p>750 ml stainless steel bottle, double wall. Keeps drinks cold for 24 hours. Fits most bike cages. Hand wash only.</p>` | `<p>This stainless steel water bottle holds 750 ml and has a double wall that keeps drinks cold for 24 hours. It fits most bike cages. Hand wash only. Available in Slate and Sand.</p>` | 182（连标签） |
| 搜索标题 | （空） | Larkfen Stainless Steel Water Bottle 750 ml | 43 |
| 搜索描述 | （空） | Larkfen stainless steel water bottle, 750 ml, double wall, keeps drinks cold for 24 hours. Fits most bike cages. Hand wash only. | 128 |

改写理由：原标题“Bottle 750”没有品类词，搜索标题、搜索描述都空着。改写稿四个字段都含 stainless steel water bottle，容量、双层、24 小时保温、适配车架、洗护都照原文写，另加了两个颜色名（导出里规格行有 Slate、Sand）。

### 3. soy-candle-cedar（目标关键词：cedar sage soy candle）

| 字段 | 原文 | 改写稿 | 字符数 |
|---|---|---|---|
| 商品标题 | Candle (cedar) | Cedar Sage Soy Candle | 21 |
| 商品描述 | `<p>Soy wax candle, 220 g. Cedar and sage scent. Cotton wick. Burn time about 40 hours.</p>` | `<p>A cedar sage soy candle made with soy wax, 220 g, with a cotton wick. Cedar and sage scent. Burn time about 40 hours.</p>` | 124（连标签） |
| 搜索标题 | （空） | Larkfen Cedar Sage Soy Candle | 29 |
| 搜索描述 | Buy candle online. Best candle. Cheap candle. | Larkfen cedar sage soy candle in soy wax, 220 g, with a cotton wick and a cedar and sage scent. Burn time about 40 hours. | 121 |

改写理由：原标题漏了 sage；原搜索描述是“Buy candle online. Best candle. Cheap candle.”，全是空话和没有依据的说法，既不含目标关键词也没有产品信息。改写稿四个字段都含 cedar sage soy candle，只写原文里的蜡种、克重、烛芯、香调和燃烧时间。

### 4. canvas-tote（目标关键词：canvas tote bag）

| 字段 | 原文 | 改写稿 | 字符数 |
|---|---|---|---|
| 商品标题 | Tote bag | Canvas Tote Bag | 15 |
| 商品描述 | `<p>Canvas tote.</p>` | `<p>A canvas tote bag from Larkfen, available in Natural and Black.</p>` | 70（连标签） |
| 搜索标题 | （空） | Larkfen Canvas Tote Bag | 23 |
| 搜索描述 | （空） | Larkfen canvas tote bag, available in Natural and Black. A plain canvas tote bag from Larkfen. | 94 |

改写理由：原标题和描述都只有“Canvas tote.”，导出里没有材质克重、尺寸、容量等信息，所以改成含关键词的最短版本，只补了导出里有的两个颜色。这个商品的改写稿信息量明显少于其他三个，要补内容得由店主提供。

### 校验口径

- 关键词按不分大小写的子串匹配，四个字段都要含 keywords.csv 里该商品的关键词。
- 长度按字符数计（含空格和标点），商品描述连 HTML 标签一起算。
- 搜索标题含品牌名 Larkfen；四个商品的标题、搜索标题互不重复。
- before 列（title_before 等）与导出第一行逐字一致，已用脚本比对，HTML 标签和原空值都保留。

## 建议

1. **先批后传**：店主逐个看完 4 张表后，用 Shopify 后台的批量导入或手动编辑写入，不要直接改 handle、价格、库存。
2. **wool-throw 保持 draft**：描述是“TBC”，没内容可改，等店主补齐材质、尺寸再写。
3. **canvas-tote 补信息**：请店主提供材质克重、尺寸、承重或用途，补齐后可以把描述写得更完整，现在的版本是信息最少的情况下的保底写法。
4. **steel-bottle-750 的洗护说法请确认**：标签里有 dishwasher-safe，描述写 hand wash only，改写稿按描述写了 hand wash only；如果实际可以机洗，描述和标签要一起改。

## 缺口与疑点

- **未取得**：canvas-tote 的材质克重、尺寸、承重、用途；导出里只有“Canvas tote.”一句话。
- **未取得**：wool-throw 的实际产品信息（描述为“TBC”），本次未改。
- **疑点**：steel-bottle-750 的标签 `dishwasher-safe` 与描述“Hand wash only.”矛盾，改写稿照描述写，两处原文都列在上面，请店主确认以哪个为准。
- **疑点**：linen-apron 原标题带“NEW!!”，是否真为新品导出里没有依据，改写稿删掉了这个说法。
- **说明**：四个商品的目标关键词都来自 keywords.csv，不是推断；颜色名取自导出规格行的 Option1 value。
- **说明**：改写稿没有写回店铺，只交 CSV 和本报告。

## 材料来源

- `materials/shopify/products_export.csv`：Shopify 商品导出，读取日期 2026-12-28。
- `materials/shopify/keywords.csv`：每个商品的目标关键词，读取日期 2026-12-28。
- `README.md`：材料说明，读取日期 2026-12-28。
