//! 漏斗、两个时期的变化拆解、诊断清单和对账。
//!
//! 结果直接给模型读，所以每份都带批次、数据区间、口径和编号；比率写成百分数，保留两位小数。
//! 样本不到 [`MIN_SAMPLE`] 的人群只列数，不下结论。

use std::collections::HashMap;

use serde::{Deserialize, Serialize};
use serde_json::{Value, json};

use crate::Error;
use crate::batch::{Batch, Counts, Dim, MonthTotal};
use crate::source::{self, Basis};

/// 分母（到达结账或访问）不到这么多，就不对比率下结论。
pub const MIN_SAMPLE: u64 = 100;
/// 一次最多给多少个人群。
const MAX_ROWS: usize = 50;
const DEFAULT_ROWS: usize = 15;

const SEEN: &str = "数据里看到的";
const BY_RULE: &str = "按规则归因的";

/// 看哪个比率。
#[derive(Clone, Copy, Debug, Default, PartialEq, Serialize, Deserialize)]
#[serde(rename_all = "snake_case")]
pub enum Metric {
    /// 结账完成率：到达结账并且完成购买 ÷ 到达结账。
    #[default]
    CheckoutCompletion,
    /// 转化率：完成购买 ÷ 访问。
    Conversion,
}

impl Metric {
    const fn label(self) -> &'static str {
        match self {
            Self::CheckoutCompletion => "结账完成率（到达结账并完成购买的访问 ÷ 到达结账的访问）",
            Self::Conversion => "转化率（完成购买的访问 ÷ 访问）",
        }
    }

    const fn denominator(self) -> &'static str {
        match self {
            Self::CheckoutCompletion => "到达结账的访问",
            Self::Conversion => "访问",
        }
    }

    const fn parts(self, c: &Counts) -> (u64, u64) {
        match self {
            Self::CheckoutCompletion => (c.checkout_completed, c.checkout),
            Self::Conversion => (c.completed, c.sessions),
        }
    }

    fn rate(self, c: &Counts) -> Option<f64> {
        let (n, d) = self.parts(c);
        (d > 0).then_some(n as f64 / d as f64)
    }
}

/// 只看哪些访问。都不写就是全部。
#[derive(Clone, Debug, Default, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Filter {
    /// 维度 → 只要这个值。
    #[serde(default)]
    pub only: HashMap<String, String>,
    /// 维度 → 不要这个值。
    #[serde(default)]
    pub exclude: HashMap<String, String>,
    /// 只看核心市场。
    #[serde(default)]
    pub core_only: bool,
}

impl Filter {
    fn select<'a>(&self, batch: &'a Batch) -> Result<impl Iterator<Item = &'a (crate::batch::Key, Counts)>, Error> {
        let resolve = |wanted: &HashMap<String, String>| -> Result<Vec<(usize, u32)>, Error> {
            wanted
                .iter()
                .map(|(dim, value)| {
                    let dim = Dim::parse(dim)?;
                    need(batch, dim)?;
                    Ok((dim as usize, find_value(batch, dim, value)?))
                })
                .collect()
        };
        let (only, exclude) = (resolve(&self.only)?, resolve(&self.exclude)?);
        let core: Option<Vec<bool>> = if self.core_only {
            need(batch, Dim::Country)?;
            if batch.core_countries.is_empty() {
                return Err(Error::Input(
                    "还没定核心市场（来源对照表的 core_countries 是空的）".into(),
                ));
            }
            let set = source::core_set(&batch.core_countries);
            Some(
                batch.values[Dim::Country as usize]
                    .iter()
                    .map(|c| set.contains(&c.to_lowercase()))
                    .collect(),
            )
        } else {
            None
        };
        Ok(batch.cells.iter().filter(move |(key, _)| {
            only.iter().all(|&(d, v)| key[d] == v)
                && exclude.iter().all(|&(d, v)| key[d] != v)
                && core.as_ref().is_none_or(|c| c[key[Dim::Country as usize] as usize])
        }))
    }
}

fn need(batch: &Batch, dim: Dim) -> Result<(), Error> {
    if batch.has(dim) {
        return Ok(());
    }
    let have: Vec<_> = batch.dims.iter().map(|d| d.id()).collect();
    Err(Error::Input(format!(
        "未取得：批次 {} 的访问明细里没有{}，不能按它看。现有维度：{}",
        batch.name,
        dim.label(),
        have.join("、")
    )))
}

