// 三类数据的读取：把工具参数变成 Shopify 的查询，把结果整理成扁平的记录。金额保留 Shopify 给的字符串，不转浮点数。
import { ShopifyError } from './errors.js';
import { QUERIES } from './queries.js';

const DAY_MS = 86_400_000;

/** Shopify 搜索语法里的带引号的值。 */
const quoted = (value) => `"${value.replace(/[\\"]/g, '\\$&')}"`;
const shortId = (gid) => String(gid).split('/').pop();
const money = (set) => set?.shopMoney?.amount ?? null;

/** 十进制字符串相加，不经过浮点数。 */
export function sumDecimals(values) {
  const scale = Math.max(2, ...values.map((v) => (v.split('.')[1] ?? '').length));
  const total = values.reduce((sum, v) => {
    const [whole, fraction = ''] = v.split('.');
    return sum + BigInt(whole + fraction.padEnd(scale, '0'));
  }, 0n);
  const digits = String(total < 0n ? -total : total).padStart(scale + 1, '0');
  return `${total < 0n ? '-' : ''}${digits.slice(0, -scale)}.${digits.slice(-scale)}`;
}

function toGid(type, id) {
  const m = new RegExp(`^(?:gid://shopify/${type}/)?(\\d+)$`).exec(id);
  if (!m) throw new ShopifyError('invalid_request', `id 要是数字，或 gid://shopify/${type}/ 加数字。`);
  return `gid://shopify/${type}/${m[1]}`;
}

/** 翻页取够 limit 条。每页条数受查询费用限制，所以一次工具调用可能发几次请求。 */
async function collect(client, name, field, { limit, cursor, query }) {
  const nodes = [];
  let after = cursor ?? null;
  for (;;) {
    const page = (await client.run(name, { first: Math.min(QUERIES[name].pageSize, limit - nodes.length), after, query: query || null }))[field];
    nodes.push(...page.nodes);
    const more = page.pageInfo.hasNextPage && Boolean(page.pageInfo.endCursor);
    after = more ? page.pageInfo.endCursor : null;
    if (!more || nodes.length >= limit) return { nodes, next_cursor: after };
  }
}

/** 某个时区里某天 0 点对应的 UTC 毫秒数。 */
export function zonedMidnight(date, timeZone) {
  const target = Date.parse(`${date}T00:00:00Z`);
  const format = new Intl.DateTimeFormat('en-US', { timeZone, hourCycle: 'h23', year: 'numeric', month: 'numeric', day: 'numeric', hour: 'numeric', minute: 'numeric', second: 'numeric' });
  const offset = (at) => {
    const p = Object.fromEntries(format.formatToParts(at).map((x) => [x.type, Number(x.value)]));
    return Date.UTC(p.year, p.month - 1, p.day, p.hour, p.minute, p.second) - at;
  };
  // 算两遍，让夏令时切换那几天也对。
  return target - offset(target - offset(target));
}

/** 日期按店铺时区算整天，until 含当天；带时区的时间原样用。返回 UTC 毫秒数。 */
async function parseTime(client, value, name, isEnd) {
  if (value === undefined) return null;
  const bad = () => new ShopifyError('invalid_request', `${name} 要写成 2026-12-01，或带时区的时间，如 2026-12-01T08:00:00+08:00。`);
  if (/^\d{4}-\d{2}-\d{2}$/.test(value)) {
    const day = Date.parse(`${value}T00:00:00Z`);
    if (Number.isNaN(day) || new Date(day).toISOString().slice(0, 10) !== value) throw bad();
    const date = new Date(day + (isEnd ? DAY_MS : 0)).toISOString().slice(0, 10);
    return zonedMidnight(date, (await client.shop()).ianaTimezone);
  }
  const at = /^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}(:\d{2}(\.\d+)?)?(Z|[+-]\d{2}:\d{2})$/.test(value) ? Date.parse(value) : NaN;
  if (Number.isNaN(at)) throw bad();
  return at;
}

const lineItem = (x) => ({
  variant_id: x.variant ? shortId(x.variant.id) : null, title: x.title, variant_title: x.variantTitle, sku: x.sku,
  quantity: x.quantity, current_quantity: x.currentQuantity, original_unit_price: money(x.originalUnitPriceSet),
  // 分摊到这一行的全部折扣，含整单折扣；discountedTotalSet 不含整单折扣，所以不用它。
  discount: sumDecimals(x.discountAllocations.map((d) => money(d.allocatedAmountSet))),
});

