//! 只读的 MCP 工具，给归因岗位用。工具只读数据目录里的批次，不写、不联网、不接受查询语句。

use std::collections::HashMap;
use std::path::{Path, PathBuf};
use std::sync::{Arc, Mutex};
use std::time::SystemTime;

use rmcp::model::{
    CallToolRequestParams, CallToolResponse, CallToolResult, ContentBlock, ListToolsResult, PaginatedRequestParams,
    ServerCapabilities, ServerConfig, Tool,
};
use rmcp::service::{RequestContext, RoleServer};
use rmcp::{ErrorData, ServerHandler, ServiceExt};
use serde::Deserialize;
use serde::de::DeserializeOwned;
use serde_json::{Value, json};

use crate::Error;
use crate::analyze::{self, Filter, Metric};
use crate::batch::{self, Batch, Dim};

type Loaded = (SystemTime, u64, Arc<Batch>);

/// 数据目录里的批次。文件变了就重读，所以服务开着也能导入新数据。
#[derive(Clone)]
pub struct Library {
    dir: PathBuf,
    cache: Arc<Mutex<HashMap<String, Loaded>>>,
}

#[derive(Default, Deserialize)]
#[serde(default, deny_unknown_fields)]
struct BatchArgs {
    batch: Option<String>,
}

#[derive(Default, Deserialize)]
#[serde(default, deny_unknown_fields)]
struct FunnelArgs {
    batch: Option<String>,
    only: HashMap<String, String>,
    exclude: HashMap<String, String>,
    core_only: bool,
    by: Option<String>,
    limit: Option<usize>,
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct CompareArgs {
    #[serde(default)]
    batch: Option<String>,
    from: String,
    to: String,
    #[serde(default)]
    metric: Metric,
    #[serde(default)]
    by: Option<String>,
    #[serde(default)]
    only: HashMap<String, String>,
    #[serde(default)]
    exclude: HashMap<String, String>,
    #[serde(default)]
    core_only: bool,
}

impl Library {
    pub fn new(dir: &Path) -> Self {
        Self {
            dir: dir.to_owned(),
            cache: Arc::default(),
        }
    }

    fn load(&self, name: &str) -> Result<Arc<Batch>, Error> {
        let path = batch::file_of(&self.dir, name)?;
        let meta = std::fs::metadata(&path)
            .map_err(|_| Error::Input(format!("没有批次“{name}”，现有：{}", batch::list(&self.dir).join("、"))))?;
        let stamp = (meta.modified().unwrap_or(SystemTime::UNIX_EPOCH), meta.len());
        let mut cache = self.cache.lock().unwrap_or_else(std::sync::PoisonError::into_inner);
        if let Some((time, len, batch)) = cache.get(name)
            && (*time, *len) == stamp
        {
            return Ok(batch.clone());
        }
        let batch = Arc::new(Batch::load(&path)?);
        cache.insert(name.to_owned(), (stamp.0, stamp.1, batch.clone()));
        Ok(batch)
    }

    /// 不写批次名时用最近导入的一个。
    fn pick(&self, name: Option<&str>) -> Result<Arc<Batch>, Error> {
        if let Some(name) = name {
            return self.load(name);
        }
        let names = batch::list(&self.dir);
        if names.is_empty() {
            return Err(Error::Input(
                "未取得：还没有导入店铺数据。请管理员在主机上运行 ip attribution import".into(),
            ));
        }
        let mut latest: Option<Arc<Batch>> = None;
        for name in &names {
            let batch = self.load(name)?;
            if latest.as_ref().is_none_or(|l| batch.imported_at_ms > l.imported_at_ms) {
                latest = Some(batch);
            }
        }
        latest.ok_or_else(|| Error::Input("没有可用的批次".into()))
    }

