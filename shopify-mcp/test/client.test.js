// 不联网：fetch 全部是假的，时间由测试控制。
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { createClient, readConfig } from '../src/client.js';
import { assertReadOnly, QUERIES } from '../src/queries.js';

const SCOPE = 'read_orders,read_products,read_inventory';
const CONFIG = { shop: 'demo.myshopify.com', clientId: 'cid', clientSecret: 'top-secret', apiVersion: '2026-10' };
const json = (body, status = 200, headers = {}) => new Response(JSON.stringify(body), { status, headers });
const SHOP = { data: { shop: { name: 'Demo' } } };

/** token(n)、graphql(n) 决定第 n 次（从 1 起）取令牌、查询时怎么应答。 */
function setup({ token = (n) => json({ access_token: `t${n}`, scope: SCOPE, expires_in: 86399 }), graphql = () => json(SHOP), config = CONFIG } = {}) {
  const s = { now: 1_000_000, tokens: [], queries: [], sleeps: [] };
  s.client = createClient(config, {
    now: () => s.now,
    sleep: async (ms) => { s.sleeps.push(ms); },
    fetch: async (url, init) => {
      const list = url.endsWith('/admin/oauth/access_token') ? s.tokens : s.queries;
      list.push({ url, init });
      return list === s.tokens ? token(s.tokens.length) : graphql(s.queries.length);
    },
  });
  s.used = () => s.queries.map((q) => q.init.headers['X-Shopify-Access-Token']);
  return s;
}

test('取令牌的请求符合客户端凭据授权，之后复用同一个令牌', async () => {
  const s = setup();
  await s.client.run('Shop');
  await s.client.run('Shop');
  assert.equal(s.tokens.length, 1);
  assert.equal(s.tokens[0].url, 'https://demo.myshopify.com/admin/oauth/access_token');
  assert.equal(s.tokens[0].init.headers['Content-Type'], 'application/x-www-form-urlencoded');
  assert.deepEqual(Object.fromEntries(new URLSearchParams(s.tokens[0].init.body)), { grant_type: 'client_credentials', client_id: 'cid', client_secret: 'top-secret' });
  assert.equal(s.queries[0].url, 'https://demo.myshopify.com/admin/api/2026-10/graphql.json');
  assert.equal(s.queries[0].init.redirect, 'manual');
  assert.deepEqual(s.used(), ['t1', 't1']);
});

test('过期前 5 分钟换新令牌', async () => {
  const s = setup();
  await s.client.run('Shop');
  s.now += (86399 - 301) * 1000;
  await s.client.run('Shop');
  s.now += 2000;
  await s.client.run('Shop');
  assert.deepEqual(s.used(), ['t1', 't1', 't2']);
});

test('同时来的调用只换一次令牌', async () => {
  const s = setup();
  await Promise.all([s.client.run('Shop'), s.client.run('Shop'), s.client.run('Shop')]);
  assert.equal(s.tokens.length, 1);
});

test('提前换令牌失败时先用旧的，真过期了才报错', async () => {
  const s = setup({ token: (n) => (n === 1 ? json({ access_token: 't1', scope: SCOPE, expires_in: 86399 }) : json({}, 503)) });
  await s.client.run('Shop');
  s.now += (86399 - 60) * 1000;
  await s.client.run('Shop');
  assert.deepEqual(s.used(), ['t1', 't1']);
  s.now += 61_000;
  await assert.rejects(s.client.run('Shop'), { code: 'upstream_error', retryable: true });
});

test('令牌被提前作废（401）时换一次再试，还是 401 就报错', async () => {
  const s = setup({ graphql: (n) => (n === 1 ? json({}, 401) : json(SHOP)) });
  await s.client.run('Shop');
  assert.deepEqual(s.used(), ['t1', 't2']);
  const dead = setup({ graphql: () => json({}, 401) });
  await assert.rejects(dead.client.run('Shop'), { code: 'requires_configuration' });
  assert.equal(dead.queries.length, 2);
});

