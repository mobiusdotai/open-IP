#!/usr/bin/env node
// 命令行入口：起 MCP 服务，或在本机手工试工具。
import { runStdio } from '../src/stdio.js';
import { callTool, TOOLS } from '../src/tools.js';

const HELP = `shopify-mcp：Shopify 店铺数据的只读 MCP 服务

用法：
  shopify-mcp [mcp]                     在标准输入输出上起 MCP 服务
  shopify-mcp check                     用当前凭据把几类数据各读一条，只报成败，不打印数据
  shopify-mcp call <工具> [JSON 参数]   调一个工具
  shopify-mcp tools                     列出工具

环境变量：
  SHOPIFY_SHOP           <店名>.myshopify.com
  SHOPIFY_CLIENT_ID      Dev Dashboard 里应用的 Client ID
  SHOPIFY_CLIENT_SECRET  同一处的 Client secret，只放环境变量
  SHOPIFY_API_VERSION    可选，默认 2026-10
  SHOPIFY_MOCK=1         用模拟数据，不联网，不需要凭据
`;

const [command = 'mcp', name, raw] = process.argv.slice(2);
if (command === 'mcp') {
  runStdio();
} else if (command === 'check') {
  if (process.env.SHOPIFY_MOCK === '1') process.stdout.write('SHOPIFY_MOCK=1，下面检查的是模拟数据，不是真实店铺。\n');
  for (const [tool, args] of [['get_shop', {}], ['list_orders', { limit: 1 }], ['list_products', { limit: 1 }], ['list_inventory', { limit: 1 }]]) {
    const r = await callTool(tool, args);
    process.stdout.write(`${r.isError ? '✗' : '✓'} ${tool}${r.isError ? `  ${r.content[0].text}` : ''}\n`);
    if (r.isError) process.exitCode = 1;
  }
} else if (command === 'call') {
  let args = {};
  try { if (raw) args = JSON.parse(raw); } catch { process.stderr.write('参数要是 JSON 对象。\n'); process.exit(2); }
  const r = await callTool(name, args);
  if (!r) { process.stderr.write(`没有工具 ${name}\n`); process.exit(2); }
  process.stdout.write(`${r.content[0].text}\n`);
  if (r.isError) process.exitCode = 1;
} else if (command === 'tools') {
  for (const t of TOOLS) process.stdout.write(`${t.name.padEnd(18)} ${t.title}\n`);
} else {
  process.stdout.write(HELP);
  if (!['help', '--help', '-h'].includes(command)) process.exitCode = 2;
}
