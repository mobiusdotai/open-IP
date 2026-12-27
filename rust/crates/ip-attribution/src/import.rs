//! 读 Shopify 后台导出的 CSV（中文后台）。
//!
//! 按列名认报表，不信文件名：同一个文件名里装的可能是另一份报表。认不出的、重复的、
//! 日期区间不一样的文件不用，并在 [`FileNote`] 里写明原因。

use std::collections::HashMap;
use std::path::{Path, PathBuf};
use std::sync::LazyLock;

use regex::Regex;

use crate::Error;
use crate::batch::{Batch, Counts, Dim, FileNote, Interner, Key, MonthTotal, ReportTotal};
use crate::source::{self, Rules};

/// 落地页和活动名访问少于这么多次的并成一项：数字太小没有意义，也避免留下只有一两个人点过的链接。
pub const RARE: u64 = 100;
const RARE_PATH: &str = "（访问不到 100 次的页面）";
const RARE_CAMPAIGN: &str = "（访问不到 100 次的活动）";
/// 活动名是外面来的文字，留这么长。
const MAX_CAMPAIGN_CHARS: usize = 80;

pub struct Options {
    pub name: String,
    pub rules: Rules,
    /// 数据区间。不给时从访问明细的文件名里取。
    pub period: Option<(String, String)>,
}

#[derive(Clone, Copy, Debug, PartialEq)]
enum Report {
    Detail,
    Trend,
    Location,
    Landing,
    Device,
    Payments,
    Summary,
    Cohort,
    Unknown,
}

impl Report {
    const fn label(self) -> &'static str {
        match self {
            Self::Detail => "访问明细",
            Self::Trend => "按月转化",
            Self::Location => "按地点的访问",
            Self::Landing => "按落地页的访问",
            Self::Device => "按设备的访问",
            Self::Payments => "付款",
            Self::Summary => "汇总指标",
            Self::Cohort => "客户首购队列",
            Self::Unknown => "认不出",
        }
    }

    fn of(headers: &Headers) -> Self {
        let has = |names: &[&str]| names.iter().all(|n| headers.get(n).is_some());
        if has(&["访问", "已发起结账", "已完成结账"]) {
            Self::Detail
        } else if has(&["月", "访问", "到达结账页面的访问", "完成结账的访问"]) {
            Self::Trend
        } else if has(&["付款总额", "有交易的订单"]) {
            Self::Payments
        } else if has(&["自首次购买以来的月数"]) {
            Self::Cohort
        } else if has(&["登陆页面路径", "访问"]) {
            Self::Landing
        } else if has(&["访问设备类型", "访问"]) {
            Self::Device
        } else if has(&["访问国家/地区", "访问"]) {
            Self::Location
        } else if has(&["订单", "访问"]) {
            Self::Summary
        } else {
            Self::Unknown
        }
    }

    /// 文件名说自己是什么。
    fn named(file: &str) -> Option<Self> {
        [
            ("失败的付款尝试", Self::Payments),
            ("转化率随时间变化", Self::Trend),
            ("按地点划分的访问", Self::Location),
            ("按登陆页面划分的访问", Self::Landing),
            ("按设备类型统计的访问", Self::Device),
        ]
        .into_iter()
        .find_map(|(word, r)| file.contains(word).then_some(r))
    }
}

struct Headers(HashMap<String, usize>);

impl Headers {
    fn new(record: &csv::StringRecord) -> Self {
        let mut map = HashMap::new();
        for (i, h) in record.iter().enumerate() {
            // 上一时期的列后面还有一列只差一个空格的变化率，取第一个；所以这里不能去掉末尾空格。
            map.entry(h.trim_start_matches('\u{feff}').to_owned()).or_insert(i);
        }
        Self(map)
    }

    fn get(&self, name: &str) -> Option<usize> {
        self.0.get(name).copied()
    }
}

struct File {
    path: PathBuf,
    name: String,
    report: Report,
    period: Option<(String, String)>,
}

