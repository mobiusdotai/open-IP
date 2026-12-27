//! 店铺归因的基准（`docs/ip/attribution.md`）：导入一份 20 万行的访问明细，再调一次最重的两个工具。
//! 行里的来源、国家、落地页各不相同，汇总后留下的格子数和真实导出同一量级。

use std::fmt::Write as _;
use std::time::Instant;

use ip_attribution::import::{self, Options};
use ip_attribution::serve::Library;
use ip_attribution::source::Rules;
use serde_json::json;

use super::{median, round1};

const ROWS: usize = 200_000;
/// 导入（读、判来源、汇总、写文件）的上限。
const TARGET_IMPORT_MS: f64 = 3_000.0;
/// 诊断清单和两个月比较各调一次，加起来的中位数上限。
const TARGET_QUERY_MS: f64 = 200.0;

pub fn run(check: bool) -> anyhow::Result<()> {
    let dir = std::env::temp_dir().join(format!("ip-bench-attribution-{}", std::process::id()));
    std::fs::create_dir_all(&dir)?;
    let result = measure(&dir);
    let _ = std::fs::remove_dir_all(&dir);
    let (import_ms, query_ms, cells) = result?;
    let pass = import_ms <= TARGET_IMPORT_MS && query_ms <= TARGET_QUERY_MS;
    println!(
        "{}",
        json!({
            "benchmark": "attribution",
            "rows": ROWS,
            "cells": cells,
            "importMs": round1(import_ms),
            "targetImportMs": TARGET_IMPORT_MS,
            "queryMs": round1(query_ms),
            "targetQueryMs": TARGET_QUERY_MS,
            "pass": pass,
        })
    );
    anyhow::ensure!(!check || pass, "attribution benchmark missed its targets");
    Ok(())
}

fn measure(dir: &std::path::Path) -> anyhow::Result<(f64, f64, usize)> {
    let mut text = String::from("月,访问国家/地区,已发起结账,已完成结账,引荐域名,流量类型,登陆页面 URL,访问\n");
    for i in 0..ROWS {
        let month = 1 + i % 10;
        let query = match i % 5 {
            0 => "?utm_source=youtube&utm_medium=product_shelf&srsltid=x",
            1 => "?utm_source=google&utm_medium=product_sync&utm_campaign=sag_organic&gclid=x",
            2 => "?utm_source=fb&utm_medium=paid_social&utm_campaign=c&fbclid=x",
            3 => "?utm_source=klaviyo&utm_medium=email",
            _ => "",
        };
        writeln!(
            text,
            "2026-{month:02}-01,Country {},{},{},google.com,unknown,https://shop.example/products/p{}{query},{}",
            i % 97,
            i % 7 == 0,
            i % 21 == 0,
            i % 499,
            1 + i % 3
        )?;
    }
    let csv = dir.join("访问明细 - 2026-01-01 - 2026-10-31.csv");
    std::fs::write(&csv, text)?;
    let options = Options {
        name: "bench".into(),
        rules: Rules::default(),
        period: None,
    };
    let started = Instant::now();
    let batch = import::import(&[csv], &options)?;
    batch.save(dir, false)?;
    let import_ms = started.elapsed().as_secs_f64() * 1000.0;

    let library = Library::new(dir);
    // 第一次调用要读文件，不算进查询。
    library.call("reconcile", json!({}))?;
    let mut samples = Vec::new();
    for _ in 0..9 {
        let started = Instant::now();
        std::hint::black_box(library.call("diagnosis_list", json!({}))?);
        std::hint::black_box(library.call("compare_periods", json!({ "from": "2026-01", "to": "2026-02" }))?);
        samples.push(started.elapsed().as_secs_f64() * 1000.0);
    }
    Ok((import_ms, median(&samples), batch.cells.len()))
}
