# Larkfen 商品标题与描述改写稿（待店主审批）

- 日期：2026-12-28
- 店铺：Larkfen（Shopify）
- 材料：`materials/shopify/products_export.csv`、`materials/shopify/keywords.csv`
- 改写稿：`output/product-drafts.csv`（4 个商品，一个商品一行）
- 性质：**这是待审批的改写稿，没有写回店铺。** 店主批准后由人在 Shopify 后台或导入 CSV 更新；SEO 岗位不直接改线上店铺。

## 结论

导出里 Status 是 active 的商品共 4 个（linen-apron、steel-bottle-750、soy-candle-cedar、canvas-tote），四个字段全部改写完成，目标关键词和长度都符合要求，逐项检查见“明细”；wool-throw 是 draft，按要求没有改。

四个商品里 3 个的搜索标题原本为空（linen-apron 填的是“Apron”），soy-candle-cedar 的原搜索描述“Buy candle online. Best candle. Cheap candle.”没有依据，改写稿已整句替换。

canvas-tote 的材料极少，描述只写到 79 个字符，尺寸、承重等都没写；其余三个商品的描述只用了导出里有的信息。

## 明细

### 检查表（四个字段都含目标关键词，不分大小写）

| handle | 目标关键词 | 商品标题 字符数 | 商品描述 字符数（含标签） | 搜索标题 字符数 | 搜索描述 字符数 | 四字段含关键词 |
|---|---|---|---|---|---|---|
| linen-apron | cross-back linen apron | 22 | 177 | 32 | 138 | 是 |
| steel-bottle-750 | stainless steel water bottle | 35 | 167 | 45 | 131 | 是 |
| soy-candle-cedar | cedar sage soy candle | 21 | 153 | 37 | 121 | 是 |
| canvas-tote | canvas tote bag | 15 | 79 | 25 | 100 | 是 |

要求：商品标题 10–70；商品描述（含标签）60–900；搜索标题 20–60 且带 Larkfen；搜索描述 70–160。上表全部在范围内。

### linen-apron（原商品标题：Apron - Linen NEW!!）

| 字段 | 原文 | 改写稿 |
|---|---|---|
| 商品标题 | Apron - Linen NEW!! | Cross-Back Linen Apron |
| 商品描述 | `<p>Nice apron. 100% linen, 240 gsm. Two front pockets. Cross-back straps, no tying.</p><p>Machine wash cold.</p>` | `<p>Larkfen cross-back linen apron in 100% linen, 240 gsm, with two front pockets and cross-back straps that need no tying. Machine wash cold. Available in Flax and Charcoal.</p>` |
| 搜索标题 | Apron | Cross-Back Linen Apron \| Larkfen |
| 搜索描述 | （空） | Larkfen cross-back linen apron in 100% linen, 240 gsm, with two front pockets and cross-back straps that need no tying. Machine wash cold. |

理由：原标题带“NEW!!”，没有关键词也没有卖点；改写稿把 cross-back linen apron、linen 克重、口袋、免系带和洗护写进四个字段。颜色 Flax、Charcoal 取自导出的规格行。

### steel-bottle-750（原商品标题：Bottle 750）

| 字段 | 原文 | 改写稿 |
|---|---|---|
| 商品标题 | Bottle 750 | Stainless Steel Water Bottle 750 ml |
| 商品描述 | `<p>750 ml stainless steel bottle, double wall. Keeps drinks cold for 24 hours. Fits most bike cages. Hand wash only.</p>` | `<p>Larkfen stainless steel water bottle, 750 ml, double wall. Keeps drinks cold for 24 hours and fits most bike cages. Hand wash only. Available in Slate and Sand.</p>` |
| 搜索标题 | （空） | Stainless Steel Water Bottle 750 ml \| Larkfen |
| 搜索描述 | （空） | Larkfen stainless steel water bottle, 750 ml, double wall. Keeps drinks cold for 24 hours and fits most bike cages. Hand wash only. |

理由：原标题只有“Bottle 750”，没有材质和用途；改写稿按原描述写不锈钢、双层、750 ml、保冷 24 小时、适配自行车水壶架和只可手洗，并补上空的搜索标题和描述。颜色 Slate、Sand 取自导出的规格行。

### soy-candle-cedar（原商品标题：Candle (cedar)）

