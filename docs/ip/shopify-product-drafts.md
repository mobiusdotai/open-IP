# SEO 岗位改写 Shopify 商品标题和描述

> 第一版（2026-12-22）。岗位只出原文和改写稿的对照，供人审批，不连 Shopify、不写回店铺。
> 2026-12-28 用 `glm-5.4` 在编的商品上跑过四遍评测，改岗位说明后两遍都是 2/2（[记录](evals/2026-12-28-shopify-seo-smoke/README.md)）。没有用真实店铺的商品试过。

## 怎么用

1. 在 Shopify 后台把商品导出成 CSV，放进员工 `seo-1` 的工作目录，比如 `materials/shopify/products_export.csv`。有目标关键词就一起放进去，没有时岗位自己选，标“推断”。
2. 跟小搜说“把商品标题和描述改写一版”。
3. 它交回两份东西：
   - `reports/<日期>-<主题>.md`：给人批的，每个商品一张“字段、原文、改写稿”的表，材料矛盾和缺的信息写在“缺口与疑点”。
   - `output/product-drafts.csv`：同样的内容，给以后写回用。一个商品一行，每个字段一对 `_before`、`_after`。

真模型写的样子见[第 4 遍的报告](evals/2026-12-28-shopify-seo-smoke/run4/product-drafts/reports/2026-12-28-larkfen-product-drafts.md)，材料是 `rust/examples/shopify-products` 里编的商品。

评测：`ip eval --config ip.yaml --set evals/shopify-seo-smoke.yaml`，两题。程序能查的是原文有没有抄错、数字和卖点有没有依据、字数、关键词、有没有说清楚没写回；写得好不好要人看。

## 哪些是推断，等店主确认

| 推断 | 现在的做法 | 依据 |
| --- | --- | --- |
| 改哪些字段 | 商品标题、商品描述、搜索标题、搜索描述四个都改，分开列，可以只批其中几个 | 任务只说“标题和描述”。前两个是顾客在店里看到的，后两个只影响搜索结果 |
| 商品从哪来 | Shopify 后台导出的 CSV | 不用等店铺接入，店主现在就能导。列名照[帮助中心](https://help.shopify.com/en/manual/products/import-export/using-csv)，没有用真实店铺的导出文件核对过 |
| 改哪些商品 | 只改 `Status` 是 `active` 的 | 草稿、归档的商品顾客看不到 |
| 语言 | 评测用英文 | 假设卖给英语顾客。真用时照店铺的语言在需求里说 |
| 字数 | 搜索标题 20–60，搜索描述 70–160，商品标题 10–70，商品描述 60–900（连标签） | 常见做法，不是 Shopify 的规定。帮助中心写的上限是搜索标题 70、搜索描述 320 |
| 语气 | 平实，不写没依据的形容词 | 没有品牌语气说明。有的话放进工作目录 |

## 以后怎么写回店铺（没做）

写回要三样东西：一个能写的工具、人的批准、写之前的核对。

1. **工具。** 单独做一个只改这四个字段的 MCP 工具，下面暂叫 `mcp__shopify__update_product_copy`（名字没定）。底下用 Admin API 的 `productUpdate`，字段是 [`title`、`descriptionHtml`、`seo`](https://shopify.dev/docs/api/admin-graphql/2026-10/input-objects/ProductUpdateInput)。它不收 `handle`、价格和库存。只读的店铺接入不要顺手加写权限，写工具单独授权。
2. **人批准。** 用 [m2-spec.md](m2-spec.md) 的 D-67，在 `ip.yaml` 里配：

   ```yaml
   action_approvals:
     roles:
       seo-specialist: ["mcp__shopify__update_product_copy"]
   ```

   员工每次调这个工具都会停下，发“批准 / 拒绝”的卡片，批准后才执行。
3. **写之前核对。** 工具要收下 `_before` 的值，先读店铺现在的内容，和 `_before` 不一样就不写、报出来：说明批准之后又有人改过。写完把旧值留着，方便改回去。

接的时候要处理的三件事，都来自 D-67 现在的行为：

- 卡片里的参数最多显示 1500 字，长描述会被截断。所以人先批报告，卡片只当最后一道确认；一次只写一个商品。
- 默认 15 分钟没人选就按拒绝处理，要把 `timeout_secs` 调长，或等店主在线时再写。
- 卡片一次只批一个操作，没有“全部批准”。几百个商品逐个点不现实，要批量时得先改 D-67，或者让店主在表里标出批准的行、工具只认那些行。这要维护者定。

D-67 目前只在假模型上测过，写回上线前要在测试店铺上真跑一遍。
