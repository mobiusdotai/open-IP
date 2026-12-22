/** 给模型和人看的错误。code 供程序判断，retryable 表示过一会儿再试可能成功。 */
export class ShopifyError extends Error {
  /** @param {string} code @param {string} message @param {boolean} [retryable] */
  constructor(code, message, retryable = false) {
    super(message);
    this.code = code;
    this.retryable = retryable;
  }
}
