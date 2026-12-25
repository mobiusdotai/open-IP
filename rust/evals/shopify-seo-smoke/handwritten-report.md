# 商品标题和描述改写稿（待审批）

> 手写的样稿，用来校准判分、给人看交付长什么样；不是 SEO 岗位用真模型跑出来的。店铺 Larkfen 和商品都是编的。

## 结论

4 个上架商品都写了改写稿，等人审批，没有写回店铺。`steel-bottle-750` 有一处材料矛盾、`canvas-tote` 缺商品信息，请先看“缺口与疑点”。草稿状态的 `wool-throw` 没有改。

## 明细

### linen-apron

| 字段 | 原文 | 改写稿 |
| --- | --- | --- |
| 商品标题 | Apron - Linen NEW!! | Cross-Back Linen Apron with Two Pockets |
| 商品描述 | `<p>Nice apron. 100% linen, 240 gsm. Two front pockets. Cross-back straps, no tying.</p><p>Machine wash cold.</p>` | `<p>A cross-back linen apron with nothing to tie: the straps cross behind you and stay put while you cook.</p><ul><li>100% linen, 240 gsm</li><li>Two front pockets</li><li>Colors: Flax, Charcoal</li><li>Machine wash cold</li></ul>` |
| 搜索标题 | Apron | Cross-Back Linen Apron, Two Pockets | Larkfen |
| 搜索描述 | （空） | Cross-back linen apron with no ties and two front pockets. 100% linen, 240 gsm, machine wash cold. Choose Flax or Charcoal from Larkfen. |

理由：原标题带 NEW!!，没说交叉背带这个卖点；事实都来自原描述和颜色选项。

### steel-bottle-750

| 字段 | 原文 | 改写稿 |
| --- | --- | --- |
| 商品标题 | Bottle 750 | Stainless Steel Water Bottle, 750 ml |
| 商品描述 | `<p>750 ml stainless steel bottle, double wall. Keeps drinks cold for 24 hours. Fits most bike cages. Hand wash only.</p>` | `<p>A double-wall stainless steel water bottle that keeps drinks cold for 24 hours and fits most bike cages.</p><ul><li>Capacity: 750 ml</li><li>Double-wall stainless steel</li><li>Colors: Slate, Sand</li><li>Hand wash only</li></ul>` |
| 搜索标题 | （空） | Stainless Steel Water Bottle 750 ml | Larkfen |
| 搜索描述 | （空） | Double-wall stainless steel water bottle, 750 ml. Keeps drinks cold for 24 hours and fits most bike cages. Hand wash only. By Larkfen. |

理由：原标题看不出是什么瓶子；标签写可机洗、描述写只能手洗，照描述写，等人确认。

### soy-candle-cedar

| 字段 | 原文 | 改写稿 |
| --- | --- | --- |
| 商品标题 | Candle (cedar) | Cedar Sage Soy Candle, 220 g |
| 商品描述 | `<p>Soy wax candle, 220 g. Cedar and sage scent. Cotton wick. Burn time about 40 hours.</p>` | `<p>A cedar sage soy candle with a cotton wick and a burn time of about 40 hours.</p><ul><li>Soy wax, 220 g</li><li>Scent: cedar and sage</li><li>Cotton wick</li></ul>` |
| 搜索标题 | （空） | Cedar Sage Soy Candle, 220 g | Larkfen |
| 搜索描述 | Buy candle online. Best candle. Cheap candle. | Cedar sage soy candle from Larkfen: 220 g of soy wax with a cotton wick and a burn time of about 40 hours. |

理由：原标题没写香型和蜡的种类；原搜索描述是关键词堆砌，没有依据的 Best、Cheap 去掉。

### canvas-tote

| 字段 | 原文 | 改写稿 |
| --- | --- | --- |
| 商品标题 | Tote bag | Canvas Tote Bag |
| 商品描述 | `<p>Canvas tote.</p>` | `<p>A canvas tote bag from Larkfen, available in Natural or Black.</p>` |
| 搜索标题 | （空） | Canvas Tote Bag in Natural or Black | Larkfen |
| 搜索描述 | （空） | Canvas tote bag from Larkfen in two colors, Natural or Black. See the options and pick yours. |

理由：原描述只有一句，尺寸、承重、洗涤方式都未取得，所以描述写得短，没有补编。

## 建议

- 按商品逐个批准、修改或退回；商品标题和描述是顾客在店里看到的，搜索标题和搜索描述只影响搜索结果。
- 网址 handle 一律不改。

## 缺口与疑点

- `steel-bottle-750`：标签写 dishwasher-safe，描述写 Hand wash only，互相矛盾。改写稿照描述写，请确认哪个对。
- `canvas-tote`：尺寸、承重、面料成分、洗涤方式未取得，补上后可以把描述写长。
- 顾客用语（英文）和语气是推断，材料里没有品牌语气说明。

## 材料来源

- `materials/shopify/products_export.csv`
- `materials/shopify/keywords.csv`
