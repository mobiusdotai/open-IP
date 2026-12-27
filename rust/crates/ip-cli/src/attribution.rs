//! `ip attribution`：店铺归因的命令行（`docs/ip/attribution.md`）。

use std::path::PathBuf;

use anyhow::Context;
use clap::Subcommand;
use ip_attribution::import::{self, Options};
use ip_attribution::serve::{self, Library};
use ip_attribution::source::Rules;

#[derive(Subcommand)]
pub enum AttributionCommand {
    /// 导入 Shopify 后台导出的 CSV，汇总成一个批次。原始文件不改、不复制；点击编号、完整链接、城市不留。
    Import {
        /// CSV 文件，或放着 CSV 的目录（只看这一层）。
        #[arg(required = true)]
        paths: Vec<PathBuf>,
        /// 归因数据目录，和 serve 用同一个。
        #[arg(long, default_value = "data/attribution")]
        data: PathBuf,
        /// 批次名，字母、数字、- 和 _。
        #[arg(long)]
        name: String,
        /// 这家店的来源对照表；省略时用自带的（crates/ip-attribution/src/default-rules.yaml）。
        #[arg(long)]
        rules: Option<PathBuf>,
        /// 数据区间的第一天，YYYY-MM-DD。省略时从访问明细的文件名里取。
        #[arg(long, requires = "to")]
        from: Option<String>,
        /// 数据区间的最后一天。
        #[arg(long, requires = "from")]
        to: Option<String>,
        /// 同名批次已经有了时覆盖。
        #[arg(long)]
        replace: bool,
    },
    /// 在命令行里调一个工具，看员工会看到什么：diagnosis_list、segment_funnel、compare_periods、reconcile。
    Call {
        tool: String,
        /// 参数，一个 JSON 对象。
        #[arg(default_value = "{}")]
        args: String,
        #[arg(long, default_value = "data/attribution")]
        data: PathBuf,
    },
    /// 在 stdin、stdout 上提供只读的 MCP 工具，由 ip.yaml 的 mcp_servers 启动。
    Serve {
        #[arg(long, default_value = "data/attribution")]
        data: PathBuf,
    },
}

pub fn main(command: AttributionCommand) -> anyhow::Result<()> {
    match command {
        AttributionCommand::Import {
            paths,
            data,
            name,
            rules,
            from,
            to,
            replace,
        } => {
            let rules = match rules {
                Some(path) => {
                    let text = std::fs::read_to_string(&path).with_context(|| format!("读取 {}", path.display()))?;
                    Rules::parse(&text)?
                }
                None => Rules::default(),
            };
            let options = Options {
                name,
                rules,
                period: from.zip(to),
            };
            let batch = import::import(&paths, &options)?;
            let saved = batch.save(&data, replace)?;
            for f in &batch.files {
                let mark = if f.used { "✓" } else { "－" };
                let rows = if f.used {
                    format!("，{} 行", f.rows)
                } else {
                    String::new()
                };
                let note = f.note.as_deref().map(|n| format!("。{n}")).unwrap_or_default();
                println!("{mark} {}：{}{rows}{note}", f.file, f.report);
            }
            println!(
                "批次 {}（{} 至 {}）写入 {}",
                batch.name,
                batch.from,
                batch.to,
                saved.display()
            );
            Ok(())
        }
        AttributionCommand::Call { tool, args, data } => {
            let args = serde_json::from_str(&args).context("参数要是一个 JSON 对象")?;
            let out = Library::new(&data).call(&tool, args)?;
            println!("{}", serde_json::to_string_pretty(&out)?);
            Ok(())
        }
        AttributionCommand::Serve { data } => {
            tokio::runtime::Builder::new_multi_thread()
                .enable_all()
                .build()?
                .block_on(serve::stdio(&data))?;
            Ok(())
        }
    }
}
