// Shopify Admin GraphQL 的只读客户端：客户端凭据授权取令牌，快过期时自动换，限流时等一等再试。
//
// 官方文档（2026-12-22 核对）：
// - 授权：https://shopify.dev/docs/apps/build/authentication-authorization/access-tokens/client-credentials-grant
//   应用和店铺要在同一个 Shopify 组织里；令牌 24 小时过期，没有 refresh token，过期就用同一对凭据再取一个。
// - 限流：https://shopify.dev/docs/api/usage/response-codes，GraphQL 被限流时 HTTP 是 200，错误码在 errors[].extensions.code。
//
// 只读靠三处保证：只能发 queries.js 表里的 query；店铺给的权限里有任何 write_ 就拒绝工作；令牌只在内存里，不落盘、不进结果和报错。
import { ShopifyError } from './errors.js';
import { assertReadOnly, QUERIES } from './queries.js';

export const DEFAULT_API_VERSION = '2026-10';
const MAX_BYTES = 16 * 1024 * 1024;
const TIMEOUT_MS = 30_000;
const REFRESH_MARGIN_MS = 5 * 60_000; // 提前 5 分钟换令牌
const MAX_ATTEMPTS = 3; // 被限流时一共试几次
const SHOP_RE = /^[a-z0-9][a-z0-9-]*\.myshopify\.com$/;

/** 从环境变量读配置。缺了哪个就说哪个，不回显值。 */
export function readConfig(env = process.env) {
  const missing = ['SHOPIFY_SHOP', 'SHOPIFY_CLIENT_ID', 'SHOPIFY_CLIENT_SECRET'].filter((k) => !env[k]?.trim());
  if (missing.length) {
    throw new ShopifyError('requires_configuration', `没有设置环境变量 ${missing.join('、')}。没有店铺时可以设 SHOPIFY_MOCK=1 用模拟数据。`);
  }
  let shop = env.SHOPIFY_SHOP.trim().toLowerCase();
  if (!shop.includes('.')) shop += '.myshopify.com';
  // 密钥会发给这个域名，所以只认 myshopify.com。
  if (!SHOP_RE.test(shop)) throw new ShopifyError('requires_configuration', 'SHOPIFY_SHOP 要写成 <店名>.myshopify.com，不带 https:// 和路径，也不能用自定义域名。');
  const apiVersion = env.SHOPIFY_API_VERSION?.trim() || DEFAULT_API_VERSION;
  if (!/^\d{4}-\d{2}$/.test(apiVersion)) throw new ShopifyError('requires_configuration', 'SHOPIFY_API_VERSION 要写成 2026-10 这样的稳定版本号。');
  return { shop, clientId: env.SHOPIFY_CLIENT_ID.trim(), clientSecret: env.SHOPIFY_CLIENT_SECRET.trim(), apiVersion };
}

/**
 * @param {{shop:string,clientId:string,clientSecret:string,apiVersion:string,mock?:boolean}} config
 * @param {{fetch?:typeof fetch,now?:()=>number,sleep?:(ms:number)=>Promise<void>}} [deps] 测试时替换
 */
