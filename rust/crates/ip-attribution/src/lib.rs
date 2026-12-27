//! 店铺归因的计算引擎（`docs/ip/attribution.md`）。
//!
//! 数字全部在这里算，归因岗位（模型）只读算好的结果：
//! - [`import`]：读 Shopify 后台导出的 CSV，按列名认报表，洗掉能认出人的内容，汇总成一个批次；
//! - [`source`]：判每次访问的来源，记下依据，标出互相矛盾的标签；
//! - [`batch`]：批次的数据结构和存取；
//! - [`analyze`]：漏斗、两个时期的变化拆解、诊断清单、对账；
//! - [`serve`]：把上面四样结果做成只读的 MCP 工具。

pub mod analyze;
pub mod batch;
pub mod import;
pub mod serve;
pub mod source;

#[derive(Debug, thiserror::Error)]
pub enum Error {
    #[error("来源对照表：{0}")]
    Rules(String),
    #[error("{file}：{reason}")]
    File { file: String, reason: String },
    #[error("{0}")]
    Input(String),
}

impl Error {
    pub(crate) fn file(path: &std::path::Path, reason: impl std::fmt::Display) -> Self {
        Self::File {
            file: path.display().to_string(),
            reason: reason.to_string(),
        }
    }
}
