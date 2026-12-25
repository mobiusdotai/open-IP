// 用模拟店铺（src/mock.js）测工具和 MCP 协议，不联网。
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { spawn } from 'node:child_process';
import { fileURLToPath } from 'node:url';
import { createClient } from '../src/client.js';
import { sumDecimals, zonedMidnight } from '../src/data.js';
import { handleMessage } from '../src/mcp.js';
import { mockClient, mockFetch } from '../src/mock.js';
import { callTool, TOOLS } from '../src/tools.js';

const NOW = Date.parse('2026-12-22T12:00:00Z');
const client = mockClient({ now: () => NOW });
const call = async (name, args, c = client) => {
  const r = await callTool(name, args, c);
  assert.equal(r.isError, false, r.content[0].text);
  return { ...r.structuredContent, text: r.content[0].text };
};
/** 记下发出去的变量。 */
function recording() {
  const sent = [];
  const inner = mockFetch({ now: () => NOW });
  const c = createClient({ shop: 'demo.myshopify.com', clientId: 'a', clientSecret: 'b', apiVersion: '2026-10' }, {
    now: () => NOW,
    fetch: (url, init) => { if (url.includes('graphql')) sent.push(JSON.parse(init.body)); return inner(url, init); },
  });
  return { c, sent };
}

test('订单：跨页取够 limit，游标接得上，日期按店铺时区', async () => {
  const { c, sent } = recording();
  const first = await call('list_orders', { limit: 28, created_since: '2026-11-01', created_until: '2026-12-22' }, c);
  assert.deepEqual(first.range, { since: '2026-10-31T16:00:00.000Z', until_exclusive: '2026-12-22T16:00:00.000Z' });
  assert.deepEqual(sent.filter((x) => x.operationName === 'Orders').map((x) => x.variables.first), [25, 3]);
  assert.equal(first.records.length, 28);
  assert.match(first.text, new RegExp(`后面还有，next_cursor: ${first.next_cursor}`));
  const rest = await call('list_orders', { limit: 28, created_since: '2026-11-01', created_until: '2026-12-22', cursor: first.next_cursor }, c);
  assert.equal(rest.records.length, 2);
  assert.equal(rest.next_cursor, null);
  assert.equal(new Set([...first.records, ...rest.records].map((x) => x.id)).size, 30);
});

test('订单：状态筛选、测试单标记、商品行、60 天提醒', async () => {
  const paid = await call('list_orders', { financial_status: 'paid', include_line_items: true, limit: 50 });
  assert.ok(paid.records.length > 0 && paid.records.every((x) => x.financial_status === 'PAID' && x.line_items.length === 1));
  assert.match(paid.text, /【模拟数据，不是真实店铺】/);
  assert.match(paid.text, /【测试单】/);
  assert.match(paid.text, /最近 60 天/);
  const real = await call('list_orders', { exclude_test: true, limit: 50, created_since: '2026-12-01' });
  assert.ok(real.records.every((x) => !x.test));
  assert.doesNotMatch(real.text, /最近 60 天/);
});

test('订单详情：按订单号或 id', async () => {
  const byName = await call('get_order', { name: '#1020' });
  assert.deepEqual([byName.records[0].name, byName.records[0].line_items.length], ['#1020', 1]);
  assert.equal((await call('get_order', { id: byName.records[0].id })).records[0].name, '#1020');
  assert.match((await callTool('get_order', { name: '#1' }, client)).content[0].text, /^not_found/);
  assert.match((await callTool('get_order', {}, client)).content[0].text, /^invalid_request/);
});

test('退款：按退款时间筛，含更早下的订单', async () => {
  // 模拟订单 #1028 在 12-20 11:00Z 下单，当天 23:00Z 退款，按店铺时区是 12-21。
  const r = await call('list_refunds', { refunded_since: '2026-12-21', refunded_until: '2026-12-21' });
  assert.deepEqual(r.records.map((x) => [x.order_name, x.created_at, x.line_items[0].quantity, x.line_items[0].subtotal]), [['#1028', '2026-12-20T23:00:00Z', 1, '89.00']]);
  assert.match(r.text, /60 天以前下的订单/);
  assert.equal((await call('list_refunds', { refunded_since: '2026-12-22' })).records.length, 0);
});

test('商品和库存', async () => {
  const active = await call('list_products', { status: 'active' });
  assert.deepEqual(active.records.map((x) => x.title), ['山野保温杯', '折叠露营灯']);
  assert.equal((await call('get_product', { id: active.records[0].id })).records[0].variants.length, 2);
  const stock = await call('list_inventory', { sku: 'cup-750-grn' });
  assert.deepEqual(stock.records[0].locations.map((x) => [x.location, x.available, x.on_hand]), [['深圳仓', 4, 6], ['洛杉矶仓', 0, 2]]);
  // 模拟的搜索按前缀匹配，这里确认只留完全一样的 SKU。
  assert.equal((await call('list_inventory', { sku: 'CUP' })).records.length, 0);
});