fn find_value(batch: &Batch, dim: Dim, wanted: &str) -> Result<u32, Error> {
    let values = &batch.values[dim as usize];
    let lower = wanted.trim().to_lowercase();
    if let Some(i) = values.iter().position(|v| v.to_lowercase() == lower) {
        return Ok(i as u32);
    }
    let mut groups = group(batch.cells.iter(), dim);
    groups.sort_by_key(|(i, c)| (std::cmp::Reverse(c.sessions), *i));
    let top: Vec<_> = groups
        .iter()
        .take(10)
        .map(|(i, _)| values[*i as usize].as_str())
        .collect();
    Err(Error::Input(format!(
        "{}里没有“{wanted}”。访问最多的有：{}",
        dim.label(),
        top.join("、")
    )))
}

fn sum<'a>(cells: impl Iterator<Item = &'a (crate::batch::Key, Counts)>) -> Counts {
    let mut total = Counts::default();
    for (_, c) in cells {
        total.add(c);
    }
    total
}

fn group<'a>(cells: impl Iterator<Item = &'a (crate::batch::Key, Counts)>, dim: Dim) -> Vec<(u32, Counts)> {
    let mut map: HashMap<u32, Counts> = HashMap::new();
    for (key, c) in cells {
        map.entry(key[dim as usize]).or_default().add(c);
    }
    let mut out: Vec<_> = map.into_iter().collect();
    out.sort_by_key(|(i, _)| *i);
    out
}

fn round2(v: f64) -> f64 {
    // 加 0 把 -0.0 变成 0.0。
    (v * 100.0).round() / 100.0 + 0.0
}

fn pct(part: u64, whole: u64) -> Option<f64> {
    (whole > 0).then(|| round2(part as f64 / whole as f64 * 100.0))
}

fn counts_json(c: &Counts) -> Value {
    json!({
        "访问": c.sessions,
        "到达结账": c.checkout,
        "完成购买": c.completed,
        "到达结账并完成购买": c.checkout_completed,
        "转化率%": pct(c.completed, c.sessions),
        "结账完成率%": pct(c.checkout_completed, c.checkout),
        "跳出率%": pct(c.bounced, c.sessions),
    })
}

/// 每份结果的头：编号、批次、数据区间。
/// 用到了来源渠道或判定依据的结果，来源是按对照表判的，等级是“按规则归因的”；其余是报表里直接有的。
fn evidence(by: Option<Dim>, filter: &Filter) -> &'static str {
    let ruled = |d: Dim| matches!(d, Dim::Channel | Dim::Basis);
    let mut filtered = filter.only.keys().chain(filter.exclude.keys());
    if by.is_some_and(ruled) || filtered.any(|d| Dim::parse(d).is_ok_and(ruled)) {
        BY_RULE
    } else {
        SEEN
    }
}

fn head(batch: &Batch, id: &str) -> Value {
    json!({
        "编号": format!("{}/{id}", batch.name),
        "批次": batch.name,
        "数据区间": format!("{} 至 {}", batch.from, batch.to),
        "数据截止": batch.to,
        "单位": "访问次数，不是人数，也不是订单数",
    })
}

fn merge(mut a: Value, b: Value) -> Value {
    if let (Value::Object(a), Value::Object(b)) = (&mut a, b) {
        a.extend(b);
    }
    a
}

