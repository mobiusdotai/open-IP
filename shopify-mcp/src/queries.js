// 这个包会发给 Shopify 的全部 GraphQL 文档。只有 query，没有 mutation；client.js 只接受这张表里的名字，
// 工具参数只能进变量，不能拼进文档。要加新的读取，在这里加一条并写明它要的权限。
//
// 故意不取客户姓名、邮箱、电话、地址、订单备注和标签：岗位分析用不到，取了就会进模型的上下文。
// 字段按 2026-10 版的 Admin GraphQL schema 写。单次查询的费用不能超过 1000 点，每页条数（pageSize）按这个上限保守估的。

const MONEY = 'shopMoney { amount currencyCode }';

const ORDER_FIELDS = `
  id name createdAt cancelledAt cancelReason test sourceName
  displayFinancialStatus displayFulfillmentStatus currentSubtotalLineItemsQuantity
  totalPriceSet { ${MONEY} }
  currentTotalPriceSet { ${MONEY} }
  totalRefundedSet { ${MONEY} }
  totalDiscountsSet { ${MONEY} }`;

const LINE_ITEM_FIELDS = `
  title variantTitle sku quantity currentQuantity variant { id }
  originalUnitPriceSet { ${MONEY} }
  discountAllocations { allocatedAmountSet { ${MONEY} } }`;

const PRODUCT_FIELDS = 'id title handle status vendor productType totalInventory tracksInventory updatedAt';
const VARIANT_FIELDS = 'id title sku price compareAtPrice inventoryQuantity inventoryPolicy';

export const QUERIES = Object.freeze({
  Shop: Object.freeze({
    scopes: [],
    document: 'query Shop { shop { name myshopifyDomain currencyCode ianaTimezone } }',
  }),
  Orders: Object.freeze({
    scopes: ['read_orders'],
    pageSize: 25,
    document: `query Orders($first: Int!, $after: String, $query: String) {
  orders(first: $first, after: $after, query: $query, sortKey: CREATED_AT, reverse: true) {
    nodes { ${ORDER_FIELDS} }
    pageInfo { hasNextPage endCursor }
  }
}`,
  }),
  OrdersWithItems: Object.freeze({
    scopes: ['read_orders', 'read_products'], // 商品行里的 variant 要 read_products
    pageSize: 5,
    document: `query OrdersWithItems($first: Int!, $after: String, $query: String) {
  orders(first: $first, after: $after, query: $query, sortKey: CREATED_AT, reverse: true) {
    nodes { ${ORDER_FIELDS}
      lineItems(first: 20) { nodes { ${LINE_ITEM_FIELDS} } pageInfo { hasNextPage } }
    }
    pageInfo { hasNextPage endCursor }
  }
}`,
  }),
  Order: Object.freeze({
    scopes: ['read_orders', 'read_products'],
    document: `query Order($id: ID!) {
  order(id: $id) { ${ORDER_FIELDS}
    lineItems(first: 100) { nodes { ${LINE_ITEM_FIELDS} } pageInfo { hasNextPage } }
  }
}`,
  }),
  // 找退款分两步：先用便宜的查询扫有变动的订单，再只对有退款的订单取明细。一次取全会超过单次查询的费用上限。
  RefundScan: Object.freeze({
    scopes: ['read_orders'],
    pageSize: 25,
    document: `query RefundScan($first: Int!, $after: String, $query: String) {
  orders(first: $first, after: $after, query: $query, sortKey: UPDATED_AT, reverse: true) {
    nodes { id refunds(first: 10) { createdAt processedAt } }
    pageInfo { hasNextPage endCursor }
  }
}`,
  }),
  Refunds: Object.freeze({
    scopes: ['read_orders', 'read_products'],
    document: `query Refunds($id: ID!) {
  order(id: $id) {
    id name createdAt test
    refunds(first: 10) {
      id createdAt processedAt
      totalRefundedSet { ${MONEY} }
      refundLineItems(first: 15) {
        nodes { quantity subtotalSet { ${MONEY} } lineItem { title variantTitle sku variant { id } } }
        pageInfo { hasNextPage }
      }
    }
  }
}`,
  }),
  Products: Object.freeze({
    scopes: ['read_products'],
    pageSize: 25,
    document: `query Products($first: Int!, $after: String, $query: String) {
  products(first: $first, after: $after, query: $query, sortKey: UPDATED_AT, reverse: true) {
    nodes { ${PRODUCT_FIELDS}
      variants(first: 10) { nodes { ${VARIANT_FIELDS} } pageInfo { hasNextPage } }
    }
    pageInfo { hasNextPage endCursor }
  }
}`,
  }),
  Product: Object.freeze({
    scopes: ['read_products'],
    document: `query Product($id: ID!) {
  product(id: $id) { ${PRODUCT_FIELDS}
    variants(first: 250) { nodes { ${VARIANT_FIELDS} } pageInfo { hasNextPage } }
  }
}`,
  }),
  Inventory: Object.freeze({
    scopes: ['read_inventory', 'read_products'],
    pageSize: 10,
    document: `query Inventory($first: Int!, $after: String, $query: String) {
  inventoryItems(first: $first, after: $after, query: $query) {
    nodes {
      id sku tracked updatedAt
      variants(first: 1) { nodes { id title inventoryPolicy product { title status } } }
      inventoryLevels(first: 10) {
        nodes {
          updatedAt
          location { name }
          quantities(names: ["available", "on_hand", "committed", "incoming"]) { name quantity }
        }
        pageInfo { hasNextPage }
      }
    }
    pageInfo { hasNextPage endCursor }
  }
}`,
  }),
});

/** 第二道保险：即使有人往表里误加了写操作，也发不出去。 */
export function assertReadOnly(document) {
  if (!/^query\s+\w+/.test(document) || /\b(mutation|subscription)\b/i.test(document)) {
    throw new Error('只允许 query 操作。');
  }
}
