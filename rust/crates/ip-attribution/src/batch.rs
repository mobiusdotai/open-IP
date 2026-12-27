//! 一个批次：一次导入的全部结果，已经汇总，不含单个访客、订单号和点击编号。
//!
//! 存成数据目录下的 `<名字>.json`，写临时文件再改名，读的一方不会看到写了一半的文件。

use std::collections::HashMap;
use std::io::Write;
use std::path::{Path, PathBuf};

use serde::{Deserialize, Serialize};

use crate::Error;

/// 格式变了就加一，旧文件要重新导入。
const VERSION: u32 = 1;

/// 漏斗能按哪些维度看。
#[derive(Clone, Copy, Debug, PartialEq, Eq, Hash, Serialize, Deserialize)]
#[serde(rename_all = "snake_case")]
pub enum Dim {
    Month,
    Channel,
    Basis,
    Country,
    LandingType,
    LandingPath,
    Campaign,
    ShopifyType,
}

impl Dim {
    pub const ALL: [Self; 8] = [
        Self::Month,
        Self::Channel,
        Self::Basis,
        Self::Country,
        Self::LandingType,
        Self::LandingPath,
        Self::Campaign,
        Self::ShopifyType,
    ];

    pub const fn id(self) -> &'static str {
        match self {
            Self::Month => "month",
            Self::Channel => "channel",
            Self::Basis => "basis",
            Self::Country => "country",
            Self::LandingType => "landing_type",
            Self::LandingPath => "landing_path",
            Self::Campaign => "campaign",
            Self::ShopifyType => "shopify_type",
        }
    }

    pub const fn label(self) -> &'static str {
        match self {
            Self::Month => "月份",
            Self::Channel => "来源渠道",
            Self::Basis => "判定依据",
            Self::Country => "国家",
            Self::LandingType => "落地页类型",
            Self::LandingPath => "落地页",
            Self::Campaign => "活动名",
            Self::ShopifyType => "Shopify 流量类型",
        }
    }

    pub fn parse(id: &str) -> Result<Self, Error> {
        Self::ALL.into_iter().find(|d| d.id() == id).ok_or_else(|| {
            let all: Vec<_> = Self::ALL.iter().map(|d| d.id()).collect();
            Error::Input(format!("没有“{id}”这个维度，可用：{}", all.join("、")))
        })
    }
}

pub type Key = [u32; Dim::ALL.len()];

/// 一格的计数，单位都是访问次数。
#[derive(Clone, Copy, Debug, Default, PartialEq, Serialize, Deserialize)]
pub struct Counts {
    pub sessions: u64,
    pub bounced: u64,
    /// 到达结账。
    pub checkout: u64,
    /// 完成购买。少数完成购买的访问没有记到达结账，所以完成率不能用它除。
    pub completed: u64,
    /// 到达结账并且完成购买。
    pub checkout_completed: u64,
    /// 上一时期的访问；导出里没有时是 0。
    pub previous_sessions: u64,
}

impl Counts {
    pub fn add(&mut self, o: &Self) {
        self.sessions += o.sessions;
        self.bounced += o.bounced;
        self.checkout += o.checkout;
        self.completed += o.completed;
        self.checkout_completed += o.checkout_completed;
        self.previous_sessions += o.previous_sessions;
    }

    pub fn minus(&self, o: &Self) -> Self {
        Self {
            sessions: self.sessions - o.sessions,
            bounced: self.bounced - o.bounced,
            checkout: self.checkout - o.checkout,
            completed: self.completed - o.completed,
            checkout_completed: self.checkout_completed - o.checkout_completed,
            previous_sessions: self.previous_sessions - o.previous_sessions,
        }
    }
}

/// 导入时每个文件认成了什么。
#[derive(Clone, Debug, PartialEq, Serialize, Deserialize)]
pub struct FileNote {
    pub file: String,
    pub report: String,
    pub rows: u64,
    pub used: bool,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub note: Option<String>,
}

/// 按月的漏斗总数，来自“转化率随时间变化”报表。上一时期的月份也在里面。
#[derive(Clone, Debug, PartialEq, Serialize, Deserialize)]
pub struct MonthTotal {
    pub month: String,
    pub sessions: u64,
    pub checkout: u64,
    pub completed: u64,
    /// 是上一时期的月份。
    pub previous: bool,
}

/// 某份报表自己的一个总数，对账用。
#[derive(Clone, Debug, PartialEq, Serialize, Deserialize)]
pub struct ReportTotal {
    pub report: String,
    /// `sessions`、`purchases`、`gross_payments`、`net_payments`。
    pub metric: String,
    pub value: f64,
}

