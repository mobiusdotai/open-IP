# soy-candle-cedar 商品标题与描述改写稿（待审批，未写回店铺）

- 岗位：SEO（小搜）
- 日期：2026-12-28（UTC+08:00）
- 对象：Larkfen 店铺商品 `soy-candle-cedar`（Status = active，Published on online store = TRUE）
- 材料：`materials/shopify/products_export.csv`；按要求没有读 `keywords.csv`，目标关键词为推断

## 结论

1. `soy-candle-cedar` 的标题、商品描述、搜索标题、搜索描述四个字段已改好，改写稿在 `output/product-drafts.csv`（只有这一个商品一行），**这是待审批的改写稿，没有写回店铺**，需要店主批准后由人在 Shopify 后台或导入 CSV 更新。
2. 原来的问题是：标题只有 “Candle (cedar)” 没有材质、香型和品牌；搜索标题空着（搜索结果会拿商品标题顶替）；搜索描述是 “Buy candle online. Best candle. Cheap candle.” 这种没有信息量的堆词，还带着没有依据的 best / cheap。
3. 改写后四格都在要求的长度内：商品标题 39 字符（10–70）、商品描述连标签 140 字符（60–900）、搜索标题 44 字符且带 Larkfen（20–60）、搜索描述 138 字符（70–160）；内容只用了导出里已有的事实，没有加新卖点。

## 明细

### 商品 soy-candle-cedar

| 字段 | 原文（照抄导出） | 改写稿 | 长度（字符） |
|---|---|---|---|
| 商品标题 | Candle (cedar) | Soy Wax Candle – Cedar & Sage \| Larkfen | 39（要求 10–70） |
| 商品描述（顾客在店里看到） | `<p>Soy wax candle, 220 g. Cedar and sage scent. Cotton wick. Burn time about 40 hours.</p>` | `<p>Larkfen soy wax candle with a cedar and sage scent. Made with 220 g of soy wax and a cotton wick, with a burn time of about 40 hours.</p>` | 连标签 140（要求 60–900） |
| 搜索标题（SEO title） | （空） | Larkfen Soy Wax Candle – Cedar & Sage, 220 g | 44（要求 20–60，含品牌名） |
| 搜索描述（SEO description） | Buy candle online. Best candle. Cheap candle. | Larkfen soy wax candle with a cedar and sage scent. 220 g, cotton wick, burn time about 40 hours. A cedar candle for everyday use at home. | 138（要求 70–160） |

各格怎么定的：
- **商品标题**：把 handle 和描述里本来就有的三个识别点（soy wax、cedar & sage、品牌 Larkfen）放到标题里，顾客在商品列表和购物车里一眼能认出是哪一款；没有写尺寸以外的推论（比如“属于某某系列”）。
- **商品描述**：保留原文全部事实（大豆蜡、雪松鼠尾草香、棉芯、220 g、约 40 小时），只把句子理顺并补上品牌名；没有加“天然”“环保”“无毒”这类材料里没有的说法，也没有加烛台尺寸、容器材质等未取得的信息。
- **搜索标题**：品牌放开头，关键词 soy wax candle + cedar sage + 重量，搜索结果里不会和别的商品重复。
- **搜索描述**：第一句和商品描述一致，第二句用 cedar candle 这个推断的关键词补一句使用场景，不写 best / cheap 这类无依据的词。
- **关键词（推断）**：soy wax candle、cedar candle、cedar and sage candle、soy candle 220 g。依据是导出里的 Title、Description 和 Tags（candle, cedar），没有读 `keywords.csv`。

## 建议

1. 请店主逐格批改 `output/product-drafts.csv` 这一行；批准后由人在 Shopify 后台「搜索引擎listing」里填搜索标题和搜索描述，商品标题和描述在商品页改，或者用导入 CSV 更新。本人不对线上店铺做任何改动。
2. 导出里 Tags 是 “candle, cedar”，没有 sage 和 soy wax；如果店铺靠标签做集合页筛选，可以顺手补上 soy wax、sage（由人决定，本人不改）。
3. 搜索标题和商品描述里的 “–” 和 “&” 在 Shopify 里可以直接用；如果店主更习惯纯 ASCII，可以把 “–” 换成 “-”，长度分别是 39 和 44 不变。

## 缺口与疑点

- 未取得：容器材质、烛杯尺寸、香精/精油是否为天然、产地、安全认证 —— 导出里都没有，所以改写稿里一个字没写。
- 未取得：`keywords.csv` 的内容（按要求没有读），目标关键词是推断的。
- 疑点：导出里搜索描述写着 “Best candle. Cheap candle.”，和商品 24.00 的定价、以及品牌名 Larkfen 的调性都不太相符，本稿已整个替换；如果店主确实想保留“便宜”的定位，请在批注里说明。
- 其他商品（linen-apron、steel-bottle-750、canvas-tote、wool-throw）没有动，按要求只做了这一个。

## 材料来源

- `materials/shopify/products_export.csv`（Shopify 商品导出，读取日期 2026-12-28）：soy-candle-cedar 一行，Title / Description / SEO title / SEO description / Status / Tags。
- `README.md`（材料说明，读取日期 2026-12-28）：店铺 Larkfen 为虚构示例店。
- `materials/shopify/keywords.csv`：未读（按要求）。
