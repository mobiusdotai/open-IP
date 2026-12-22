// 模拟店铺：没有店铺凭据时用（SHOPIFY_MOCK=1），测试也用它。它替换的只是 fetch，
// 取令牌、翻页、整理结果走的都是真实代码。响应的形状照 2026-10 版 schema 手写，不是从真实店铺录的。
import { createClient, DEFAULT_API_VERSION } from './client.js';

const DAY_MS = 86_400_000;
const LOCATIONS = ['深圳仓', '洛杉矶仓'];
const CATALOG = [
  { title: '山野保温杯', vendor: '样例户外', type: '杯具', status: 'ACTIVE', variants: [['500ml / 黑', 'CUP-500-BLK', '129.00', 42, 3], ['750ml / 绿', 'CUP-750-GRN', '159.00', 4, 0]] },
  { title: '折叠露营灯', vendor: '样例户外', type: '灯具', status: 'ACTIVE', variants: [['Default Title', 'LAMP-01', '89.00', 0, 0]] },
  { title: '帆布托特包', vendor: '样例织物', type: '包', status: 'DRAFT', variants: [['Default Title', 'TOTE-01', '69.00', 120, 15]] },
];
const VARIANTS = CATALOG.flatMap((p, i) => p.variants.map(([title, sku, price, near, far]) => ({ p, i, title, sku, price, near, far }))).map((v, n) => ({ ...v, n }));
const money = (amount) => ({ shopMoney: { amount: amount.toFixed(2), currencyCode: 'CNY' } });

function makeOrders(now) {
  const states = [['PAID', 'FULFILLED'], ['PAID', 'UNFULFILLED'], ['PARTIALLY_REFUNDED', 'FULFILLED'], ['PENDING', 'UNFULFILLED']];
  return Array.from({ length: 30 }, (_, i) => {
    const v = VARIANTS[i % VARIANTS.length];
    const quantity = 1 + (i % 3);
    const [financial, fulfillment] = states[i % states.length];
    const back = financial === 'PARTIALLY_REFUNDED' ? 1 : 0;
    const price = Number(v.price);
    const at = (ms) => new Date(ms).toISOString().replace(/\.\d+/, '');
    const created = now - i * DAY_MS - 3_600_000;
    const refunded = Math.min(now, created + 12 * 3_600_000);
    const variant = { id: `gid://shopify/ProductVariant/${200 + v.n}` };
    return {
      id: `gid://shopify/Order/${9000 - i}`, name: `#${1030 - i}`, createdAt: at(created), updatedAt: at(back ? refunded : created),
      cancelledAt: null, cancelReason: null, test: i === 5, sourceName: 'web',
      displayFinancialStatus: financial, displayFulfillmentStatus: fulfillment, currentSubtotalLineItemsQuantity: quantity - back,
      totalPriceSet: money(price * quantity), currentTotalPriceSet: money(price * (quantity - back)), totalRefundedSet: money(price * back), totalDiscountsSet: money(0),
      lineItems: { nodes: [{ title: v.p.title, variantTitle: v.title, sku: v.sku, quantity, currentQuantity: quantity - back, variant, originalUnitPriceSet: money(price), discountAllocations: [] }], pageInfo: { hasNextPage: false } },
      refunds: back ? [{ id: `gid://shopify/Refund/${7000 - i}`, createdAt: at(refunded), processedAt: at(refunded), totalRefundedSet: money(price), refundLineItems: { nodes: [{ quantity: 1, subtotalSet: money(price), lineItem: { title: v.p.title, variantTitle: v.title, sku: v.sku, variant } }], pageInfo: { hasNextPage: false } } }] : [],
    };
  });
}

const makeProducts = (at) => CATALOG.map((p, i) => ({
  id: `gid://shopify/Product/${100 + i}`, title: p.title, handle: `sample-${i + 1}`, status: p.status, vendor: p.vendor, productType: p.type,
  totalInventory: p.variants.reduce((s, v) => s + v[3] + v[4], 0), tracksInventory: true, updatedAt: at,
  variants: { nodes: VARIANTS.filter((v) => v.i === i).map((v) => ({ id: `gid://shopify/ProductVariant/${200 + v.n}`, title: v.title, sku: v.sku, price: v.price, compareAtPrice: null, inventoryQuantity: v.near + v.far, inventoryPolicy: 'DENY' })), pageInfo: { hasNextPage: false } },
}));