/// 导入若干个文件或目录（目录只看这一层的 `.csv`）。
pub fn import(paths: &[PathBuf], options: &Options) -> Result<Batch, Error> {
    let mut files = Vec::new();
    for path in csv_files(paths)? {
        let mut reader = open(&path)?;
        let headers = Headers::new(reader.headers().map_err(|e| Error::file(&path, e))?);
        let name = path.file_name().unwrap_or_default().to_string_lossy().into_owned();
        files.push(File {
            report: Report::of(&headers),
            period: period_in(&name),
            name,
            path,
        });
    }
    let details: Vec<&File> = files.iter().filter(|f| f.report == Report::Detail).collect();
    let detail = match details[..] {
        [one] => one,
        [] => {
            return Err(Error::Input(
                "没有找到访问明细：要有“访问”“已发起结账”“已完成结账”三列的报表".into(),
            ));
        }
        _ => {
            let names: Vec<_> = details.iter().map(|f| f.name.as_str()).collect();
            return Err(Error::Input(format!(
                "有 {} 份访问明细，加起来会重复计算，请只留一份：{}",
                names.len(),
                names.join("、")
            )));
        }
    };
    let (from, to) = options
        .period
        .clone()
        .or_else(|| detail.period.clone())
        .ok_or_else(|| Error::Input("访问明细的文件名里没有日期区间，请用 --from、--to 写明".into()))?;
    check_period(&from, &to)?;

    let mut batch = Batch::new(&options.name, from, to)?;
    batch.core_countries = options.rules.core_countries.clone();
    let mut seen: Vec<Report> = Vec::new();
    for file in &files {
        let mut note = Report::named(&file.name)
            .filter(|named| *named != file.report)
            .map(|named| format!("文件名像“{}”，按列名认出来是“{}”", named.label(), file.report.label()));
        let mut used = false;
        let mut rows = 0;
        let other_period = options.period.is_none()
            && file
                .period
                .as_ref()
                .is_some_and(|p| *p != (batch.from.clone(), batch.to.clone()));
        let skip = if matches!(file.report, Report::Cohort | Report::Unknown) {
            Some("归因用不到，没有读")
        } else if other_period {
            Some("日期区间和访问明细不一样，没有用")
        } else if seen.contains(&file.report) {
            Some("同一种报表已经读过一份，没有用")
        } else {
            None
        };
        if let Some(why) = skip {
            note = Some(note.map_or_else(|| why.to_owned(), |n| format!("{n}；{why}")));
        } else {
            seen.push(file.report);
            used = true;
            rows = if file.report == Report::Detail {
                read_detail(file, &options.rules, &mut batch)?
            } else {
                read_totals(file, &mut batch)?
            };
        }
        batch.files.push(FileNote {
            file: file.name.clone(),
            report: file.report.label().to_owned(),
            rows,
            used,
            note,
        });
    }
    Ok(batch)
}

fn csv_files(paths: &[PathBuf]) -> Result<Vec<PathBuf>, Error> {
    let is_csv = |p: &Path| p.extension().is_some_and(|e| e.eq_ignore_ascii_case("csv"));
    let mut out = Vec::new();
    for path in paths {
        if path.is_dir() {
            let entries = std::fs::read_dir(path).map_err(|e| Error::file(path, e))?;
            out.extend(entries.flatten().map(|e| e.path()).filter(|p| p.is_file() && is_csv(p)));
        } else {
            out.push(path.clone());
        }
    }
    out.sort();
    out.dedup();
    if out.is_empty() {
        return Err(Error::Input("没有找到 CSV 文件".into()));
    }
    Ok(out)
}

fn open(path: &Path) -> Result<csv::Reader<std::fs::File>, Error> {
    csv::ReaderBuilder::new()
        .buffer_capacity(1 << 20)
        .from_path(path)
        .map_err(|e| Error::file(path, e))
}

static PERIOD: LazyLock<Regex> =
    LazyLock::new(|| Regex::new(r"(\d{4}-\d{2}-\d{2}) - (\d{4}-\d{2}-\d{2})").expect("正则写对了"));

fn period_in(name: &str) -> Option<(String, String)> {
    PERIOD.captures(name).map(|c| (c[1].to_owned(), c[2].to_owned()))
}

fn check_period(from: &str, to: &str) -> Result<(), Error> {
    static DAY: LazyLock<Regex> =
        LazyLock::new(|| Regex::new(r"^\d{4}-(0[1-9]|1[0-2])-(0[1-9]|[12]\d|3[01])$").expect("正则写对了"));
    if DAY.is_match(from) && DAY.is_match(to) && from <= to {
        Ok(())
    } else {
        Err(Error::Input(format!(
            "日期区间 {from} 到 {to} 不对，要写成 YYYY-MM-DD，起在止前"
        )))
    }
}

/// 一行里按列取值，出错时说清是哪个文件哪一行。
struct Row<'a> {
    file: &'a Path,
    line: u64,
    record: &'a csv::StringRecord,
}