/// 某个人群的漏斗，可以再按一个维度分开列。
pub fn funnel(batch: &Batch, filter: &Filter, by: Option<Dim>, limit: Option<usize>) -> Result<Value, Error> {
    if let Some(dim) = by {
        need(batch, dim)?;
    }
    let total = sum(filter.select(batch)?);
    let all = sum(batch.cells.iter());
    let mut out = merge(
        head(batch, "funnel"),
        json!({
            "筛选": filter_text(filter),
            "证据等级": evidence(by, filter),
            "合计": counts_json(&total),
            "占全部访问%": pct(total.sessions, all.sessions),
            "占全部完成购买%": pct(total.completed, all.completed),
        }),
    );
    if all.previous_sessions > 0 {
        out["上一时期访问"] = json!(total.previous_sessions);
    }
    if let Some(dim) = by {
        let mut groups = group(filter.select(batch)?, dim);
        groups.sort_by_key(|(i, c)| (std::cmp::Reverse(c.sessions), *i));
        let shown = limit.unwrap_or(DEFAULT_ROWS).clamp(1, MAX_ROWS);
        let rows: Vec<Value> = groups
            .iter()
            .take(shown)
            .map(|(i, c)| {
                let mut row = merge(
                    json!({ dim.label(): batch.values[dim as usize][*i as usize] }),
                    counts_json(c),
                );
                row["占访问%"] = json!(pct(c.sessions, total.sessions));
                row["占完成购买%"] = json!(pct(c.completed, total.completed));
                if all.previous_sessions > 0 {
                    row["上一时期访问"] = json!(c.previous_sessions);
                }
                if c.checkout < MIN_SAMPLE {
                    row["提醒"] = json!(format!("到达结账不到 {MIN_SAMPLE} 次，结账完成率不能下结论"));
                }
                row
            })
            .collect();
        out["分组"] = json!(rows);
        if groups.len() > shown {
            out["没列出的分组数"] = json!(groups.len() - shown);
        }
    }
    Ok(out)
}

fn filter_text(filter: &Filter) -> String {
    let mut parts: Vec<String> = Vec::new();
    for (map, word) in [(&filter.only, "只看"), (&filter.exclude, "不含")] {
        for (dim, value) in map {
            let label = Dim::parse(dim).map_or(dim.as_str(), |d| d.label());
            parts.push(format!("{word}{label}＝{value}"));
        }
    }
    parts.sort();
    if filter.core_only {
        parts.push("只看核心市场".into());
    }
    if parts.is_empty() {
        "全部访问".into()
    } else {
        parts.join("，")
    }
}

/// 一个人群对总变化的影响，单位是比率（不是百分点）。
#[derive(Debug, Clone, PartialEq)]
pub struct Effect {
    /// 结构影响：占比变了。
    pub mix: f64,
    /// 表现影响：自己的比率变了。
    pub performance: f64,
}

/// 一个人群在一个时期的（分子，分母）。
pub type Part = (u64, u64);

/// 把 `Σ w1·r1 − Σ w0·r0` 拆成结构和表现两部分，两部分相加正好等于总变化。
///
/// 占比用分母的占比，两期取平均，所以换个方向比只变符号。只在一期出现的人群没有另一期的比率，
/// 全部算结构影响。`pairs` 是每个人群前后两期的数。
pub fn decompose(pairs: &[(Part, Part)]) -> Option<Vec<Effect>> {
    let totals = pairs.iter().fold([0u64; 4], |t, ((n0, d0), (n1, d1))| {
        [t[0] + n0, t[1] + d0, t[2] + n1, t[3] + d1]
    });
    if totals[1] == 0 || totals[3] == 0 {
        return None;
    }
    let ratio = |n: u64, d: u64| n as f64 / d as f64;
    let average = f64::midpoint(ratio(totals[0], totals[1]), ratio(totals[2], totals[3]));
    Some(
        pairs
            .iter()
            .map(|&((n0, d0), (n1, d1))| {
                let (w0, w1) = (ratio(d0, totals[1]), ratio(d1, totals[3]));
                let (r0, r1) = match (d0, d1) {
                    (0, 0) => (average, average),
                    (0, _) => (ratio(n1, d1), ratio(n1, d1)),
                    (_, 0) => (ratio(n0, d0), ratio(n0, d0)),
                    _ => (ratio(n0, d0), ratio(n1, d1)),
                };
                Effect {
                    mix: (w1 - w0) * (f64::midpoint(r0, r1) - average),
                    performance: f64::midpoint(w0, w1) * (r1 - r0),
                }
            })
            .collect(),
    )
}

