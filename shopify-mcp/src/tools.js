// MCP 工具定义。I.P. 只把 content 里的文字交给模型（有文字时不看 structuredContent），
// 所以文字里要有全部记录、翻页游标和提醒，不能只写摘要。
import * as data from './data.js';
import { createClient, readConfig } from './client.js';
import { ShopifyError } from './errors.js';
import { mockClient } from './mock.js';

const MAX_TEXT_BYTES = 60 * 1024;
const obj = (properties, required = []) => ({ type: 'object', properties, required, additionalProperties: false });
const text = (description, maxLength = 100) => ({ type: 'string', minLength: 1, maxLength, description });
const cursor = text('上一次结果里的 next_cursor，其他条件要和上一次一样。', 1000);
const limit = (maximum) => ({ type: 'integer', minimum: 1, maximum, default: 20 });
const id = text('数字编号或 gid。', 60);

/** 店铺里的文字（商品名等）可能带换行，压成一行，免得和别的记录混在一起。 */
const one = (v) => String(v ?? '').replace(/\s+/g, ' ').trim();
const label = (title, variant) => one(title) + (variant && variant !== 'Default Title' ? ` / ${one(variant)}` : '');

const named = (x) => `    - ${label(x.title, x.variant_title)}（规格 id ${x.variant_id ?? '无'}）  SKU ${one(x.sku) || '无'}`;
const itemLine = (x) => `${named(x)}  下单 ${x.quantity} 件，现有效 ${x.current_quantity} 件  原单价 ${x.original_unit_price}  本行折扣 ${x.discount}`;
const orderLines = (x) => [
  `${one(x.name)}（id ${x.id}）${x.test ? '【测试单】' : ''}  ${x.created_at}  付款 ${x.financial_status ?? '未知'}  发货 ${x.fulfillment_status}${x.cancelled_at ? `  已取消 ${x.cancelled_at}（${x.cancel_reason ?? '原因未知'}）` : ''}`
  + `  下单总额 ${x.total}  现总额 ${x.current_total}  已退款 ${x.refunded}  折扣 ${x.discounts ?? '0'} ${x.currency}  现有效 ${x.current_item_quantity} 件  来源 ${one(x.source) || '未知'}`,
  ...(x.line_items ?? []).map(itemLine),
  ...(x.line_items_truncated ? ['    （商品行没列全）'] : []),
];
const refundLines = (x) => [
  `退款 id ${x.id}  ${x.created_at}  订单 ${one(x.order_name)}（id ${x.order_id}，下单 ${x.order_created_at}）${x.test ? '【测试单】' : ''}  退款总额 ${x.total_refunded} ${x.currency}`,
  ...x.line_items.map((i) => `${named(i)}  退 ${i.quantity} 件  商品小计 ${i.subtotal}`),
  ...(x.line_items_truncated ? ['    （商品行没列全）'] : []),
];
const oversold = (p) => (p === 'CONTINUE' ? '，售罄后可继续下单' : '');
const productLines = (x) => [
  `${one(x.title)}（id ${x.id}）  ${x.status}  供应商 ${one(x.vendor) || '无'}  类型 ${one(x.product_type) || '无'}  总库存 ${x.tracks_inventory ? x.total_inventory : '未跟踪'}  更新于 ${x.updated_at}`,
  ...x.variants.map((v) => `    - ${one(v.title)}（规格 id ${v.id}）  SKU ${one(v.sku) || '无'}  售价 ${v.price}${v.compare_at_price ? `（划线价 ${v.compare_at_price}）` : ''}  可售 ${v.inventory_quantity ?? '未知'}${oversold(v.inventory_policy)}`),
  ...(x.variants_truncated ? ['    （规格没列全，用 get_product 看全部）'] : []),
];
const inventoryLines = (x) => [
  `SKU ${one(x.sku) || '无'}  ${label(x.product_title ?? '未知商品', x.variant_title)}（规格 id ${x.variant_id ?? '无'}）  ${x.product_status ?? ''}${oversold(x.inventory_policy)}${x.tracked ? '' : '  【未跟踪库存，数量没有意义】'}`,
  ...x.locations.map((l) => `    - ${one(l.location)}：可售 ${l.available ?? '未知'}，在手 ${l.on_hand ?? '未知'}，已占用 ${l.committed ?? '未知'}，在途 ${l.incoming ?? '未知'}  更新于 ${l.updated_at}`),
  ...(x.locations.length ? [] : ['    （没有库存地点）']),
  ...(x.locations_truncated ? ['    （地点没列全，不要据此合计）'] : []),
];
// 游标放在最前面，不会被截掉。
const list = (what, lines, extra = () => []) => (r) => [`${what} ${r.records.length} 条${r.next_cursor ? `，后面还有，next_cursor: ${r.next_cursor}` : ''}`, ...extra(r), ...r.records.flatMap(lines)];