const order = (x) => ({
  id: shortId(x.id), name: x.name, created_at: x.createdAt, test: x.test, source: x.sourceName,
  financial_status: x.displayFinancialStatus, fulfillment_status: x.displayFulfillmentStatus,
  cancelled_at: x.cancelledAt, cancel_reason: x.cancelReason,
  currency: x.totalPriceSet.shopMoney.currencyCode,
  total: money(x.totalPriceSet), current_total: money(x.currentTotalPriceSet), refunded: money(x.totalRefundedSet), discounts: money(x.totalDiscountsSet),
  current_item_quantity: x.currentSubtotalLineItemsQuantity,
  ...(x.lineItems ? { line_items: x.lineItems.nodes.map(lineItem), line_items_truncated: x.lineItems.pageInfo.hasNextPage } : {}),
});

const product = (x) => ({
  id: shortId(x.id), title: x.title, handle: x.handle, status: x.status, vendor: x.vendor, product_type: x.productType,
  total_inventory: x.totalInventory, tracks_inventory: x.tracksInventory, updated_at: x.updatedAt,
  variants: x.variants.nodes.map((v) => ({ id: shortId(v.id), title: v.title, sku: v.sku, price: v.price, compare_at_price: v.compareAtPrice, inventory_quantity: v.inventoryQuantity, inventory_policy: v.inventoryPolicy })),
  variants_truncated: x.variants.pageInfo.hasNextPage,
});

const inventoryItem = (x) => {
  const variant = x.variants?.nodes?.[0];
  return {
    id: shortId(x.id), variant_id: variant ? shortId(variant.id) : null, sku: x.sku, product_title: variant?.product?.title ?? null, product_status: variant?.product?.status ?? null, variant_title: variant?.title ?? null,
    tracked: x.tracked, inventory_policy: variant?.inventoryPolicy ?? null,
    locations: x.inventoryLevels.nodes.map((l) => {
      const q = Object.fromEntries(l.quantities.map((y) => [y.name, y.quantity]));
      return { location: l.location.name, available: q.available ?? null, on_hand: q.on_hand ?? null, committed: q.committed ?? null, incoming: q.incoming ?? null, updated_at: l.updatedAt };
    }),
    locations_truncated: x.inventoryLevels.pageInfo.hasNextPage,
  };
};

export async function getShop(client) {
  const s = await client.shop();
  return { name: s.name, domain: s.myshopifyDomain, currency: s.currencyCode, timezone: s.ianaTimezone, scopes: await client.scopes(), warnings: [] };
}

export async function listOrders(client, a) {
  const since = await parseTime(client, a.created_since, 'created_since', false);
  const until = await parseTime(client, a.created_until, 'created_until', true);
  if (since !== null && until !== null && since >= until) throw new ShopifyError('invalid_request', 'created_since 要早于 created_until。');
  const iso = (ms) => new Date(ms).toISOString();
  const query = [
    since !== null && `created_at:>='${iso(since)}'`,
    until !== null && `created_at:<'${iso(until)}'`,
    a.financial_status && `financial_status:${a.financial_status}`,
    a.fulfillment_status && `fulfillment_status:${a.fulfillment_status}`,
    a.exclude_test && 'test:false',
  ].filter(Boolean).join(' ');
  const name = a.include_line_items ? 'OrdersWithItems' : 'Orders';
  const { nodes, next_cursor } = await collect(client, name, 'orders', { limit: a.limit ?? 20, cursor: a.cursor, query });
  const warnings = [];
  if ((since === null || since < client.now() - 60 * DAY_MS) && !(await client.scopes()).includes('read_all_orders')) {
    warnings.push('没有 read_all_orders 权限时，Shopify 只给最近 60 天的订单，更早的不在结果里。');
  }
  return { range: { since: since === null ? null : iso(since), until_exclusive: until === null ? null : iso(until) }, records: nodes.map(order), next_cursor, warnings };
}

const REFUND_SCAN_LIMIT = 250;
const REFUNDS_PER_ORDER = 10; // 和 queries.js 里 refunds(first: 10) 一致