#[derive(Clone, Debug, Default, Serialize, Deserialize)]
pub struct Batch {
    version: u32,
    pub name: String,
    pub imported_at_ms: i64,
    /// 数据区间，含两头，YYYY-MM-DD。
    pub from: String,
    pub to: String,
    pub files: Vec<FileNote>,
    /// 访问明细里真的有的维度。没有的维度不能按它拆。
    pub dims: Vec<Dim>,
    /// 各维度的取值，下标和 [`Dim::ALL`] 一致。
    pub values: Vec<Vec<String>>,
    pub cells: Vec<(Key, Counts)>,
    pub months: Vec<MonthTotal>,
    pub totals: Vec<ReportTotal>,
    pub core_countries: Vec<String>,
}

impl Batch {
    pub fn new(name: &str, from: String, to: String) -> Result<Self, Error> {
        check_name(name)?;
        Ok(Self {
            version: VERSION,
            name: name.to_owned(),
            imported_at_ms: ip_core::now_ms(),
            from,
            to,
            ..Self::default()
        })
    }

    pub fn has(&self, dim: Dim) -> bool {
        self.dims.contains(&dim)
    }

    pub fn value(&self, dim: Dim, key: &Key) -> &str {
        &self.values[dim as usize][key[dim as usize] as usize]
    }

    /// 写进数据目录。同名的已经有了就拒绝，除非 `replace`。
    pub fn save(&self, dir: &Path, replace: bool) -> Result<PathBuf, Error> {
        std::fs::create_dir_all(dir).map_err(|e| Error::file(dir, e))?;
        let path = file_of(dir, &self.name)?;
        if path.exists() && !replace {
            return Err(Error::Input(format!(
                "已经有批次 {}；换个名字，或加 --replace 覆盖",
                self.name
            )));
        }
        let tmp = dir.join(format!(".{}.{}.tmp", self.name, std::process::id()));
        let write = || -> std::io::Result<()> {
            let mut options = std::fs::OpenOptions::new();
            options.write(true).create(true).truncate(true);
            // 经营数据，只给本用户读。
            #[cfg(unix)]
            std::os::unix::fs::OpenOptionsExt::mode(&mut options, 0o600);
            let mut out = std::io::BufWriter::new(options.open(&tmp)?);
            serde_json::to_writer(&mut out, self)?;
            out.flush()?;
            out.get_ref().sync_all()?;
            std::fs::rename(&tmp, &path)
        };
        write().map_err(|e| {
            let _ = std::fs::remove_file(&tmp);
            Error::file(&path, e)
        })?;
        Ok(path)
    }

    pub fn load(path: &Path) -> Result<Self, Error> {
        let bytes = std::fs::read(path).map_err(|e| Error::file(path, e))?;
        let batch: Self = serde_json::from_slice(&bytes).map_err(|e| Error::file(path, e))?;
        if batch.version != VERSION {
            return Err(Error::file(path, "是旧格式，请重新导入"));
        }
        // 下标越界会让后面的计算崩掉，读进来就查。
        let ok = batch.values.len() == Dim::ALL.len()
            && batch
                .cells
                .iter()
                .all(|(key, _)| key.iter().zip(&batch.values).all(|(i, v)| (*i as usize) < v.len()));
        if !ok {
            return Err(Error::file(path, "内容不完整，请重新导入"));
        }
        Ok(batch)
    }
}

fn check_name(name: &str) -> Result<(), Error> {
    let ok = (1..=64).contains(&name.len())
        && name
            .bytes()
            .all(|b| b.is_ascii_alphanumeric() || matches!(b, b'-' | b'_'));
    ok.then_some(())
        .ok_or_else(|| Error::Input(format!("批次名“{name}”只能用字母、数字、- 和 _，最多 64 个字符")))
}

pub fn file_of(dir: &Path, name: &str) -> Result<PathBuf, Error> {
    check_name(name)?;
    Ok(dir.join(format!("{name}.json")))
}

/// 数据目录里的批次名，按名字排。目录还不存在时是空的。
pub fn list(dir: &Path) -> Vec<String> {
    let mut names: Vec<String> = std::fs::read_dir(dir)
        .into_iter()
        .flatten()
        .flatten()
        .filter_map(|e| e.file_name().to_str()?.strip_suffix(".json").map(str::to_owned))
        .filter(|n| check_name(n).is_ok())
        .collect();
    names.sort();
    names
}

/// 把取值换成下标。
#[derive(Default)]
pub struct Interner {
    index: HashMap<String, u32>,
    pub values: Vec<String>,
}

impl Interner {
    pub fn id(&mut self, value: &str) -> u32 {
        if let Some(&i) = self.index.get(value) {
            return i;
        }
        let i = u32::try_from(self.values.len()).expect("取值不超过 u32");
        self.index.insert(value.to_owned(), i);
        self.values.push(value.to_owned());
        i
    }
}