test('只读：所有登记的查询都是 query，别的发不出去', async () => {
  for (const { document, scopes } of Object.values(QUERIES)) {
    assertReadOnly(document);
    assert.ok(scopes.every((x) => x.startsWith('read_')));
    assert.doesNotMatch(document, /\b(customer|email|phone|\w*[aA]ddress|note)\b/);
  }
  assert.ok(Object.isFrozen(QUERIES));
  assert.throws(() => assertReadOnly('mutation X { a }'));
  assert.throws(() => assertReadOnly('query X { a } mutation Y { b }'));
  const s = setup();
  await assert.rejects(s.client.run('productDelete'), /未登记/);
  await assert.rejects(s.client.run('constructor'), /未登记/);
  assert.equal(s.tokens.length + s.queries.length, 0);
});

test('应用有写权限时拒绝工作，一条查询也不发', async () => {
  const s = setup({ token: () => json({ access_token: 't', scope: 'read_orders,write_products', expires_in: 86399 }) });
  await assert.rejects(s.client.run('Shop'), /write_products/);
  assert.equal(s.queries.length, 0);
});

test('缺权限时说明缺哪个', async () => {
  const s = setup({ token: () => json({ access_token: 't', scope: 'read_products', expires_in: 86399 }) });
  await assert.rejects(s.client.run('Orders', { first: 1 }), /read_orders/);
  assert.equal(s.queries.length, 0);
});

test('限流时按额度恢复速度等待再试，最多 3 次', async () => {
  const throttled = () => json({ errors: [{ message: 'Throttled', extensions: { code: 'THROTTLED' } }], extensions: { cost: { requestedQueryCost: 500, throttleStatus: { currentlyAvailable: 100, restoreRate: 100 } } } });
  const s = setup({ graphql: (n) => (n === 1 ? throttled() : json(SHOP)) });
  await s.client.run('Shop');
  assert.deepEqual(s.sleeps, [4000]);
  const stuck = setup({ graphql: throttled });
  await assert.rejects(stuck.client.run('Shop'), { code: 'rate_limited', retryable: true });
  assert.equal(stuck.queries.length, 3);
});

test('报错里没有密钥和令牌；查询部分出错时整个失败', async () => {
  const rejected = setup({ token: () => new Response('Oauth error app_not_installed: top-secret', { status: 400 }) });
  await assert.rejects(rejected.client.run('Shop'), (e) => e.code === 'requires_configuration' && /还没有安装/.test(e.message) && !e.message.includes('top-secret'));
  const partial = setup({ graphql: () => json({ data: { shop: null }, errors: [{ message: 'bad shpat_abc123', extensions: { code: 'ACCESS_DENIED' } }] }) });
  await assert.rejects(partial.client.run('Shop'), (e) => /Protected customer data/.test(e.message) && !e.message.includes('shpat_abc123'));
});

test('Shopify 换用别的 API 版本时给出提醒', async () => {
  const s = setup({ graphql: () => json(SHOP, 200, { 'X-Shopify-API-Version': '2027-10' }) });
  assert.equal(s.client.versionWarning(), null);
  await s.client.run('Shop');
  assert.match(s.client.versionWarning(), /2027-10/);
});

test('配置：缺变量时说名字，店铺域名只认 myshopify.com', () => {
  assert.throws(() => readConfig({}), /SHOPIFY_SHOP、SHOPIFY_CLIENT_ID、SHOPIFY_CLIENT_SECRET/);
  const env = { SHOPIFY_CLIENT_ID: 'a', SHOPIFY_CLIENT_SECRET: 'b' };
  assert.equal(readConfig({ ...env, SHOPIFY_SHOP: 'Demo' }).shop, 'demo.myshopify.com');
  for (const bad of ['evil.com', 'demo.myshopify.com.evil.com', 'https://demo.myshopify.com', 'evil.com/x.myshopify.com']) {
    assert.throws(() => readConfig({ ...env, SHOPIFY_SHOP: bad }), { code: 'requires_configuration' }, bad);
  }
});