impl Row<'_> {
    fn text(&self, col: Option<usize>) -> &str {
        col.and_then(|c| self.record.get(c)).unwrap_or_default().trim()
    }

    fn number(&self, col: Option<usize>) -> Result<f64, Error> {
        let raw = self.text(col).replace(',', "");
        if raw.is_empty() {
            return Ok(0.0);
        }
        raw.parse::<f64>()
            .ok()
            .filter(|v| v.is_finite())
            .ok_or_else(|| Error::file(self.file, format!("第 {} 行的“{raw}”不是数字", self.line)))
    }

    fn count(&self, col: Option<usize>) -> Result<u64, Error> {
        let v = self.number(col)?;
        if v < 0.0 || v.fract() != 0.0 || v > 1e15 {
            return Err(Error::file(self.file, format!("第 {} 行的 {v} 不是次数", self.line)));
        }
        Ok(v as u64)
    }

    fn flag(&self, col: Option<usize>) -> bool {
        matches!(self.text(col), "true" | "TRUE" | "True" | "是")
    }

    /// `2026-06-01` 或 `2026-06` 取到月。
    fn month(&self, col: Option<usize>) -> Result<String, Error> {
        let raw = self.text(col);
        static MONTH: LazyLock<Regex> =
            LazyLock::new(|| Regex::new(r"^\d{4}-(0[1-9]|1[0-2])(-\d{2})?$").expect("正则写对了"));
        if MONTH.is_match(raw) {
            Ok(raw[..7].to_owned())
        } else {
            Err(Error::file(self.file, format!("第 {} 行的“{raw}”不是月份", self.line)))
        }
    }
}

fn each_row(path: &Path, mut f: impl FnMut(&Headers, &Row) -> Result<(), Error>) -> Result<u64, Error> {
    let mut reader = open(path)?;
    let headers = Headers::new(reader.headers().map_err(|e| Error::file(path, e))?);
    let mut record = csv::StringRecord::new();
    let mut rows = 0;
    while reader.read_record(&mut record).map_err(|e| Error::file(path, e))? {
        rows += 1;
        f(
            &headers,
            &Row {
                file: path,
                line: record.position().map_or(0, csv::Position::line),
                record: &record,
            },
        )?;
    }
    Ok(rows)
}

const PREVIOUS: &str = "Sessions (previous_period)";

fn read_detail(file: &File, rules: &Rules, batch: &mut Batch) -> Result<u64, Error> {
    let mut names: [Interner; Dim::ALL.len()] = Default::default();
    let mut cells: HashMap<Key, Counts> = HashMap::new();
    let mut dims = Vec::new();
    let rows = each_row(&file.path, |h, row| {
        let (url, domain, referrer) = (h.get("登陆页面 URL"), h.get("引荐域名"), h.get("引荐来源名称"));
        let (month, country) = (h.get("月"), h.get("访问国家/地区"));
        let shopify_type = h.get("流量类型");
        if dims.is_empty() {
            let present = [
                (Dim::Month, month),
                (Dim::Channel, url),
                (Dim::Basis, url),
                (Dim::Country, country),
                (Dim::LandingType, url),
                (Dim::LandingPath, url),
                (Dim::Campaign, url),
                (Dim::ShopifyType, shopify_type),
            ];
            dims = present.into_iter().filter_map(|(d, col)| col.map(|_| d)).collect();
        }
        let sessions = row.count(h.get("访问"))?;
        let previous_sessions = row.count(h.get(PREVIOUS))?;
        if sessions == 0 && previous_sessions == 0 {
            return Ok(());
        }
        let on = |yes: bool| if yes { sessions } else { 0 };
        let (checkout, completed) = (row.flag(h.get("已发起结账")), row.flag(h.get("已完成结账")));
        let counts = Counts {
            sessions,
            bounced: on(row.flag(h.get("访问已跳出"))),
            checkout: on(checkout),
            completed: on(completed),
            checkout_completed: on(checkout && completed),
            previous_sessions,
        };
        let mut key = Key::default();
        let mut set = |dim: Dim, value: &str| key[dim as usize] = names[dim as usize].id(value);
        set(
            Dim::Month,
            &if month.is_some() {
                row.month(month)?
            } else {
                String::new()
            },
        );
        set(Dim::Country, or_blank(row.text(country), "（没有国家）"));
        set(Dim::ShopifyType, or_blank(row.text(shopify_type), "（空）"));
        if url.is_some() {
            let landing = source::parse_landing(row.text(url));
            let from = match row.text(domain) {
                "" => row.text(referrer),
                d => d,
            };
            let (channel, basis) = source::classify(rules, &landing, from);
            set(Dim::Channel, channel);
            set(Dim::Basis, basis.label());
            set(Dim::LandingType, landing.kind);
            set(Dim::LandingPath, &landing.path);
            set(Dim::Campaign, &clean_campaign(&landing.campaign));
        } else {
            for dim in [
                Dim::Channel,
                Dim::Basis,
                Dim::LandingType,
                Dim::LandingPath,
                Dim::Campaign,
            ] {
                set(dim, "");
            }
        }
        cells.entry(key).or_default().add(&counts);
        Ok(())
    })?;
    if rows == 0 {
        return Err(Error::file(&file.path, "没有数据行"));
    }

    let mut values: Vec<Vec<String>> = names.into_iter().map(|n| n.values).collect();
    merge_rare(&mut cells, &mut values, Dim::LandingPath, RARE_PATH);
    merge_rare(&mut cells, &mut values, Dim::Campaign, RARE_CAMPAIGN);
    let mut cells: Vec<_> = cells.into_iter().collect();
    cells.sort_unstable_by_key(|(k, _)| *k);

    let (mut sessions, mut completed) = (0, 0);
    for (_, c) in &cells {
        sessions += c.sessions;
        completed += c.completed;
    }
    let total = |metric: &str, value: u64| ReportTotal {
        report: Report::Detail.label().into(),
        metric: metric.into(),
        value: value as f64,
    };
    batch.totals.push(total("sessions", sessions));
    batch.totals.push(total("purchases", completed));
    batch.dims = dims;
    batch.values = values;
    batch.cells = cells;
    Ok(rows)
}

