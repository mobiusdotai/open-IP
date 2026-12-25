// MCP 的 stdio 传输：标准输入输出上每行一条 JSON-RPC，日志只写标准错误。
import { createInterface } from 'node:readline';
import { handleRaw, SERVER_INFO } from './mcp.js';

export function runStdio({ input = process.stdin, output = process.stdout, log = (m) => process.stderr.write(`${m}\n`) } = {}) {
  log(`${SERVER_INFO.name} ${SERVER_INFO.version} ready on stdio`);
  createInterface({ input, crlfDelay: Infinity }).on('line', (line) => {
    if (!line.trim()) return;
    handleRaw(line)
      .then((reply) => { if (reply) output.write(`${reply}\n`); })
      .catch((e) => log(`handler error: ${e?.stack || e}`));
  });
}