test('取不到的库存数量是空，不是 0', async () => {
  const inner = mockFetch({ now: () => NOW });
  const c = createClient({ shop: 'demo.myshopify.com', clientId: 'a', clientSecret: 'b', apiVersion: '2026-10' }, {
    fetch: async (url, init) => {
      const res = await inner(url, init);
      if (!url.includes('graphql')) return res;
      const body = await res.json();
      body.data.inventoryItems.nodes[0].inventoryLevels.nodes[0].quantities = [];
      return new Response(JSON.stringify(body));
    },
  });
  const r = await call('list_inventory', { limit: 1 }, c);
  assert.equal(r.records[0].locations[0].available, null);
  assert.match(r.text, /可售 未知/);
});

test('搜索值加引号并转义，不能带出别的条件', async () => {
  const { c, sent } = recording();
  await call('list_products', { title: 'a" status:draft \\' }, c);
  assert.equal(sent[0].variables.query, 'title:"a\\" status:draft \\\\"');
});

test('参数不合法时不发请求', async () => {
  const { c, sent } = recording();
  for (const [name, args] of [['list_orders', { limit: 0 }], ['list_orders', { limit: 1000 }], ['list_orders', { created_since: '2026-02-30' }], ['list_orders', { created_since: '昨天' }],
    ['list_orders', { financial_status: 'x' }], ['list_orders', { query: 'x' }], ['list_refunds', {}], ['get_product', {}], ['get_product', { id: 'gid://shopify/Order/1' }], ['list_orders', []]]) {
    assert.match((await callTool(name, args, c)).content[0].text, /^invalid_request/, JSON.stringify(args));
  }
  assert.equal(sent.length, 0);
  assert.equal((await call('list_products', { status: null, sku: null }, c)).records.length, 3);
});

test('时区换算：夏令时切换当天也对', () => {
  const at = (d, tz) => new Date(zonedMidnight(d, tz)).toISOString();
  assert.equal(at('2026-03-08', 'America/New_York'), '2026-03-08T05:00:00.000Z');
  assert.equal(at('2026-03-09', 'America/New_York'), '2026-03-09T04:00:00.000Z');
  assert.equal(at('2026-11-02', 'America/New_York'), '2026-11-02T05:00:00.000Z');
});

test('金额相加不走浮点数', () => {
  assert.equal(sumDecimals([]), '0.00');
  assert.equal(sumDecimals(['0.1', '0.2']), '0.30');
  assert.equal(sumDecimals(['12.345', '-0.5']), '11.845');
});

test('MCP：工具都标为只读，未知工具和方法报错', async () => {
  const ask = (method, params) => handleMessage({ jsonrpc: '2.0', id: 1, method, params }, client);
  assert.equal((await ask('initialize', { protocolVersion: '2025-03-26' })).result.protocolVersion, '2025-03-26');
  const { tools } = (await ask('tools/list')).result;
  assert.equal(tools.length, TOOLS.length);
  assert.ok(tools.every((t) => t.annotations.readOnlyHint && !t.annotations.destructiveHint && /^(get|list)_/.test(t.name)));
  assert.equal((await ask('tools/call', { name: 'delete_product' })).error.code, -32602);
  assert.equal((await ask('resources/write')).error.code, -32601);
  assert.equal(await handleMessage({ jsonrpc: '2.0', method: 'notifications/initialized' }), null);
});

test('stdio 进程：没配凭据也能启动，调用时说明缺什么', async () => {
  const child = spawn(process.execPath, [fileURLToPath(new URL('../bin/shopify-mcp.js', import.meta.url))], { env: { PATH: process.env.PATH } });
  let out = '';
  child.stdout.on('data', (d) => { out += d; });
  child.stdin.end([
    { jsonrpc: '2.0', id: 1, method: 'initialize', params: {} },
    { jsonrpc: '2.0', id: 2, method: 'tools/call', params: { name: 'get_shop' } },
  ].map((x) => `${JSON.stringify(x)}\n`).join(''));
  assert.equal(await new Promise((r) => child.on('close', r)), 0);
  const replies = out.trim().split('\n').map((x) => JSON.parse(x)).sort((a, b) => a.id - b.id);
  assert.equal(replies[0].result.serverInfo.name, 'open-ip-shopify');
  assert.match(replies[1].result.content[0].text, /requires_configuration.*SHOPIFY_SHOP/);
});