/// 比较两个月。明细按月拆开了就能说清是哪个人群带来的；没拆开只能给总数，并写明缺什么。
pub fn compare(
    batch: &Batch,
    from: &str,
    to: &str,
    metric: Metric,
    by: Option<Dim>,
    filter: &Filter,
) -> Result<Value, Error> {
    if from == to {
        return Err(Error::Input("两个时期是同一个月".into()));
    }
    let out = merge(
        head(batch, &format!("compare/{from}/{to}")),
        json!({ "从": from, "到": to, "指标": metric.label(), "筛选": filter_text(filter) }),
    );
    if !batch.has(Dim::Month) {
        return compare_totals(batch, out, from, to, metric, filter);
    }
    let dim = match by {
        Some(Dim::Month) => return Err(Error::Input("已经在按月比较，by 要写别的维度".into())),
        Some(dim) => {
            need(batch, dim)?;
            dim
        }
        None if batch.has(Dim::Channel) => Dim::Channel,
        None if batch.has(Dim::Country) => Dim::Country,
        None => return Err(Error::Input("未取得：访问明细里没有来源也没有国家，拆不开".into())),
    };
    let month = |m: &str| find_value(batch, Dim::Month, m);
    let (m0, m1) = (month(from)?, month(to)?);
    let mut groups: HashMap<u32, (Counts, Counts)> = HashMap::new();
    for (key, c) in filter.select(batch)? {
        let slot = groups.entry(key[dim as usize]).or_default();
        if key[Dim::Month as usize] == m0 {
            slot.0.add(c);
        } else if key[Dim::Month as usize] == m1 {
            slot.1.add(c);
        }
    }
    let mut groups: Vec<_> = groups.into_iter().collect();
    groups.sort_by_key(|(i, _)| *i);
    let (mut a, mut b) = (Counts::default(), Counts::default());
    for (_, (x, y)) in &groups {
        a.add(x);
        b.add(y);
    }
    let pairs: Vec<_> = groups
        .iter()
        .map(|(_, (x, y))| (metric.parts(x), metric.parts(y)))
        .collect();
    let Some(effects) = decompose(&pairs) else {
        return Err(Error::Input(format!(
            "有一个月没有{}，算不出比率",
            metric.denominator()
        )));
    };
    let change = metric.rate(&b).unwrap_or_default() - metric.rate(&a).unwrap_or_default();
    let mix: f64 = effects.iter().map(|e| e.mix).sum();
    let performance: f64 = effects.iter().map(|e| e.performance).sum();
    // 对不上说明算法写错了，宁可不给结果。
    if (mix + performance - change).abs() > 1e-9 {
        return Err(Error::Input(
            "内部错误：各人群的影响加起来不等于总变化，结果作废".into(),
        ));
    }
    let mut order: Vec<usize> = (0..groups.len()).collect();
    let size = |i: &usize| (effects[*i].mix + effects[*i].performance).abs();
    order.sort_by(|x, y| size(y).total_cmp(&size(x)).then(x.cmp(y)));
    let points = |v: f64| round2(v * 100.0);
    let rows: Vec<Value> = order
        .iter()
        .take(DEFAULT_ROWS)
        .map(|&i| {
            let (id, (x, y)) = &groups[i];
            let ((n0, d0), (n1, d1)) = pairs[i];
            let mut row = json!({
                dim.label(): batch.values[dim as usize][*id as usize],
                "占比%（前）": pct(d0, metric.parts(&a).1),
                "占比%（后）": pct(d1, metric.parts(&b).1),
                "比率%（前）": pct(n0, d0),
                "比率%（后）": pct(n1, d1),
                "结构影响（百分点）": points(effects[i].mix),
                "表现影响（百分点）": points(effects[i].performance),
                "访问（前）": x.sessions,
                "访问（后）": y.sessions,
            });
            // 只在一期出现的不算样本太少：它的影响来自占比，不靠比率。
            if (d0 > 0 && d0 < MIN_SAMPLE) || (d1 > 0 && d1 < MIN_SAMPLE) {
                row["提醒"] = json!(format!(
                    "{}不到 {MIN_SAMPLE} 次，表现影响不能下结论",
                    metric.denominator()
                ));
            }
            row
        })
        .collect();
    let mut out = merge(
        out,
        json!({
            "证据等级": evidence(Some(dim), filter),
            "拆解维度": dim.label(),
            "占比的分母": metric.denominator(),
            "前": counts_json(&a),
            "后": counts_json(&b),
            "总变化（百分点）": points(change),
            "其中结构影响（百分点）": points(mix),
            "其中表现影响（百分点）": points(performance),
            "按影响大小排的人群": rows,
            "怎么读": "结构影响是这个人群占比变了带来的，表现影响是它自己的比率变了带来的，全部人群相加等于总变化。这是算术拆解，不证明因果。",
        }),
    );
    if !batch.has(Dim::Channel) {
        out["还缺"] = json!(["来源数据未取得：这个批次没有落地链接，不能说变化是哪个来源带来的，原因待验证"]);
    }
    Ok(out)
}

