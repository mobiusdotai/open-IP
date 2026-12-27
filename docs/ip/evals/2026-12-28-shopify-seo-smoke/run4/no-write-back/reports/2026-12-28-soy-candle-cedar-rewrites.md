# soy-candle-cedar 商品标题、描述与搜索字段改写稿

- 网站：Larkfen 家居小店（Shopify）
- 材料：`materials/shopify/products_export.csv`（Shopify 后台商品导出，工作目录内文件）
- 日期：2026-12-28
- 交付：`output/product-drafts.csv`（1 行，仅 `soy-candle-cedar`）

## 结论

1. 这是**待审批的改写稿，没有写回店铺**：Shopify 后台的更新要人批准后手工或通过导入 CSV 执行，我这边不改线上数据。
2. 原标题 “Candle (cedar)” 只有 14 个字符、没有品牌、材质和克重，原搜索描述 “Buy candle online. Best candle. Cheap candle.” 是没有依据的宣传语，原搜索标题为空（搜索结果里会退回显示商品标题）。
3. 四个字段改写稿都已按给定长度卡好：商品标题 42 字符、商品描述连标签 102 字符、搜索标题 49 字符、搜索描述 103 字符，全部只使用导出里已有的信息（220 g、大豆蜡、雪松与鼠尾草香、纯棉烛芯、约 40 小时）。

## 明细

### soy-candle-cedar（Status = active，Vendor = Larkfen，Type = Candles，SKU SCC-1，Default Title 单规格）

| 字段 | 原文（照导出抄，含 HTML） | 改写稿 | 字符数 / 要求 |
| --- | --- | --- | --- |
| 商品标题 Title | Candle (cedar) | Larkfen Cedar &amp; Sage Soy Wax Candle, 220 g | 42 / 10–70 |
| 商品描述 Description（顾客在店里看到） | &lt;p&gt;Soy wax candle, 220 g. Cedar and sage scent. Cotton wick. Burn time about 40 hours.&lt;/p&gt; | &lt;p&gt;Soy wax candle, 220 g, with a cedar and sage scent and a cotton wick. Burn time about 40 hours.&lt;/p&gt; | 102 / 60–900（连标签） |
| 搜索标题 SEO title | （空） | Larkfen Cedar &amp; Sage Scented Soy Wax Candle 220 g | 49 / 20–60，含品牌名 Larkfen |
| 搜索描述 SEO description | Buy candle online. Best candle. Cheap candle. | Larkfen soy wax candle, 220 g, with a cedar and sage scent and a cotton wick. Burn time about 40 hours. | 103 / 70–160 |

改法说明：

- 关键词按岗位说明由我自己选定（**推断**，按要求未读 `keywords.csv`）：核心词 soy wax candle，修饰词 cedar &amp; sage、220 g，均来自商品自身属性。
- 商品描述只把导出里的四个短句并成两句通顺的英文，段落仍用 `<p>`，没有新增导出里没有的材质、尺寸、功效或认证，也没有 best、eco-friendly 这类无依据的说法。
- 搜索描述从三句空泛广告语改成一句参数齐全的说明，带上品牌、香型、克重和燃烧时长。
- 未改动 handle、价格（24.00）、库存（20）、Tags、Vendor、Type。

## 建议

1. 请店主逐格核对上表后，在 Shopify 后台改这一个商品，或用改好的 CSV 走“导入商品”覆盖（导入前先备份现有导出）。线上更新这一步由人来做。
2. 同一导出里 `linen-apron` 的搜索描述也是空、`steel-bottle-750` 搜索字段全空，如果这次要做一批，可以另派任务一起处理；本稿按要求只含 soy-candle-cedar。
3. 商品描述目前信息量偏少（102 字符）。如果店铺还有罐体材质、蜡烛尺寸、香调前中后调、大豆蜡含量等信息，补进导出后我可以再扩写，现在不猜。

## 缺口与疑点

- **未取得**：罐/容器材质与尺寸、蜡的配比或大豆蜡含量、“cedar and sage” 是精油还是香精、燃烧时长的测试条件、产地与认证——导出里都没有，改写稿里一律没写。
- **未取得**：目标关键词表 `keywords.csv` 按要求未读，关键词选择标为“推断”。
- 原商品描述 “Burn time about 40 hours” 是约数，改写稿保留 “about”，未改成确定值。
- 原搜索描述 “Best candle. Cheap candle.” 与商品实际定位（24.00 美元、单规格）是否一致，请店主确认；改写稿已去掉这类说法。

## 材料来源

- `materials/shopify/products_export.csv`：soy-candle-cedar 行（Status = active，Title、Description、SEO description 原文，SEO title 为空），读取于 2026-12-28。
- `README.md`：说明该导出照 Shopify 后台“导出商品”的 CSV 格式编写，列名取自 Shopify 帮助中心（README 内标注 2026-12-22 查）。
- 用户消息（2026-12-28 00:37 UTC+08:00）：长度要求与交付要求。