/** 按退款时间取退款。Shopify 不能直接按退款时间搜，所以扫起始时间以后变动过的订单，再按退款时间筛。 */
export async function listRefunds(client, a) {
  const since = await parseTime(client, a.refunded_since, 'refunded_since', false);
  const until = await parseTime(client, a.refunded_until, 'refunded_until', true);
  if (until !== null && since >= until) throw new ShopifyError('invalid_request', 'refunded_since 要早于 refunded_until。');
  const iso = (ms) => new Date(ms).toISOString();
  const at = (r) => r.createdAt ?? r.processedAt;
  const inRange = (r) => Date.parse(at(r)) >= since && (until === null || Date.parse(at(r)) < until);
  const { nodes, next_cursor } = await collect(client, 'RefundScan', 'orders', { limit: REFUND_SCAN_LIMIT, cursor: a.cursor, query: `updated_at:>='${iso(since)}'` });
  const warnings = [];
  const records = [];
  for (const { id, refunds } of nodes) {
    if (refunds.length >= REFUNDS_PER_ORDER) warnings.push(`订单 id ${shortId(id)} 的退款达到 ${REFUNDS_PER_ORDER} 笔，更多的没有取。`);
    if (!refunds.some(inRange)) continue;
    const o = (await client.run('Refunds', { id })).order;
    for (const r of (o?.refunds ?? []).filter(inRange)) {
      records.push({
        id: shortId(r.id), created_at: at(r), order_id: shortId(o.id), order_name: o.name, order_created_at: o.createdAt, test: o.test,
        currency: r.totalRefundedSet.shopMoney.currencyCode, total_refunded: money(r.totalRefundedSet),
        line_items: r.refundLineItems.nodes.map((x) => ({
          variant_id: x.lineItem.variant ? shortId(x.lineItem.variant.id) : null, title: x.lineItem.title, variant_title: x.lineItem.variantTitle, sku: x.lineItem.sku,
          quantity: x.quantity, subtotal: money(x.subtotalSet),
        })),
        line_items_truncated: r.refundLineItems.pageInfo.hasNextPage,
      });
    }
  }
  if (!(await client.scopes()).includes('read_all_orders')) warnings.push('没有 read_all_orders 权限时，60 天以前下的订单看不到，它们的退款也不在结果里。');
  return { range: { since: iso(since), until_exclusive: until === null ? null : iso(until) }, scanned_orders: nodes.length, records, next_cursor, warnings };
}

export async function getOrder(client, a) {
  if (Boolean(a.id) === Boolean(a.name)) throw new ShopifyError('invalid_request', 'id 和 name 要给一个，且只给一个。');
  let id = a.id && toGid('Order', a.id);
  if (!id) {
    const bare = (s) => s.trim().replace(/^#/, '').toLowerCase();
    const { nodes } = await collect(client, 'Orders', 'orders', { limit: 10, query: `name:${quoted(bare(a.name))}` });
    id = nodes.find((x) => bare(x.name) === bare(a.name))?.id;
  }
  const found = id && (await client.run('Order', { id })).order;
  if (!found) throw new ShopifyError('not_found', '没有找到这个订单。没有 read_all_orders 权限时，60 天以前的订单查不到。');
  return { records: [order(found)], warnings: [] };
}

export async function listProducts(client, a) {
  const query = [
    a.title && `title:${quoted(a.title)}`,
    a.status && `status:${a.status}`,
    a.vendor && `vendor:${quoted(a.vendor)}`,
    a.product_type && `product_type:${quoted(a.product_type)}`,
    a.sku && `sku:${quoted(a.sku)}`,
  ].filter(Boolean).join(' ');
  const { nodes, next_cursor } = await collect(client, 'Products', 'products', { limit: a.limit ?? 20, cursor: a.cursor, query });
  return { records: nodes.map(product), next_cursor, warnings: [] };
}

export async function getProduct(client, a) {
  const found = (await client.run('Product', { id: toGid('Product', a.id) })).product;
  if (!found) throw new ShopifyError('not_found', '没有找到这个商品。');
  return { records: [product(found)], warnings: [] };
}

export async function listInventory(client, a) {
  const { nodes, next_cursor } = await collect(client, 'Inventory', 'inventoryItems', { limit: a.limit ?? 20, cursor: a.cursor, query: a.sku && `sku:${quoted(a.sku)}` });
  // Shopify 的搜索可能带出相近的 SKU，这里只留完全一样的（不分大小写）。
  const records = nodes.map(inventoryItem).filter((x) => !a.sku || x.sku?.toLowerCase() === a.sku.toLowerCase());
  return { records, next_cursor, warnings: [] };
}