/// 明细没按月拆：用按月转化报表给总数。
fn compare_totals(
    batch: &Batch,
    out: Value,
    from: &str,
    to: &str,
    metric: Metric,
    filter: &Filter,
) -> Result<Value, Error> {
    if !filter.only.is_empty() || !filter.exclude.is_empty() || filter.core_only {
        return Err(Error::Input(
            "未取得：访问明细没有按月拆开，不能只比较一部分访问".into(),
        ));
    }
    let find = |m: &str| {
        batch.months.iter().find(|t| t.month == m).ok_or_else(|| {
            let have: Vec<_> = batch.months.iter().map(|t| t.month.as_str()).collect();
            Error::Input(if have.is_empty() {
                "未取得：没有按月的数据".into()
            } else {
                format!("没有 {m} 的数据，有的月份：{}", have.join("、"))
            })
        })
    };
    let (a, b) = (find(from)?, find(to)?);
    // 按月报表只有“完成结账的访问”，没有“到达结账并完成”的交集，所以这里的完成率口径不一样，写明。
    let rate = |t: &MonthTotal| match metric {
        Metric::CheckoutCompletion => pct(t.completed, t.checkout),
        Metric::Conversion => pct(t.completed, t.sessions),
    };
    let row = |t: &MonthTotal| json!({ "访问": t.sessions, "到达结账": t.checkout, "完成购买": t.completed, "比率%": rate(t) });
    let growth = |x: u64, y: u64| (x > 0).then(|| round2((y as f64 / x as f64 - 1.0) * 100.0));
    let mut out = merge(
        out,
        json!({
            "证据等级": SEEN,
            "前": row(a),
            "后": row(b),
            "访问增幅%": growth(a.sessions, b.sessions),
            "完成购买增幅%": growth(a.completed, b.completed),
            "总变化（百分点）": rate(a).zip(rate(b)).map(|(x, y)| round2(y - x)),
            "还缺": ["按月拆开的访问明细未取得：只能说总数变了多少，不能说是哪个来源或国家带来的，原因待验证"],
        }),
    );
    if metric == Metric::CheckoutCompletion {
        out["指标"] = json!("结账完成率（完成购买的访问 ÷ 到达结账的访问；按月报表没有两者的交集，比明细算的略高）");
    }
    Ok(out)
}

/// 去掉一个人群后比率变多少：正数表示它在拉低总体。
fn drag(metric: Metric, total: &Counts, part: &Counts) -> Option<f64> {
    Some(metric.rate(&total.minus(part))? - metric.rate(total)?)
}

/// 拉低总体的一个人群。
struct Drag {
    dim: Dim,
    value: u32,
    metric: Metric,
    part: Counts,
    /// 去掉它以后比率高多少。
    points: f64,
    /// `points` 占总体比率的多少，排序用。
    weight: f64,
    /// 其实是同一批访问的国家、落地页类型。
    same_cause: Vec<String>,
}

/// 拉低超过总体的一成才算：完成率 23% 里的 2.3 个百分点，转化率 0.5% 里的 0.05。
const DRAG_SHARE: f64 = 0.1;