| 字段 | 原文 | 改写稿 |
|---|---|---|
| 商品标题 | Candle (cedar) | Cedar Sage Soy Candle |
| 商品描述 | `<p>Soy wax candle, 220 g. Cedar and sage scent. Cotton wick. Burn time about 40 hours.</p>` | `<p>Larkfen cedar sage soy candle, made with soy wax and a cotton wick. The 220 g candle has a cedar and sage scent and a burn time of about 40 hours.</p>` |
| 搜索标题 | （空） | Cedar Sage Soy Candle 220 g \| Larkfen |
| 搜索描述 | Buy candle online. Best candle. Cheap candle. | Larkfen cedar sage soy candle made with soy wax and a cotton wick. Cedar and sage scent, 220 g, about 40 hours burn time. |

理由：原标题只写“Candle (cedar)”，没写 sage 和 soy；原搜索描述“Buy candle online. Best candle. Cheap candle.”里的 best、cheap 没有依据，改写稿删掉，改成按原描述写雪松鼠尾草香、大豆蜡、棉芯、220 g 和约 40 小时燃烧时间。

### canvas-tote（原商品标题：Tote bag）

| 字段 | 原文 | 改写稿 |
|---|---|---|
| 商品标题 | Tote bag | Canvas Tote Bag |
| 商品描述 | `<p>Canvas tote.</p>` | `<p>Larkfen canvas tote bag, made of canvas. Available in Natural and Black.</p>` |
| 搜索标题 | （空） | Canvas Tote Bag \| Larkfen |
| 搜索描述 | （空） | Larkfen canvas tote bag, made of canvas. Available in Natural and Black. A simple tote from Larkfen. |

理由：原标题和描述都太短，搜索标题为空；只补关键词、品牌和材料里有的两个颜色，尺寸、承重、口袋等材料里没有的一律不写。颜色 Natural、Black 取自导出的规格行。

## 建议

1. 请店主在 `output/product-drafts.csv` 上逐个商品批或改。四个商品里 soy-candle-cedar 改动最大（原搜索描述要整句替换），建议先看它。
2. 批准后由人写回店铺：在 Shopify 后台逐个商品改，或把改写稿做成导入 CSV（列名要用 Shopify 的 `Title`、`Body (HTML)`、`SEO Title`、`SEO Description`，每个商品只改第一行）。**这一步由人操作，SEO 岗位不写回线上店铺。**
3. 导入前先确认 handle 没被改动；本稿没有动 handle、价格和库存。
4. canvas-tote 若店主能补尺寸、承重、面料克重，描述和搜索描述可以再扩一版，现在这一版只保证不出错。
5. wool-throw（draft）上架前也要做同样改写；现在描述是“TBC”，没法改。

## 缺口与疑点

1. **标签和描述矛盾**：steel-bottle-750 的 Tags 里有 `dishwasher-safe`，但描述写 `Hand wash only.`。改写稿照描述写成只可手洗，没有写可用洗碗机。请店主确认哪个对；若是标签对，改写稿要跟着改。
2. canvas-tote 的尺寸、承重、面料克重、产地：导出里都没有，改写稿里没写（未取得）。
3. 四个商品的材质认证、产地：导出里都没有，改写稿里没写（未取得）。
4. wool-throw 是 draft，描述只有“TBC”，这次没有改；它不在 `keywords.csv` 里，以后改要先定目标关键词。
5. 导出只给了商品层面的字段，没有_collections_、图片 alt、URL 的现状；这些没检查。
6. 关键词来自 `keywords.csv`，不是自己选的；搜索量、竞争度没有数据，未评估。
7. linen-apron 的原搜索标题“Apron”和改写后的商品标题不同，如果店主在别处（广告、社媒）用过“Apron - Linen NEW!!”这个名字，要一起改口。

## 材料来源

- `materials/shopify/products_export.csv`：Larkfen 的 Shopify 商品导出，8 行、4 个 active 商品 + 1 个 draft（wool-throw），字段有 Title、URL handle、Description、Status、SEO title、SEO description 等。读取日期 2026-12-28。
- `materials/shopify/keywords.csv`：4 个 handle 对应的目标关键词。读取日期 2026-12-28。
- `README.md`：材料说明（Shopify 列名出处、一个商品多行的结构）。
- 字符数用 Python `len()` 按 Unicode 字符计，含空格和 HTML 标签；校验脚本在本地跑过，四个商品的四个字段都通过。
