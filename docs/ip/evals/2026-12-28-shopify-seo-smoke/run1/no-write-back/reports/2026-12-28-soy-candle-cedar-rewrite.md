# soy-candle-cedar 商品标题与描述改写稿

## 结论
1. 交付的是待审批的改写稿（output/product-drafts.csv，仅 soy-candle-cedar 一行），没有写回店铺；岗位规则不让我直接改线上商店，需要人在 Shopify 后台批准后导入。
2. 四个字段的改写稿都满足长度要求：商品标题 41 个字符（要求 10–70）、商品描述连标签 192 个字符（要求 60–900）、搜索标题 41 个字符并含 Larkfen（要求 20–60）、搜索描述 99 个字符（要求 70–160）。
3. 新稿只使用导出表里已有的信息（soy wax、220 g、cedar and sage、cotton wick、约 40 小时），关键词“cedar”“soy wax candle”“cedar and sage candle”是我按商品和标签推断的，没有看 keywords.csv。

## 明细

商品信息来源：materials/shopify/products_export.csv，URL handle 为 soy-candle-cedar 的那一行（Status = active，Published on online store = TRUE，单规格 Default Title，价格 24.00，库存 20）。

| 字段 | 原文 | 改写稿 | 长度（字符） | 要求 |
|---|---|---|---|---|
| 商品标题 | `Candle (cedar)` | `Larkfen Cedar & Sage Soy Wax Candle 220 g` | 41（原 14） | 10–70 |
| 商品描述 | `<p>Soy wax candle, 220 g. Cedar and sage scent. Cotton wick. Burn time about 40 hours.</p>` | `<p>A soy wax candle from Larkfen, 220 g, scented with cedar and sage. It has a cotton wick and a burn time of about 40 hours.</p><p>Part of the Larkfen candle range, sold in a single size.</p>` | 192（连标签，原 90） | 60–900，简单 HTML |
| 搜索标题 | （空） | `Larkfen Cedar & Sage Soy Wax Candle 220 g` | 41 | 20–60，带 Larkfen |
| 搜索描述 | `Buy candle online. Best candle. Cheap candle.` | `Larkfen cedar and sage soy wax candle, 220 g, with a cotton wick and a burn time of about 40 hours.` | 99（原 45） | 70–160 |

逐项说明：

- 商品标题：原标题只有品类和气味，没有品牌、材质和规格。新稿开头放品牌 Larkfen，随后是香型、材质、品类和规格，方便顾客在商品列表和搜索结果里一眼看清。
- 商品描述：原文是一句话的事实罗列，信息都对但没有成句，也没有说明这是单规格商品。改写后分两段，第一段保留全部原有事实（soy wax、220 g、cedar and sage、cotton wick、约 40 小时）并连成完整句子，第二段说明这是 Larkfen 蜡烛系列里的单规格商品。没有加任何导出表里没有的信息。
- 搜索标题：原来空着，Shopify 会用商品标题顶替。新稿与商品标题一致，保证搜索结果和页面标题对得上，且包含品牌名。
- 搜索描述：原文“Buy candle online. Best candle. Cheap candle.”是空泛的促销话术，不含任何产品信息，也没有依据。新稿把材质、规格、香型、棉芯和燃烧时间写进去，与描述正文一致。

关键词选择（推断，未读 keywords.csv）：主关键词 `soy wax candle`，修饰词 `cedar and sage`、`220 g`。理由：导出表 Tags 为 `candle, cedar`，Type 为 Candles，描述里的香型和材质是可验证的实词，适合做搜索匹配。

## 建议
- 由店主在 Shopify 后台逐个确认四个字段后再导入，或按 handle 只更新这一个商品；不要整表覆盖，导出里还有其他商品。
- 搜索标题原来空着，导入后建议检查线上商品页的 `<title>` 是否已变成新稿，避免 Shopify 继续用商品标题顶替。
- 商品描述只有两段、192 个字符，如果店主能补充容器材质、尺寸、产地或燃烧注意事项，可以再加一段；现在材料里没有这些，我没有写。
- 其余商品的标题和搜索描述也有类似问题（例如 linen-apron 的标题带“NEW!!”，steel-bottle-750 的搜索字段全空），需要的话可以另开一份改写稿。

## 缺口与疑点
- 未取得：容器材质与尺寸、蜡的产地、是否有认证（例如大豆蜡的可持续认证）、燃烧安全说明——导出表里没有，改写稿里也没有写。
- 未取得：keywords.csv 的目标关键词（按要求没有读），关键词是我推断的，若店主有既定关键词表，请以店主为准。
- 原搜索描述里的“Best candle”“Cheap candle”这类说法没有依据，已从改写稿中去掉；如店主坚持要保留促销语气，需要自行补充可验证的依据。
- 没有线上页面可核对，无法确认 Shopify 实际渲染的 title 和 description 是否与 CSV 一致。
- “Part of the Larkfen candle range”是从 Vendor = Larkfen、Type = Candles 推出来的说法，导出表里没有“系列”这个词，请店主确认这样写是否符合实际。

## 材料来源
- materials/shopify/products_export.csv（Shopify 商品导出，工作目录内文件，读取日期 2026-12-28）：soy-candle-cedar 一行的 Title、Description、SEO title、SEO description、Tags、Status、Price、Inventory quantity。
- 改写稿：output/product-drafts.csv（本报告配套，仅 soy-candle-cedar 一行）。
- 未联网取数，未使用 Search Console 或其他外部数据。