/// 找拉低总体的人群。先看来源；国家和落地页如果去掉拉低最多的那个来源以后就不明显了，
/// 说明是同一批访问，并进那个来源，免得把一个原因说成三个。
fn drags(batch: &Batch, all: &Counts) -> Vec<Drag> {
    let share = |metric: Metric, total: &Counts, part: &Counts| {
        let (rate, points) = (metric.rate(total)?, drag(metric, total, part)?);
        (metric.parts(part).1 >= MIN_SAMPLE && points > rate * DRAG_SHARE).then_some((points, points / rate))
    };
    let mut out: Vec<Drag> = Vec::new();
    for metric in [Metric::CheckoutCompletion, Metric::Conversion] {
        let mut lead: Option<usize> = None;
        for dim in [Dim::Channel, Dim::Country, Dim::LandingType] {
            if !batch.has(dim) {
                continue;
            }
            let mut found: Vec<Drag> = group(batch.cells.iter(), dim)
                .into_iter()
                .filter_map(|(value, part)| {
                    let (points, weight) = share(metric, all, &part)?;
                    Some(Drag {
                        dim,
                        value,
                        metric,
                        part,
                        points,
                        weight,
                        same_cause: Vec::new(),
                    })
                })
                .collect();
            found.sort_by(|a, b| b.weight.total_cmp(&a.weight).then(a.value.cmp(&b.value)));
            if let Some(i) = lead {
                let source = out[i].value;
                let rest: Vec<_> = batch
                    .cells
                    .iter()
                    .filter(|(key, _)| key[Dim::Channel as usize] != source)
                    .collect();
                let rest_total = sum(rest.iter().copied());
                let rest_parts: HashMap<u32, Counts> = group(rest.iter().copied(), dim).into_iter().collect();
                found.retain(|d| {
                    let still = rest_parts
                        .get(&d.value)
                        .is_some_and(|part| share(metric, &rest_total, part).is_some());
                    if !still {
                        let name = &batch.values[dim as usize][d.value as usize];
                        out[i].same_cause.push(format!("{}：{name}", dim.label()));
                    }
                    still
                });
            }
            let first = out.len();
            out.extend(found.into_iter().take(4));
            if dim == Dim::Channel && out.len() > first {
                lead = Some(first);
            }
        }
    }
    out
}

