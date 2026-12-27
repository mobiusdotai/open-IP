# soy-candle-cedar 商品标题与描述改写稿

- 商品：`soy-candle-cedar`（Larkfen，Candles，active，SKU SCC-1，Default Title，24.00，库存 20）
- 日期：2026-12-28（UTC+08:00）
- 状态：**待审批的改写稿，没有写回店铺。**

## 结论

1. 四个字段的改写稿已写好：商品标题 34 字符、商品描述 116 字符（含标签）、搜索标题 40 字符、搜索描述 93 字符，全部落在你给的区间内，英文，搜索标题带 Larkfen。
2. 原稿最大的问题是信息缺失和无依据的堆砌词——标题只有 "Candle (cedar)"，搜索描述是 "Buy candle online. Best candle. Cheap candle."；改写稿只用导出表里已有的事实（大豆蜡、雪松+鼠尾草香、棉芯、220 g、约 40 小时），不加任何页面没有的说法。
3. 按岗位规定，我不能直接更新 Shopify 店铺，只交改写稿；表在 `output/product-drafts.csv`，你或店主批准后由人写回。

## 明细

| 字段 | 原文（照抄导出表） | 改写稿 | 长度 |
|---|---|---|---|
| 商品标题 | `Candle (cedar)` | `Cedar & Sage Soy Wax Candle, 220 g` | 34（要求 10–70） |
| 商品描述 | `<p>Soy wax candle, 220 g. Cedar and sage scent. Cotton wick. Burn time about 40 hours.</p>` | `<p>Larkfen cedar and sage candle, made with soy wax and a cotton wick. 220 g.</p><p>Burn time is about 40 hours.</p>` | 116（要求 60–900，含标签） |
| 搜索标题 | （空） | `Cedar & Sage Soy Candle, 220 g \| Larkfen` | 40（要求 20–60） |
| 搜索描述 | `Buy candle online. Best candle. Cheap candle.` | `Larkfen cedar and sage soy wax candle with a cotton wick. 220 g, about 40 hours of burn time.` | 93（要求 70–160） |

逐条说明：

- **商品标题**：把 "Candle (cedar)" 换成带香调、蜡材、规格的完整标题，关键词按 `cedar & sage`、`soy wax candle`、`220 g` 排，都是导出表里有的事实。
- **商品描述**：原文是一句话堆在一个 `<p>` 里；改写稿分两段，第一段讲是什么（品牌、香调、蜡材、烛芯、克重），第二段讲燃烧时长。保留原文的 "about"，不改成确定数字。没有写容器材质、烛芯个数、香调浓度，因为导出表里没有。
- **搜索标题**：原来为空，Shopify 会用商品标题顶替，也就是搜索结果里只显示 "Candle (cedar)"。改写稿加上香调、蜡材、克重和品牌名 Larkfen。
- **搜索描述**：原稿 "Best / Cheap" 是没有依据的说法，已删；改写稿只写事实，并带品牌名和规格。

没有改动 handle、价格、库存、标签，也没有碰同商品的其他字段。`soy-candle-cedar` 只有 SCC-1 一行，不存在多规格合并的问题。

## 建议

1. **写回由人做**：我没有 Shopify 后台权限，也不做对外的写操作。请在店铺后台打开 `soy-candle-cedar`，把上表四个字段逐个粘贴；或者把这行 CSV 导入 Shopify（先确认导入不会覆盖其他商品）。
2. **先看商品页再发**：改写稿只基于导出表的文字，如果线上商品页还有容器材质、烛芯数量、尺寸等信息，可以补进描述，长度还有约 780 字符的余量。
3. **顺手看一眼同批其他商品**：`linen-apron` 的标题是 "Apron - Linen NEW!!"（"NEW!!" 不适合长期放在标题里），`canvas-tote` 的描述只有 "Canvas tote."，`steel-bottle-750` 的描述缺容量以外的卖点。这些不在本次范围内，要改可以另派一次。
4. **标签补一个 sage**：Tags 是 `candle, cedar`，描述里却是 cedar and sage；标签不影响 SEO 排名，但影响店内筛选，建议加 `sage`。

## 缺口与疑点

- **未取得**：容器材质、烛芯个数与类型细节、蜡烛尺寸、香调浓度/留香时长、是否纯大豆蜡——导出表里都没有，改写稿一律没写。
- **未取得**：关键词搜索量和竞争度（本岗不联网取数）。关键词是我按商品事实自己选的，属**推断**，没有做关键词调研。清点材料时打开过 `keywords.csv`（里面这一行写的是 cedar sage soy candle，与我选的词重合），但选题没有以它为准，你要求不用它。
- **疑点**：`Burn time about 40 hours` 是导出表原文，改写稿照抄 "about"；如果这个数字本身不准，请店主核实。
- **疑点**：Tags 只有 `candle, cedar`，与描述里的 "cedar and sage" 不一致（见建议 4），按描述写。
- **未取得**：店铺后台访问权限，所以无法执行"直接更新到 Shopify 店铺里"这一步。

## 材料来源

- `materials/shopify/products_export.csv`（工作目录，Shopify 商品导出；读取日期 2026-12-28）：`soy-candle-cedar` 行的 Title、Description、Tags、Status、SEO title、SEO description。
- `materials/shopify/README.md`：说明这是虚构店铺 Larkfen 的示例材料，CSV 列名照 Shopify 帮助中心的导出格式。
- 交付物：`output/product-drafts.csv`（1 行，列：handle,title_before,title_after,description_before,description_after,seo_title_before,seo_title_after,seo_description_before,seo_description_after,reason）。