fn or_blank<'a>(value: &'a str, blank: &'a str) -> &'a str {
    if value.is_empty() { blank } else { value }
}

/// 活动名里可能混进邮箱或整段网址，这种不留；控制字符去掉，太长的截断。
fn clean_campaign(raw: &str) -> String {
    if raw.is_empty() {
        return "（没有活动名）".into();
    }
    if raw.contains('@') || raw.contains("://") {
        return "（活动名里有邮箱或网址，没有保留）".into();
    }
    raw.chars()
        .map(|c| if c.is_control() { ' ' } else { c })
        .take(MAX_CAMPAIGN_CHARS)
        .collect()
}

/// 把访问太少的取值并成一项，没人用的名字从表里去掉。
fn merge_rare(cells: &mut HashMap<Key, Counts>, values: &mut [Vec<String>], dim: Dim, label: &str) {
    let d = dim as usize;
    let mut sessions = vec![0u64; values[d].len()];
    for (key, c) in cells.iter() {
        sessions[key[d] as usize] += c.sessions;
    }
    let mut names = Interner::default();
    let map: Vec<u32> = values[d]
        .iter()
        .zip(&sessions)
        .map(|(name, &n)| {
            names.id(if n < RARE && !name.starts_with('（') && !name.is_empty() {
                label
            } else {
                name
            })
        })
        .collect();
    let mut merged: HashMap<Key, Counts> = HashMap::with_capacity(cells.len());
    for (mut key, c) in cells.drain() {
        key[d] = map[key[d] as usize];
        merged.entry(key).or_default().add(&c);
    }
    *cells = merged;
    values[d] = names.values;
}

fn read_totals(file: &File, batch: &mut Batch) -> Result<u64, Error> {
    let mut sums = [
        ("sessions", 0.0),
        ("purchases", 0.0),
        ("gross_payments", 0.0),
        ("net_payments", 0.0),
    ];
    let mut present = [false; 4];
    let rows = each_row(&file.path, |h, row| {
        let columns = match file.report {
            Report::Trend => [h.get("访问"), h.get("完成结账的访问"), None, None],
            Report::Payments => [None, h.get("有交易的订单"), h.get("付款总额"), h.get("付款净额")],
            Report::Summary => [h.get("访问"), h.get("订单"), None, None],
            _ => [h.get("访问"), None, None, None],
        };
        for (i, col) in columns.into_iter().enumerate() {
            present[i] |= col.is_some();
            sums[i].1 += row.number(col)?;
        }
        if file.report == Report::Trend {
            let month = |month, s, k, p, previous| -> Result<MonthTotal, Error> {
                Ok(MonthTotal {
                    month,
                    sessions: row.count(s)?,
                    checkout: row.count(k)?,
                    completed: row.count(p)?,
                    previous,
                })
            };
            let current = month(
                row.month(h.get("月"))?,
                h.get("访问"),
                h.get("到达结账页面的访问"),
                h.get("完成结账的访问"),
                false,
            )?;
            batch.months.push(current);
            let before = h.get("Month (previous_period)");
            if !row.text(before).is_empty() {
                let previous = month(
                    row.month(before)?,
                    h.get(PREVIOUS),
                    h.get("Sessions that reached checkout (previous_period)"),
                    h.get("Sessions that completed checkout (previous_period)"),
                    true,
                )?;
                batch.months.push(previous);
            }
        }
        Ok(())
    })?;
    for ((metric, value), present) in sums.into_iter().zip(present) {
        if present {
            batch.totals.push(ReportTotal {
                report: file.report.label().into(),
                metric: metric.into(),
                value,
            });
        }
    }
    batch.months.sort_by(|a, b| a.month.cmp(&b.month));
    Ok(rows)
}