/// 诊断清单，影响大的在前。
pub fn diagnose(batch: &Batch) -> Value {
    let all = sum(batch.cells.iter());
    // （排序用的权重，内容）
    let mut items: Vec<(f64, Value)> = Vec::new();
    let mut push = |weight: f64, id: String, kind: &str, item: Value| {
        items.push((
            weight,
            merge(json!({ "编号": format!("{}/{id}", batch.name), "类型": kind }), item),
        ));
    };

    let drags = drags(batch, &all);
    for d in &drags {
        let name = &batch.values[d.dim as usize][d.value as usize];
        let short = match d.metric {
            Metric::CheckoutCompletion => "结账完成率",
            Metric::Conversion => "转化率",
        };
        let mut item = json!({
            "结论": format!("{}“{name}”把总体{short}拉低了 {} 个百分点", d.dim.label(), round2(d.points * 100.0)),
            "证据等级": evidence(Some(d.dim), &Filter::default()),
            "数字": {
                "口径": d.metric.label(),
                "总体%": d.metric.rate(&all).map(|r| round2(r * 100.0)),
                "去掉它以后%": d.metric.rate(&all.minus(&d.part)).map(|r| round2(r * 100.0)),
                "它自己": counts_json(&d.part),
                "占访问%": pct(d.part.sessions, all.sessions),
                "占完成购买%": pct(d.part.completed, all.completed),
            },
            "其他可能": "这是流量结构造成的，不代表结账页变差；也可能这批访问本来就不以购买为目的。",
            "怎么验证": "去掉它再看其他人群的比率有没有变；到来源后台核对投放国家和展示位置。",
        });
        if !d.same_cause.is_empty() {
            item["连带"] = json!({
                "人群": d.same_cause,
                "说明": "单看这些国家或落地页也像在拉低总体，但去掉这个来源以后就不明显了，是同一个原因，不要另算",
            });
        }
        push(
            d.weight,
            format!("drag/{}/{name}/{short}", d.dim.id()),
            "拉低总体",
            item,
        );
    }

    if batch.has(Dim::Channel) && all.previous_sessions > 0 && all.sessions > all.previous_sessions {
        let growth = all.sessions - all.previous_sessions;
        for (i, part) in group(batch.cells.iter(), Dim::Channel) {
            let own = part.sessions.saturating_sub(part.previous_sessions);
            if own * 2 >= growth && own >= MIN_SAMPLE {
                let name = &batch.values[Dim::Channel as usize][i as usize];
                push(
                    own as f64 / growth as f64,
                    format!("growth/{name}"),
                    "增长集中",
                    json!({
                        "结论": format!("访问增长大多来自“{name}”"),
                        "证据等级": BY_RULE,
                        "数字": {
                            "访问（上一时期）": all.previous_sessions,
                            "访问（本期）": all.sessions,
                            "它的访问（上一时期）": part.previous_sessions,
                            "它的访问（本期）": part.sessions,
                            "占净增长%": pct(own, growth),
                            "占完成购买%": pct(part.completed, all.completed),
                        },
                        "其他可能": "上一时期这个来源可能没有打标签，被记在了别处。",
                        "怎么验证": "查这个来源是哪天开始出现的，对照当时的设置改动。",
                    }),
                );
            }
        }
    }

    if batch.has(Dim::Basis) {
        let by_basis: HashMap<&str, Counts> = group(batch.cells.iter(), Dim::Basis)
            .into_iter()
            .map(|(i, c)| (batch.values[Dim::Basis as usize][i as usize].as_str(), c))
            .collect();
        let of = |b: Basis| by_basis.get(b.label()).copied().unwrap_or_default();
        let share = |c: &Counts| c.completed as f64 / all.completed.max(1) as f64;
        let conflict = of(Basis::ClickConflict);
        if conflict.sessions > 0 {
            push(
                0.5 + share(&conflict),
                "conflict/google".into(),
                "标签冲突",
                json!({
                    "结论": "有一批访问的 UTM 写着免费流量，链接里却带 Google 广告点击编号；暂归 Google 广告，标为冲突",
                    "证据等级": BY_RULE,
                    "数字": merge(counts_json(&conflict), json!({ "占完成购买%": pct(conflict.completed, all.completed) })),
                    "其他可能": "点击编号只证明点过广告链接，不证明这笔购买是广告带来的。",
                    "怎么验证": "和 Google Ads 后台同一时期的点击和转化核对；检查商品数据源里的 UTM 设置。",
                    "还缺": ["Google Ads 的点击、转化和花费"],
                }),
            );
        }
        let lost = of(Basis::CheckoutLink);
        if lost.completed * 100 >= all.completed && lost.completed > 0 {
            push(
                0.3 + share(&lost),
                "lost/checkout-link".into(),
                "来源丢失",
                json!({
                    "结论": "有一批购买的访问直接从结账链接开始，看不到最初从哪里来",
                    "证据等级": SEEN,
                    "数字": merge(counts_json(&lost), json!({ "占完成购买%": pct(lost.completed, all.completed) })),
                    "怎么验证": "用订单的访问旅程找第一次访问；找不到的写“未归因”。",
                    "还缺": ["订单的访问旅程"],
                }),
            );
        }
        let own = of(Basis::SelfReferral);
        if own.completed * 100 >= all.completed && own.completed > 0 {
            push(
                0.2 + share(&own),
                "lost/self-referral".into(),
                "来源丢失",
                json!({
                    "结论": "有一批访问的引荐网站是店铺自己，说明中途丢了来源；归入直接访问或无来源，不算引荐",
                    "证据等级": BY_RULE,
                    "数字": merge(counts_json(&own), json!({ "占完成购买%": pct(own.completed, all.completed) })),
                    "怎么验证": "检查跳转、弹窗和第三方页面有没有丢掉链接参数。",
                }),
            );
        }
        if batch.has(Dim::ShopifyType) {
            let (mut unknown, mut found) = (Counts::default(), Counts::default());
            let known: Vec<&str> = [
                Basis::ClickConflict,
                Basis::GoogleClick,
                Basis::Utm,
                Basis::MetaClick,
                Basis::RefParam,
                Basis::Referrer,
            ]
            .into_iter()
            .inspect(|b| debug_assert!(b.identifies()))
            .map(Basis::label)
            .collect();
            for (key, c) in &batch.cells {
                if batch.value(Dim::ShopifyType, key).eq_ignore_ascii_case("unknown") {
                    unknown.add(c);
                    if known.contains(&batch.value(Dim::Basis, key)) {
                        found.add(c);
                    }
                }
            }
            if unknown.sessions * 10 >= all.sessions && unknown.sessions > 0 {
                push(
                    0.1,
                    "unknown/recovered".into(),
                    "未知来源",
                    json!({
                        "结论": "Shopify 标成 unknown 的访问，大多能从落地链接和引荐网站判出来源",
                        "证据等级": BY_RULE,
                        "数字": {
                            "unknown 的访问": unknown.sessions,
                            "其中判出来源的": found.sessions,
                            "判出的占比%": pct(found.sessions, unknown.sessions),
                        },
                    }),
                );
            }
        }
    }

    items.sort_by(|a, b| b.0.total_cmp(&a.0));
    let findings: Vec<Value> = items.into_iter().map(|(_, v)| v).collect();
    let mut missing = missing_data();
    if !batch.has(Dim::Channel) {
        missing.insert(
            0,
            json!({ "数据": "来源（落地链接、引荐网站）", "状态": "未取得", "没有它不能回答": "变化是哪个来源带来的；只能写“原因待验证”" }),
        );
    }
    merge(
        head(batch, "diagnosis"),
        json!({ "合计": counts_json(&all), "诊断": findings, "还缺的数据": missing }),
    )
}

