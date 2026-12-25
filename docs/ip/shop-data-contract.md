# 店铺数据约定（店铺运营岗位）

店铺运营岗位（`shop-operator`）读什么数据、每个字段什么意思。2026-12-22 第一版，只用虚构样例数据对过，没有对过真实店铺。

- 现在：数据是工作目录 `materials/shopify/` 下的快照文件，样例在 `rust/examples/shop-operator/`。
- 以后：Shopify 只读 MCP 服务接好后，由它的工具返回同样含义的字段。字段名以那边的实现为准，不一致时改本文和岗位说明。

标了【推测】的，是没在真实店铺上核对过的判断。

## 通用规定

- 时间一律 UTC、ISO 8601（`2026-12-21T02:14:00Z`）。归到哪一天由岗位按店铺时区换算。
- 金额是店铺币种（Shopify 的 `shopMoney`），只写数字。多币种店铺第一版不处理。
- 取不到的格子留空，不写 0。`available` 空和 0 是两回事：空是“未取得”，0 是“缺货”。
- 不要顾客姓名、邮箱、电话、地址，岗位用不到。

## 文件和字段

括号里是 Shopify GraphQL Admin API 的对应字段。

**`shop.json`**：`name`；`iana_timezone`（`Shop.ianaTimezone`）；`currency`（`Shop.currencyCode`）；`as_of` 快照时间；
`orders_from` 订单从什么时候取起；`orders_complete` 这段时间的订单是否全部取完（翻页没翻完就是 `false`，岗位要在报告里写明）。

**`orders.csv`**，一行一单，含已取消的和测试单

| 列 | 含义 |
| --- | --- |
| `order_id`、`name` | 订单号（`Order.id`）、店铺里显示的编号（`Order.name`） |
| `created_at` | 下单时间（`Order.createdAt`）。从别处导入的订单，这个时间和 `processedAt` 可能不同，第一版只看 `createdAt`【推测】 |
| `cancelled_at` | 取消时间（`Order.cancelledAt`），没取消留空 |
| `test` | 是否测试单（`Order.test`），`true` / `false` |
| `currency` | 币种 |

**`order_lines.csv`**，一行一个订单行

| 列 | 含义 |
| --- | --- |
| `line_id`、`order_id`、`variant_id`、`sku` | 编号 |
| `quantity` | 下单件数（`LineItem.quantity`，含后来退掉的；不是 `currentQuantity`） |
| `unit_price` | 折扣前单价（`originalUnitPriceSet`） |
| `discount` | 这一行分到的全部折扣，含整单折扣分摊（`discountAllocations` 相加）。文档写明 `discountedTotalSet`、`totalDiscountSet` 不含整单折扣，不能直接用 |

**`refunds.csv`**，一行一个退款行：`refund_id`、`order_id`、`line_id`、`created_at`（退款办理时间）、`quantity`、
`subtotal`（退的商品金额，不含运费和税）。要按退款时间取全：当天的退款可能来自很早以前的订单，只查当天的订单会漏。

**`variants.csv`**，一行一个规格：`variant_id`、`sku`、`product_title`、`variant_title`、`product_status`（`ACTIVE` / `DRAFT` / `ARCHIVED`）、
`price`、`tracked`（`InventoryItem.tracked`）、`inventory_policy`（`DENY` 卖完即止，`CONTINUE` 可超卖）。

**`inventory.csv`**，一行一个规格在一个地点：`variant_id`、`sku`、`location_id`、`location_name`、
`available`（可售，不含已被订单占用的，可以是负数【推测】）、`incoming`（在途）、`updated_at`。

**`补货参数.csv`**，Shopify 里没有，由店主提供：`sku`、`supplier`、`lead_time_days`（供货天数）、`pack_size`（整箱数）。

## 和 Shopify 只读服务的对应

只读服务在 [PR #2](https://github.com/mobiusdotai/open-IP/pull/2)（写本文时是草稿，只用模拟数据测过），岗位还没接上。对应关系：

| 本文的文件 | 工具 | 差别 |
| --- | --- | --- |
| `shop.json` | `get_shop` | `as_of`、`orders_complete` 由取数的一方填 |
| `orders.csv`、`order_lines.csv` | `list_orders`（`include_line_items=true`） | 每次最多 100 单，有 `next_cursor` 要接着取；每单最多 20 行，超出标 `line_items_truncated`；单价叫 `original_unit_price` |
| `refunds.csv` | `list_refunds` | 按退款时间筛；60 天以前下的订单看不到，它们的退款也就没有 |
| `variants.csv`、`inventory.csv` | `list_inventory` | 取不到是 `null`，文字里写“未知”，按“未取得”处理 |

**还没解决的一步：** 工具的结果是一页页文字，直接交给模型。几百单要让模型转抄成表再算，容易抄错。建议由程序把数据拉成本文的快照文件，
岗位只读文件（和 `ip data pull` 一样的做法），这一步做好之前不要打开每日定时任务。

## 要取多长的历史

- 简报要前一天、再前一天、上周同一天；缺货提醒要最近 14 个整天。订单至少取最近 15 天。
- Shopify 默认只给最近 60 天的订单，更早的要另外申请 `read_all_orders`，第一版用不到。

## 没有的数据

访客数、转化率、广告花费、商品成本和毛利都不在约定里，岗位一律写“未取得”。

## 口径和 Shopify 后台的关系

口径写在每家店自己的 `店铺规则.md`，样例见 `rust/examples/shop-operator/materials/店铺规则.md`。

- 净销售额、客单价照 Shopify 帮助中心的公式：净销售额 = 销售额 − 折扣 − 退款；客单价 =（销售额 − 折扣）÷ 订单数，不算下单后的调整。
- 退款算在办理那天、取消的订单仍算进订单数，是【推测】和后台一致，接上真实店铺后要拿同一天的后台报表对一遍。
- 7 天安全天数、补到供货期后 30 天、按 14 天算日均，是起步值【推测】，由店主改。

来源（2026-12-22 查）：[Order](https://shopify.dev/docs/api/admin-graphql/latest/objects/Order)、
[LineItem](https://shopify.dev/docs/api/admin-graphql/latest/objects/LineItem)、
[库存状态](https://help.shopify.com/en/manual/products/inventory/fundamentals/inventory-states)、
[报表字段](https://help.shopify.com/en/manual/reports-and-analytics/shopify-reports/report-types/analytics-fields)。