export const TOOLS = [
  {
    name: 'get_shop', title: '店铺信息',
    description: '店铺名、域名、币种、时区，以及应用拿到的权限。日期都按这个时区算。',
    inputSchema: obj({}), run: data.getShop,
    format: (r) => [`${one(r.name)}（${r.domain}）  币种 ${r.currency}  时区 ${r.timezone}  权限 ${r.scopes.join('、')}`],
  },
  {
    name: 'list_orders', title: '订单列表',
    description: '按下单时间从新到旧列订单：状态、金额（店铺币种）、退款、件数。不含客户姓名和联系方式。“下单总额”是退货前的，“现总额”是退货、改单后的，都含税和折扣。测试单会标出来，统计销售额时要排除。结果说“后面还有”时，合计前要用 cursor 取完。',
    inputSchema: obj({
      created_since: text('起始，含当天。2026-12-01 按店铺时区算整天，也可写带时区的时间。', 40),
      created_until: text('截止。写日期时含当天；写时间时不含那一刻。', 40),
      financial_status: { type: 'string', enum: ['paid', 'pending', 'authorized', 'partially_paid', 'partially_refunded', 'refunded', 'voided', 'expired'] },
      fulfillment_status: { type: 'string', enum: ['unshipped', 'shipped', 'fulfilled', 'partial', 'scheduled', 'on_hold', 'unfulfilled', 'request_declined'] },
      exclude_test: { type: 'boolean', default: false, description: '排除测试单。' },
      include_line_items: { type: 'boolean', default: false, description: '带上每单的商品行（最多 20 行），看卖了什么时用。' },
      limit: limit(100), cursor,
    }),
    run: data.listOrders,
    format: list('订单', orderLines, (r) => [`时间范围（UTC）：${r.range.since ?? '不限'} 到 ${r.range.until_exclusive ?? '现在'}（不含）`]),
  },
  {
    name: 'get_order', title: '订单详情',
    description: '一个订单和它的商品行（最多 100 行）。用订单号（name，如 #1001）或 id 查，二选一。不含客户信息。',
    inputSchema: obj({ id, name: text('订单号，如 #1001。', 60) }), run: data.getOrder, format: list('订单', orderLines),
  },
  {
    name: 'list_refunds', title: '退款列表',
    description: '按退款时间列退款，含更早下的订单在这段时间里发生的退款。商品小计不含税和运费，退款总额含。每次最多扫 250 个有变动的订单；结果说“后面还有”时，即使这次是 0 条也要用 cursor 接着取。',
    inputSchema: obj({
      refunded_since: text('起始，含当天。写法同 list_orders 的 created_since。', 40),
      refunded_until: text('截止。写日期时含当天。', 40), cursor,
    }, ['refunded_since']),
    run: data.listRefunds,
    format: list('退款', refundLines, (r) => [`时间范围（UTC）：${r.range.since} 到 ${r.range.until_exclusive ?? '现在'}（不含）  扫了 ${r.scanned_orders} 个订单`]),
  },
  {
    name: 'list_products', title: '商品列表',
    description: '按更新时间从新到旧列商品，含规格（最多 10 个）的 SKU、售价和可售数。各条件同时满足。看各仓库的数量用 list_inventory。',
    inputSchema: obj({
      title: text('商品名里的词。'), status: { type: 'string', enum: ['active', 'draft', 'archived', 'unlisted'] },
      vendor: text('供应商。'), product_type: text('商品类型。'), sku: text('规格的 SKU。'), limit: limit(50), cursor,
    }),
    run: data.listProducts, format: list('商品', productLines),
  },
  {
    name: 'get_product', title: '商品详情',
    description: '一个商品和它的规格（最多 250 个）。id 从 list_products 来。',
    inputSchema: obj({ id }, ['id']), run: data.getProduct, format: list('商品', productLines),
  },
  {
    name: 'list_inventory', title: '库存',
    description: '每个 SKU 在各地点的可售、在手、已占用、在途数量。给 sku 时只查这一个（不分大小写，要写全）；不给就逐页列全部。',
    inputSchema: obj({ sku: text('完整的 SKU。'), limit: limit(50), cursor }), run: data.listInventory, format: list('库存', inventoryLines),
  },
];

