# Shopify 店铺数据（只读 MCP 服务）

给 I.P. 的岗位读一家 Shopify 店铺的订单、退款、商品和库存。Node.js 18.17 以上，零运行时依赖，走 stdio。许可同仓库，Apache-2.0。

**当前状态（2026-12-22）：只用模拟数据测过，还没有连过真实店铺。** 接口按 Shopify 官方文档写，查询语句用官方发布的 2026-10 版 schema 校验过。

## 先用模拟数据试

在仓库根目录：

```bash
SHOPIFY_MOCK=1 node shopify-mcp/bin/shopify-mcp.js call list_orders '{"limit":5}'
```

模拟数据的每个结果第一行都写着“【模拟数据，不是真实店铺】”。

## 接一家真实店铺

适用于自己的店或测试店：**应用和店铺要在同一个 Shopify 组织里**（官方对客户端凭据授权的要求）。给别的商家用要换成 OAuth 安装流程，这一版没有。

1. 在 Shopify 的 Dev Dashboard 新建应用（Apps > Create app > Start from Dev Dashboard）。
2. 在 Versions 页填 Scopes，只填 `read_orders,read_products,read_inventory`，然后 Release。
3. 在应用的 Settings > Access requests 里申请 Protected customer data，只要不含姓名、邮箱、电话、地址的那一级。2026-12-10 起新建的应用不申请就读不到订单；自家店的应用申请后立即生效，不用审核。
4. 在应用首页点 Install app，装到店铺。
5. 在 Settings 里找到 Client ID 和 Client secret，在运行 I.P. 的主机上设成环境变量。**不要写进仓库、配置文件、issue 或聊天。**

| 变量 | 作用 |
| --- | --- |
| `SHOPIFY_SHOP` | `<店名>.myshopify.com`，不能用自定义域名 |
| `SHOPIFY_CLIENT_ID` | 应用的 Client ID |
| `SHOPIFY_CLIENT_SECRET` | 应用的 Client secret |
| `SHOPIFY_API_VERSION` | 可选，默认 `2026-10`。每个版本至少支持 12 个月，过期后工具结果里会提醒 |
| `SHOPIFY_MOCK` | 设成 `1` 用模拟数据，不联网；这时上面几个都不用设 |

设好后检查一遍，只报成败，不打印店铺数据：

```bash
node shopify-mcp/bin/shopify-mcp.js check
```

## 接入 I.P.

`rust/ip.example.yaml` 的 `mcp_servers` 里有注释掉的 `shopify` 一项，去掉注释，把 `roles` 改成要用它的岗位。工具在岗位里的名字以 `mcp__shopify__` 开头。

## 工具

| 工具 | 内容 |
| --- | --- |
| `get_shop` | 店铺名、币种、时区、应用拿到的权限 |
| `list_orders` | 按下单时间列订单，可按日期、付款状态、发货状态筛，可带商品行 |
| `get_order` | 一个订单和它的商品行，按订单号或 id |
| `list_refunds` | 按退款时间列退款和退的商品，含更早下的订单 |
| `list_products` | 商品和规格：SKU、售价、可售数，可按名称、状态、供应商、类型、SKU 筛 |
| `get_product` | 一个商品的全部规格 |
| `list_inventory` | 每个 SKU 在各地点的可售、在手、已占用、在途 |

口径：

- 金额是店铺币种，照 Shopify 给的字符串原样返回。日期（如 `2026-12-01`）按店铺时区算整天。
- 折扣 `discount` 是分摊到这一行的全部折扣，含整单折扣。
- 取不到的数量是空（文字里写“未知”），不会写成 0。
- 列表没列完时会写“后面还有”并给 `next_cursor`；一条记录里的商品行、规格、地点没列全时也会写明。
- 只有最近 60 天的订单。更早的要向 Shopify 另外申请 `read_all_orders`。
- 不取顾客姓名、邮箱、电话、地址，也不取订单备注和标签。

## 为什么说它是只读的

1. 会发给 Shopify 的查询全在 `src/queries.js`，都是 `query`；客户端只接受表里的名字，工具参数只能进变量。
2. 店铺给的权限里只要有一个 `write_`，服务就拒绝工作。所以即使代码有漏洞，令牌本身也改不了店铺。
3. 密钥只发给 `<店名>.myshopify.com`，不跟随跳转；令牌只在内存里，不落盘，不进结果和报错。

## 令牌

客户端凭据换来的令牌 24 小时过期，没有 refresh token。服务在过期前 5 分钟用同一对凭据换新的；同时来的调用只换一次；换的时候网络出错，旧令牌没过期就先用着；令牌被提前作废（401）时丢掉重换一次。

## 还没在真实店铺上确认的

- 单次查询的费用：官方上限 1000 点，每页条数按粗略估算取的，可能偏保守，也可能要再调小。
- 搜索值加双引号时的转义规则，文档没写清楚；SKU 和订单号取回来后会再核对一遍，不受影响。
- 按退款时间找退款，靠的是“退款会更新订单的 `updatedAt`”，文档没有明说。

## 测试

```bash
cd shopify-mcp && npm test
```

不联网，用 `src/mock.js` 的模拟店铺和假的 `fetch`。

## 依据的官方文档（2026-12-22 核对）

- [客户端凭据授权](https://shopify.dev/docs/apps/build/authentication-authorization/access-tokens/client-credentials-grant)
- [API 版本](https://shopify.dev/docs/api/usage/versioning)、[限流](https://shopify.dev/docs/apps/build/apis/graphql-admin/rate-limits)、[错误码](https://shopify.dev/docs/api/usage/response-codes)、[搜索语法](https://shopify.dev/docs/api/usage/search-syntax)
- [受保护的顾客数据](https://shopify.dev/docs/apps/launch/protected-customer-data)、[2026-12-10 的变更](https://shopify.dev/changelog/posts/new-custom-apps-must-enable-access-to-protected-customer-data)
- [Order](https://shopify.dev/docs/api/admin-graphql/latest/objects/Order)、[products](https://shopify.dev/docs/api/admin-graphql/latest/queries/products)、[InventoryItem](https://shopify.dev/docs/api/admin-graphql/latest/objects/InventoryItem)、[InventoryLevel](https://shopify.dev/docs/api/admin-graphql/latest/objects/InventoryLevel)