export function createClient(config, deps = {}) {
  const doFetch = deps.fetch ?? ((...a) => fetch(...a));
  const now = deps.now ?? Date.now;
  const sleep = deps.sleep ?? ((ms) => new Promise((r) => setTimeout(r, ms)));
  const base = `https://${config.shop}`;

  /** @type {{value:string,scopes:string[],refreshAt:number,expiresAt:number}|null} */
  let token = null;
  /** @type {Promise<any>|null} 正在进行的取令牌请求；同时来的调用共用这一次 */
  let pending = null;
  let shopInfo = null;
  let servedVersion = null;

  async function post(path, headers, body) {
    let response;
    try {
      response = await doFetch(base + path, {
        method: 'POST',
        headers: { Accept: 'application/json', 'User-Agent': 'open-ip-shopify-mcp/0.1 (read-only)', ...headers },
        body,
        redirect: 'manual', // 不跟随跳转，免得把密钥或令牌带到别的地址
        signal: AbortSignal.timeout(TIMEOUT_MS),
      });
      return { response, text: await readBody(response) };
    } catch (error) {
      if (error instanceof ShopifyError) throw error;
      const name = /** @type {any} */ (error)?.name;
      if (name === 'TimeoutError' || name === 'AbortError') throw new ShopifyError('upstream_timeout', `${config.shop} 没有及时响应。`, true);
      throw new ShopifyError('upstream_error', `连不上 ${config.shop}。`, true);
    }
  }

  async function requestToken() {
    const startedAt = now();
    const { response, text } = await post(
      '/admin/oauth/access_token',
      { 'Content-Type': 'application/x-www-form-urlencoded' },
      new URLSearchParams({ grant_type: 'client_credentials', client_id: config.clientId, client_secret: config.clientSecret }).toString(),
    );
    if (!response.ok) throw tokenError(response.status, text, config.shop);
    const data = parseJson(text, '取令牌的响应');
    if (typeof data?.access_token !== 'string' || !data.access_token || !(data.expires_in > 0) || typeof data.scope !== 'string') {
      throw new ShopifyError('upstream_error', 'Shopify 返回的令牌响应缺少 access_token、scope 或 expires_in。');
    }
    const scopes = data.scope.split(/[\s,]+/).filter(Boolean);
    const writes = scopes.filter((s) => /(^|_)write_/.test(s));
    if (writes.length) {
      throw new ShopifyError('requires_configuration', `这个应用有写入权限（${writes.join('、')}），本服务只接受只读权限，已拒绝使用。请在 Dev Dashboard 发布一个只含 read_ 权限的版本并在店铺里批准。`);
    }
    const life = data.expires_in * 1000;
    token = { value: data.access_token, scopes, expiresAt: startedAt + life, refreshAt: startedAt + life - Math.min(REFRESH_MARGIN_MS, life / 2) };
    return token;
  }

  async function getToken() {
    if (token && now() < token.refreshAt) return token;
    pending ??= requestToken().finally(() => { pending = null; });
    try {
      return await pending;
    } catch (error) {
      // 提前换令牌时碰上网络抖动，旧的还没过期就先用着。
      if (error.retryable && token && now() < token.expiresAt) return token;
      throw error;
    }
  }

  /** 执行 queries.js 里的一条查询。 @param {keyof typeof QUERIES} name @param {Record<string,unknown>} [variables] */
  async function run(name, variables = {}) {
    if (!Object.hasOwn(QUERIES, name)) throw new Error(`未登记的查询：${name}`);
    const { document, scopes } = QUERIES[name];
    assertReadOnly(document);
    let reauthorized = false;
    for (let attempt = 1; ; ) {
      const auth = await getToken();
      const lacking = scopes.filter((s) => !auth.scopes.includes(s));
      if (lacking.length) throw new ShopifyError('requires_configuration', `店铺没有给这个应用 ${lacking.join('、')} 权限。请在 Dev Dashboard 发布带这些权限的新版本，并在店铺里批准。`);

      const { response, text } = await post(
        `/admin/api/${config.apiVersion}/graphql.json`,
        { 'Content-Type': 'application/json', 'X-Shopify-Access-Token': auth.value },
        JSON.stringify({ query: document, operationName: name, variables }),
      );
      if (response.status === 401 && !reauthorized) {
        // 令牌被提前作废（比如换过密钥、重装过应用）：丢掉它，重取一次。别的调用已经换过就不动。
        reauthorized = true;
        if (token === auth) token = null;
        continue;
      }
      let body = null;
      let throttled = response.status === 429;
      if (!throttled) {
        if (!response.ok) throw httpError(response.status, config.shop);
        body = parseJson(text, '查询响应');
        throttled = Boolean(body?.errors?.some?.((e) => e?.extensions?.code === 'THROTTLED'));
      }
      if (throttled) {
        if (attempt >= MAX_ATTEMPTS) throw new ShopifyError('rate_limited', 'Shopify 正在限流，请稍后再试。', true);
        attempt++;
        await sleep(throttleWait(body?.extensions?.cost, response.headers.get('retry-after')));
        continue;
      }
      // 有任何错误就整个失败，不把缺了一部分的数据当成完整结果交出去。
      if (body?.errors) throw graphqlError(body.errors);
      if (!body?.data) throw new ShopifyError('upstream_error', 'Shopify 的响应里没有 data。');
      servedVersion = response.headers.get('x-shopify-api-version') ?? servedVersion;
      return body.data;
    }
  }

  return {
    mock: Boolean(config.mock),
    run,
    now,
    /** 店铺名、币种、时区；一个进程里只取一次。 */
    async shop() { return (shopInfo ??= (await run('Shop')).shop); },
    async scopes() { return (await getToken()).scopes; },
    /** 请求的版本下线后，Shopify 会改用别的版本应答，这里给出提醒。 */
    versionWarning() {
      return servedVersion && servedVersion !== config.apiVersion
        ? `请求的 API 版本 ${config.apiVersion} 已不可用，Shopify 用 ${servedVersion} 应答，需要升级 SHOPIFY_API_VERSION。` : null;
    },
  };
}