const makeInventory = (at) => VARIANTS.map((v) => ({
  id: `gid://shopify/InventoryItem/${300 + v.n}`, sku: v.sku, tracked: true, updatedAt: at,
  variants: { nodes: [{ id: `gid://shopify/ProductVariant/${200 + v.n}`, title: v.title, inventoryPolicy: 'DENY', product: { title: v.p.title, status: v.p.status } }] },
  inventoryLevels: {
    nodes: [v.near, v.far].map((n, i) => ({ updatedAt: at, location: { name: LOCATIONS[i] }, quantities: [{ name: 'available', quantity: n }, { name: 'on_hand', quantity: n + 2 }, { name: 'committed', quantity: 2 }, { name: 'incoming', quantity: 0 }] })),
    pageInfo: { hasNextPage: false },
  },
}));

/** 只认 data.js 会拼出来的那几种条件。 */
function matches(query, x) {
  const get = (re) => re.exec(query ?? '')?.[1];
  const same = (want, have) => want === undefined || want.toLowerCase() === String(have).toLowerCase();
  const since = get(/created_at:>='([^']+)'/), until = get(/created_at:<'([^']+)'/), updated = get(/updated_at:>='([^']+)'/), title = get(/title:"([^"]*)"/), sku = get(/sku:"([^"]*)"/);
  return (!updated || Date.parse(x.updatedAt) >= Date.parse(updated)) && (!since || Date.parse(x.createdAt) >= Date.parse(since)) && (!until || Date.parse(x.createdAt) < Date.parse(until))
    && same(get(/financial_status:(\w+)/), x.displayFinancialStatus)
    && same(get(/fulfillment_status:(\w+)/), x.displayFulfillmentStatus)
    && same(get(/(?:^|\s)status:(\w+)/), x.status)
    && same(get(/vendor:"([^"]*)"/), x.vendor) && same(get(/product_type:"([^"]*)"/), x.productType)
    && same(get(/name:"([^"]*)"/), x.name?.slice(1))
    && (!/test:false/.test(query ?? '') || !x.test)
    && (title === undefined || x.title.includes(title))
    && (sku === undefined || x.sku?.toLowerCase().startsWith(sku.toLowerCase()) || Boolean(x.variants?.nodes.some((v) => same(sku, v.sku))));
}

function page(all, { first, after, query }) {
  const rows = all.filter((x) => matches(query, x));
  const start = after ? Number(after.replace('mock-', '')) : 0;
  const end = start + first;
  return { nodes: rows.slice(start, end), pageInfo: { hasNextPage: end < rows.length, endCursor: rows.length ? `mock-${Math.min(end, rows.length)}` : null } };
}

/** 假的 fetch：应答取令牌和 queries.js 里的查询。 */
export function mockFetch({ now = Date.now, scope = 'read_orders,read_products,read_inventory', expiresIn = 86399 } = {}) {
  let issued = 0;
  const json = (body) => new Response(JSON.stringify(body), { status: 200, headers: { 'Content-Type': 'application/json', 'X-Shopify-API-Version': DEFAULT_API_VERSION } });
  return async (url, init) => {
    if (new URL(url).pathname === '/admin/oauth/access_token') return json({ access_token: `mock-token-${++issued}`, scope, expires_in: expiresIn });
    const { operationName, variables: v } = JSON.parse(init.body);
    const at = new Date(now()).toISOString();
    const byId = (rows) => rows.find((x) => x.id === v.id) ?? null;
    switch (operationName) {
      case 'Shop': return json({ data: { shop: { name: '样例小店', myshopifyDomain: 'mock-shop.myshopify.com', currencyCode: 'CNY', ianaTimezone: 'Asia/Shanghai' } } });
      case 'Orders': case 'OrdersWithItems': case 'RefundScan': {
        const orders = page(makeOrders(now()), v);
        if (operationName === 'Orders') orders.nodes = orders.nodes.map(({ lineItems, ...rest }) => rest);
        return json({ data: { orders } });
      }
      case 'Order': case 'Refunds': return json({ data: { order: byId(makeOrders(now())) } });
      case 'Products': return json({ data: { products: page(makeProducts(at), v) } });
      case 'Product': return json({ data: { product: byId(makeProducts(at)) } });
      case 'Inventory': return json({ data: { inventoryItems: page(makeInventory(at), v) } });
      default: throw new Error(`模拟店铺不认识 ${operationName}`);
    }
  };
}

export function mockClient(options = {}) {
  return createClient(
    { shop: 'mock-shop.myshopify.com', clientId: 'mock', clientSecret: 'mock', apiVersion: DEFAULT_API_VERSION, mock: true },
    { fetch: mockFetch(options), now: options.now },
  );
}
