# 店铺归因的示例数据

全部是编的，格式照 Shopify 中文后台导出的 CSV。用法见 [`docs/ip/attribution.md`](../../../docs/ip/attribution.md)，评测见 `evals/attribution-smoke.yaml`。

- `demo-store/`：2026 年 5、6 月的访问明细，带来源；另有按月转化、付款和一份客户首购队列。
- `demo-country-only/`：同一家店，只有国家，没有来源。