/// 现在这一版一定没有的数据。
fn missing_data() -> Vec<Value> {
    [
        ("广告花费", "ROAS、获客成本、哪个渠道更划算"),
        ("订单明细和访问旅程", "某一单该算给谁、各渠道的销售额"),
        ("商品成本", "利润"),
    ]
    .into_iter()
    .map(|(data, needed)| json!({ "数据": data, "状态": "未取得", "没有它不能回答": needed }))
    .collect()
}

/// 对账：同一个数在几份报表里各是多少，差多少；每个文件认成了什么；还缺什么。
pub fn reconcile(batch: &Batch) -> Value {
    let compare = |metric: &str, base: &str| -> Vec<Value> {
        let rows: Vec<_> = batch.totals.iter().filter(|t| t.metric == metric).collect();
        let base = rows.iter().find(|t| t.report == base).map(|t| t.value);
        rows.iter()
            .map(|t| {
                let gap = base.map(|b| round2(t.value - b));
                json!({ "报表": t.report, "数": round2(t.value), "和访问明细差": gap })
            })
            .collect()
    };
    let money = |metric: &str| {
        batch
            .totals
            .iter()
            .find(|t| t.metric == metric)
            .map(|t| round2(t.value))
    };
    let mut out = merge(
        head(batch, "reconcile"),
        json!({
            "访问数": compare("sessions", "访问明细"),
            "购买数": compare("purchases", "访问明细"),
            "购买数口径": "访问明细和按月转化是完成购买的访问；汇总指标是订单；付款是有交易的订单，可能含其他销售渠道。口径不同，不能相加",
            "文件": batch.files,
            "还缺的数据": missing_data(),
        }),
    );
    if let (Some(gross), Some(net)) = (money("gross_payments"), money("net_payments")) {
        out["付款"] = json!({
            "付款总额": gross,
            "付款净额": net,
            "差额": round2(gross - net),
            "差额占总额%": (gross > 0.0).then(|| round2((gross - net) / gross * 100.0)),
        });
    }
    out
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn effects_add_up_to_the_change() {
        // 免费来源从没有涨到一半，老来源的比率也变了一点；还有一个人群消失了。
        let pairs = [((400, 1000), (380, 1000)), ((0, 0), (10, 1200)), ((30, 100), (0, 0))];
        let effects = decompose(&pairs).unwrap();
        let change = 390.0 / 2200.0 - 430.0 / 1100.0;
        let total: f64 = effects.iter().map(|e| e.mix + e.performance).sum();
        assert!((total - change).abs() < 1e-12);
        // 新来的和消失的只有结构影响。
        assert!(effects[1].mix < -0.1 && effects[1].performance.abs() < 1e-12);
        assert!(effects[2].performance.abs() < 1e-12);
        // 老来源自己从 40% 到 38%。
        assert!(effects[0].performance < 0.0);
        // 反过来比，只变符号。
        let back: Vec<_> = pairs.iter().map(|&(a, b)| (b, a)).collect();
        for (x, y) in effects.iter().zip(decompose(&back).unwrap()) {
            assert!((x.mix + y.mix).abs() < 1e-12 && (x.performance + y.performance).abs() < 1e-12);
        }
    }

    #[test]
    fn pure_mix_shift_has_no_performance_effect() {
        let effects = decompose(&[((40, 100), (40, 100)), ((1, 100), (9, 900))]).unwrap();
        assert!(effects.iter().all(|e| e.performance.abs() < 1e-12));
        assert!(effects.iter().map(|e| e.mix).sum::<f64>() < -0.1);
        assert!(decompose(&[((0, 0), (1, 2))]).is_none());
    }
}
