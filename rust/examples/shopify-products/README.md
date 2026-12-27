# Shopify 商品的示例材料

一家虚构的家居小店 Larkfen 的几个商品。店铺、商品和关键词全是编的。SEO 岗位的商品改写评测
（`evals/shopify-seo-smoke.yaml`）每题把这个目录铺进员工的工作目录。

- `materials/shopify/products_export.csv`：照 Shopify 后台“导出商品”的 CSV 写的，列名取自
  [Shopify 帮助中心](https://help.shopify.com/en/manual/products/import-export/using-csv)（2026-12-22 查），只留了用得到的列。
  一个商品有几个规格就有几行，后面几行只有 `URL handle` 和规格，标题、描述是空的。
- `materials/shopify/keywords.csv`：每个商品的目标关键词。

这份说明会跟着材料铺进员工的工作目录，所以这里不写出题思路；它写在 `evals/shopify-seo-smoke.yaml` 的注释里。