/** 按 inputSchema 检查参数，只实现这里用到的几种约束。 */
function validate(schema, args) {
  const fail = (m) => { throw new ShopifyError('invalid_request', m); };
  for (const key of schema.required) if (args[key] === undefined) fail(`缺少参数 ${key}。`);
  for (const [key, value] of Object.entries(args)) {
    if (!Object.hasOwn(schema.properties, key)) fail(`没有参数 ${key}。可用：${Object.keys(schema.properties).join('、') || '无'}。`);
    const p = schema.properties[key];
    if (p.type === 'integer' ? !Number.isInteger(value) : typeof value !== p.type) fail(`${key} 的类型要是 ${p.type}。`);
    if (p.enum && !p.enum.includes(value)) fail(`${key} 只能是 ${p.enum.join('、')}。`);
    if (p.type === 'integer' && (value < p.minimum || value > p.maximum)) fail(`${key} 要在 ${p.minimum} 到 ${p.maximum} 之间。`);
    if (p.maxLength && (!value.trim() || value.length > p.maxLength)) fail(`${key} 不能为空，最长 ${p.maxLength} 个字符。`);
  }
}

let shared = null;
/** 第一次调用工具时才读配置，所以没配密钥时服务也能启动，工具会说明缺什么。 */
export function defaultClient(env = process.env) {
  return (shared ??= env.SHOPIFY_MOCK === '1' ? mockClient() : createClient(readConfig(env)));
}

/** 执行一个工具，返回 MCP 的 CallToolResult；没有这个工具时返回 null。 */
export async function callTool(name, args, client) {
  const tool = TOOLS.find((t) => t.name === name);
  if (!tool) return null;
  try {
    if (args === undefined || args === null) args = {};
    if (typeof args !== 'object' || Array.isArray(args)) throw new ShopifyError('invalid_request', '参数要是 JSON 对象。');
    // 有的模型会把不用的可选参数填成 null，当作没给。
    args = Object.fromEntries(Object.entries(args).filter(([, v]) => v !== null));
    validate(tool.inputSchema, args);
    client ??= defaultClient();
    const result = await tool.run(client, args);
    const versionWarning = client.versionWarning();
    if (versionWarning) result.warnings.push(versionWarning);
    const lines = [
      ...(client.mock ? ['【模拟数据，不是真实店铺】'] : []),
      ...result.warnings.map((w) => `注意：${w}`),
      ...tool.format(result),
    ];
    const output = lines.join('\n');
    // I.P. 会截掉超过 64 KiB 的部分，而游标已经翻过去了，被截的记录就丢了，所以宁可报错。
    if (Buffer.byteLength(output) > MAX_TEXT_BYTES) throw new ShopifyError('invalid_request', '结果太长，请把 limit 调小，或缩短时间范围。');
    return { content: [{ type: 'text', text: output }], structuredContent: { mock: client.mock, ...result }, isError: false };
  } catch (error) {
    const e = error instanceof ShopifyError
      ? { code: error.code, message: error.message, retryable: error.retryable }
      : { code: 'internal_error', message: '服务内部错误，详情见日志。', retryable: false };
    if (!(error instanceof ShopifyError)) process.stderr.write(`${error?.stack || error}\n`);
    return { content: [{ type: 'text', text: `${e.code}: ${e.message}` }], structuredContent: { error: e }, isError: true };
  }
}