    /// 执行一个工具。
    pub fn call(&self, tool: &str, args: Value) -> Result<Value, Error> {
        let dim = |by: Option<String>| by.as_deref().map(Dim::parse).transpose();
        match tool {
            "diagnosis_list" => {
                let a: BatchArgs = parse(args)?;
                let mut out = analyze::diagnose(&*self.pick(a.batch.as_deref())?);
                out["全部批次"] = json!(batch::list(&self.dir));
                Ok(out)
            }
            "segment_funnel" => {
                let a: FunnelArgs = parse(args)?;
                let filter = Filter {
                    only: a.only,
                    exclude: a.exclude,
                    core_only: a.core_only,
                };
                analyze::funnel(&*self.pick(a.batch.as_deref())?, &filter, dim(a.by)?, a.limit)
            }
            "compare_periods" => {
                let a: CompareArgs = parse(args)?;
                let filter = Filter {
                    only: a.only,
                    exclude: a.exclude,
                    core_only: a.core_only,
                };
                let batch = self.pick(a.batch.as_deref())?;
                analyze::compare(&batch, &a.from, &a.to, a.metric, dim(a.by)?, &filter)
            }
            "reconcile" => {
                let a: BatchArgs = parse(args)?;
                Ok(analyze::reconcile(&*self.pick(a.batch.as_deref())?))
            }
            _ => Err(Error::Input(format!("没有工具 {tool}"))),
        }
    }
}

fn parse<T: DeserializeOwned>(args: Value) -> Result<T, Error> {
    serde_json::from_value(args).map_err(|e| Error::Input(format!("参数不对：{e}")))
}

/// 工具名、说明、参数。
pub fn tools() -> Vec<(&'static str, &'static str, Value)> {
    let batch = json!({ "type": "string", "description": "批次名；不写用最近导入的一个" });
    let dims: Vec<&str> = Dim::ALL.iter().map(|d| d.id()).collect();
    let by = json!({ "type": "string", "enum": dims });
    let map = |what: &str| {
        json!({
            "type": "object",
            "additionalProperties": { "type": "string" },
            "description": format!("{what}，写成 维度: 值，比如 {{\"channel\": \"YouTube 商品展示\"}}；维度和 by 的取值一样")
        })
    };
    vec![
        (
            "diagnosis_list",
            "诊断清单：程序按影响大小排好的问题（哪个人群拉低总体、增长来自哪里、标签冲突、来源丢失），每条带编号、数字、证据等级和怎么验证；最后列出还缺的数据。先调这个。",
            json!({ "type": "object", "properties": { "batch": batch }, "additionalProperties": false }),
        ),
        (
            "segment_funnel",
            "某个人群的漏斗：访问、到达结账、完成购买、转化率、结账完成率。可以只看或排除某些人群，再按一个维度分开列。",
            json!({
                "type": "object",
                "properties": {
                    "batch": batch,
                    "only": map("只看"),
                    "exclude": map("排除"),
                    "core_only": { "type": "boolean", "description": "只看核心市场" },
                    "by": by,
                    "limit": { "type": "integer", "minimum": 1, "maximum": 50, "description": "最多列几组，默认 15" }
                },
                "additionalProperties": false
            }),
        ),
        (
            "compare_periods",
            "比较两个月：总变化拆成结构影响（人群占比变了）和表现影响（人群自己的比率变了），按影响大小列出人群。明细没有按月拆开时只给总数，并写明缺什么。",
            json!({
                "type": "object",
                "properties": {
                    "batch": batch,
                    "from": { "type": "string", "description": "前一个月，YYYY-MM" },
                    "to": { "type": "string", "description": "后一个月，YYYY-MM" },
                    "metric": { "type": "string", "enum": ["checkout_completion", "conversion"], "description": "checkout_completion 是结账完成率（默认），conversion 是转化率" },
                    "by": by,
                    "only": map("只看"),
                    "exclude": map("排除"),
                    "core_only": { "type": "boolean", "description": "只看核心市场" }
                },
                "required": ["from", "to"],
                "additionalProperties": false
            }),
        ),
        (
            "reconcile",
            "对账：访问数、购买数在几份报表里各是多少、差多少，付款总额和净额，每个导入文件认成了什么，还缺哪些数据（广告花费、订单、成本）。",
            json!({ "type": "object", "properties": { "batch": batch }, "additionalProperties": false }),
        ),
    ]
}

impl ServerHandler for Library {
    fn get_info(&self) -> ServerConfig {
        ServerConfig::new(ServerCapabilities::builder().enable_tools().build())
    }

    async fn list_tools(
        &self,
        _request: Option<PaginatedRequestParams>,
        _context: RequestContext<RoleServer>,
    ) -> Result<ListToolsResult, ErrorData> {
        let list = tools()
            .into_iter()
            .map(|(name, about, schema)| {
                let schema = schema.as_object().cloned().unwrap_or_default();
                Tool::new(name, about, Arc::new(schema))
            })
            .collect();
        Ok(ListToolsResult::with_all_items(list))
    }

    async fn call_tool(
        &self,
        request: CallToolRequestParams,
        _context: RequestContext<RoleServer>,
    ) -> Result<CallToolResponse, ErrorData> {
        let args = Value::Object(request.arguments.unwrap_or_default());
        let library = self.clone();
        // 读文件和汇总都是同步的，放到阻塞线程里。
        let result = tokio::task::spawn_blocking(move || library.call(&request.name, args))
            .await
            .map_err(|e| ErrorData::internal_error(e.to_string(), None))?;
        let result = match result {
            Ok(value) => CallToolResult::success(vec![ContentBlock::text(value.to_string())]),
            Err(e) => CallToolResult::error(vec![ContentBlock::text(e.to_string())]),
        };
        Ok(result.into())
    }
}

/// 在 stdin、stdout 上提供服务，直到对方断开。
pub async fn stdio(dir: &Path) -> Result<(), Error> {
    let failed = |e: String| Error::Input(format!("MCP 服务出错：{e}"));
    let service = Library::new(dir)
        .serve(rmcp::transport::stdio())
        .await
        .map_err(|e| failed(e.to_string()))?;
    service.waiting().await.map_err(|e| failed(e.to_string()))?;
    Ok(())
}