async function readBody(response) {
  const reader = response.body?.getReader();
  if (!reader) return '';
  const chunks = [];
  let size = 0;
  for (;;) {
    const { done, value } = await reader.read();
    if (done) return Buffer.concat(chunks).toString('utf8');
    size += value.byteLength;
    if (size > MAX_BYTES) { await reader.cancel(); throw new ShopifyError('upstream_error', 'Shopify 的响应超过 16 MiB。'); }
    chunks.push(value);
  }
}

function parseJson(text, what) {
  try { return JSON.parse(text); } catch { throw new ShopifyError('upstream_error', `${what}不是合法的 JSON。`); }
}

/** 取令牌失败。只按官方文档列的错误名给说明，不回显响应正文。 */
function tokenError(status, text, shop) {
  const known = {
    shop_not_permitted: '应用和店铺不在同一个 Shopify 组织里，不能用客户端凭据授权。',
    app_not_installed: '应用还没有安装到这家店。请在 Dev Dashboard 里安装。',
    application_cannot_be_found: '找不到这个应用。请核对 SHOPIFY_CLIENT_ID（是 Settings 里的 Client ID，不是网址里的数字编号）。',
  };
  const name = Object.keys(known).find((k) => text.includes(k));
  if (name) return new ShopifyError('requires_configuration', `${known[name]}（${name}）`);
  if (status === 429 || status >= 500) return new ShopifyError(status === 429 ? 'rate_limited' : 'upstream_error', `向 ${shop} 取令牌失败（HTTP ${status}）。`, true);
  return new ShopifyError('requires_configuration', `向 ${shop} 取令牌被拒（HTTP ${status}）。请核对 SHOPIFY_SHOP、SHOPIFY_CLIENT_ID 和 SHOPIFY_CLIENT_SECRET。`);
}

function httpError(status, shop) {
  if (status === 401) return new ShopifyError('requires_configuration', 'Shopify 不接受刚换的新令牌（HTTP 401）。请确认应用还装在店铺里。');
  if (status === 404) return new ShopifyError('requires_configuration', `${shop} 返回 404。请核对 SHOPIFY_SHOP。`);
  return new ShopifyError('upstream_error', `${shop} 返回 HTTP ${status}。`, status >= 500);
}

function graphqlError(errors) {
  const list = Array.isArray(errors) ? errors : [{ message: String(errors) }];
  const message = list.map((e) => String(e?.message ?? '')).join('；').replace(/shp[a-z]{2}_\w+/g, '…').slice(0, 300);
  const codes = list.map((e) => e?.extensions?.code);
  if (codes.includes('ACCESS_DENIED')) {
    return new ShopifyError('requires_configuration', `Shopify 拒绝访问：${message}。读订单还要在 Dev Dashboard 的应用 Settings > Access requests 里申请 Protected customer data（只需要不含姓名、邮箱、电话、地址的那一级）。`);
  }
  return new ShopifyError('upstream_error', `Shopify 查询出错：${message}`, codes.includes('INTERNAL_SERVER_ERROR'));
}

/** 等到额度够这次查询用。官方建议至少退避 1 秒；最多等 10 秒。 */
function throttleWait(cost, retryAfter) {
  const status = cost?.throttleStatus;
  const lacking = (cost?.requestedQueryCost ?? 0) - (status?.currentlyAvailable ?? 0);
  const ms = Number(retryAfter) > 0 ? Number(retryAfter) * 1000 : status?.restoreRate > 0 ? (lacking / status.restoreRate) * 1000 : 0;
  return Math.min(10_000, Math.max(1_000, Math.ceil(ms)));
}
