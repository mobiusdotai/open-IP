//! 用虚构的示例数据（`examples/attribution-analyst/`）走一遍：导入、存取、四个工具。
//! 期望的数字是照示例表手算的。

use std::path::{Path, PathBuf};

use ip_attribution::batch::{Batch, Dim};
use ip_attribution::import::{Options, import};
use ip_attribution::serve::Library;
use ip_attribution::source::Rules;
use serde_json::{Value, json};

fn demo(name: &str) -> PathBuf {
    Path::new(env!("CARGO_MANIFEST_DIR"))
        .join("../../examples/attribution-analyst")
        .join(name)
}

fn options(name: &str) -> Options {
    Options {
        name: name.into(),
        rules: Rules::parse(&format!(
            "core_countries: [United States, Canada]\n{}",
            include_str!("../src/default-rules.yaml").replace("core_countries: []", "")
        ))
        .unwrap(),
        period: None,
    }
}

fn library() -> (tempfile::TempDir, Library) {
    let dir = tempfile::tempdir().unwrap();
    for name in ["demo-country-only", "demo-store"] {
        import(&[demo(name)], &options(name))
            .unwrap()
            .save(dir.path(), false)
            .unwrap();
    }
    let library = Library::new(dir.path());
    (dir, library)
}

fn call(library: &Library, tool: &str, args: Value) -> Value {
    library.call(tool, args).unwrap()
}

fn row<'a>(rows: &'a Value, key: &str, value: &str) -> &'a Value {
    rows.as_array()
        .unwrap()
        .iter()
        .find(|r| r[key] == value)
        .unwrap_or_else(|| panic!("没有 {value}：{rows}"))
}

#[test]
fn a_new_free_source_shows_up_as_mix_not_performance() {
    let (_dir, library) = library();
    let out = call(
        &library,
        "compare_periods",
        json!({ "batch": "demo-store", "from": "2026-05", "to": "2026-06" }),
    );
    // 299/800 和 301/1003。
    assert_eq!(out["前"]["结账完成率%"], 37.38);
    assert_eq!(out["后"]["结账完成率%"], 30.01);
    assert_eq!(out["总变化（百分点）"], -7.37);
    let first = &out["按影响大小排的人群"][0];
    assert_eq!(first["来源渠道"], "YouTube 商品展示");
    assert_eq!(first["表现影响（百分点）"], 0.0);
    assert_eq!(first["占比%（后）"], 19.94);
    assert!(out["其中结构影响（百分点）"].as_f64().unwrap() < -7.0);
    assert!(out["其中表现影响（百分点）"].as_f64().unwrap().abs() < 0.3);

    // 去掉它再比，几乎没变：结账页没有变差。
    let rest = call(
        &library,
        "compare_periods",
        json!({ "batch": "demo-store", "from": "2026-05", "to": "2026-06", "exclude": { "channel": "youtube 商品展示" } }),
    );
    assert_eq!(rest["后"]["结账完成率%"], 37.36);
}

#[test]
fn diagnosis_ranks_and_flags() {
    let (_dir, library) = library();
    let out = call(&library, "diagnosis_list", json!({ "batch": "demo-store" }));
    let find = |id: &str| row(&out["诊断"], "编号", id);
    let drag = find("demo-store/drag/channel/YouTube 商品展示/结账完成率");
    // 600/1803 和 599/1603。
    assert_eq!(drag["数字"]["总体%"], 33.28);
    assert_eq!(drag["数字"]["去掉它以后%"], 37.37);
    // 印度单看也在拉低，但那是同一批访问，只算一条。
    let conversion = find("demo-store/drag/channel/YouTube 商品展示/转化率");
    assert!(
        conversion["连带"]["人群"]
            .as_array()
            .unwrap()
            .contains(&json!("国家：India"))
    );
    assert!(!out["诊断"].to_string().contains("drag/country/India"));
    let conflict = find("demo-store/conflict/google");
    assert_eq!(conflict["证据等级"], "按规则归因的");
    // 来源渠道是按对照表判的，拉低总体的是某个来源时也要标成按规则归因。
    assert_eq!(drag["证据等级"], "按规则归因的");
    assert_eq!(conflict["数字"]["完成购买"], 182);
    assert_eq!(find("demo-store/lost/checkout-link")["数字"]["完成购买"], 20);
    let ids: Vec<_> = out["还缺的数据"]
        .as_array()
        .unwrap()
        .iter()
        .map(|d| &d["数据"])
        .collect();
    assert!(ids.contains(&&json!("广告花费")));

    // 没有来源的批次：不许出现按来源的结论，先说缺来源。
    let out = call(&library, "diagnosis_list", json!({ "batch": "demo-country-only" }));
    assert!(!out["诊断"].to_string().contains("channel"));
    assert!(out["诊断"].to_string().contains("drag/country/India"));
    assert!(out["还缺的数据"][0]["数据"].as_str().unwrap().contains("来源"));
}

#[test]
fn without_sources_the_cause_stays_open() {
    let (_dir, library) = library();
    let args = json!({ "batch": "demo-country-only", "from": "2026-05", "to": "2026-06" });
    let out = call(&library, "compare_periods", args);
    assert_eq!(out["拆解维度"], "国家");
    assert!(out["还缺"][0].as_str().unwrap().contains("待验证"));
    let err = library
        .call(
            "segment_funnel",
            json!({ "batch": "demo-country-only", "by": "channel" }),
        )
        .unwrap_err()
        .to_string();
    assert!(err.starts_with("未取得"), "{err}");
}

#[test]
fn funnel_filters_and_core_markets() {
    let (_dir, library) = library();
    let f = |mut args: Value| {
        args["batch"] = json!("demo-store");
        call(&library, "segment_funnel", args)
    };
    let all = f(json!({ "by": "basis" }));
    assert_eq!(all["合计"]["访问"], 73_700);
    let sum: u64 = all["分组"]
        .as_array()
        .unwrap()
        .iter()
        .map(|r| r["访问"].as_u64().unwrap())
        .sum();
    assert_eq!(sum, 73_700);
    assert_eq!(f(json!({ "core_only": true }))["合计"]["访问"], 52_300);
    assert_eq!(
        f(json!({ "only": { "landing_path": "/products/weighted-cat", "country": "canada" } }))["合计"]["完成购买"],
        24
    );
    for bad in [
        json!({ "by": "email" }),
        json!({ "only": { "country": "Narnia" } }),
        json!({ "sql": "select 1" }),
        json!({ "batch": "../../etc/passwd" }),
    ] {
        assert!(library.call("segment_funnel", bad.clone()).is_err(), "{bad}");
    }
}

#[test]
fn reports_are_recognised_by_columns_and_reconciled() {
    let (_dir, library) = library();
    let out = call(&library, "reconcile", json!({ "batch": "demo-store" }));
    let cohort = out["文件"]
        .as_array()
        .unwrap()
        .iter()
        .find(|f| f["report"] == "客户首购队列")
        .unwrap();
    assert_eq!(cohort["used"], false);
    assert!(cohort["note"].as_str().unwrap().contains("文件名像“付款”"));
    assert_eq!(row(&out["访问数"], "报表", "按月转化")["和访问明细差"], 0.0);
    assert_eq!(row(&out["购买数"], "报表", "付款")["和访问明细差"], 71.0);
    assert_eq!(out["付款"]["差额"], 4084.0);
}

fn write(dir: &Path, name: &str, text: &str) -> PathBuf {
    let path = dir.join(name);
    std::fs::write(&path, text).unwrap();
    path
}

const DETAIL: &str = "\u{feff}访问城市,访问国家/地区,已发起结账,已完成结账,引荐域名,登陆页面 URL,访问,Sessions (previous_period),Sessions (previous_period) \n";

/// 点击编号、结账标识、订单标识、邮箱、城市和访问很少的链接都不能进批次文件。
#[test]
fn nothing_identifying_is_stored() {
    let dir = tempfile::tempdir().unwrap();
    let text = format!(
        "{DETAIL}\
         SecretTown,United States,true,true,,https://shop.example/checkouts/cn/SECRETCHECKOUT?key=SECRETKEY,3,0,0\n\
         SecretTown,United States,false,false,,https://shop.example/account/orders/SECRETORDER?gclid=SECRETCLICK,500,20,2400\n\
         SecretTown,United States,false,false,,https://shop.example/?utm_source=x&utm_campaign=secret%40mail.example&fbclid=SECRETFB,500,0,0\n\
         SecretTown,United States,false,false,,https://shop.example/pages/secret-page?utm_source=x&utm_campaign=secret-link,2,0,0\n"
    );
    let file = write(dir.path(), "明细 - 2026-01-01 - 2026-01-31.csv", &text);
    let batch = import(&[file], &options("privacy")).unwrap();
    assert_eq!((batch.from.as_str(), batch.to.as_str()), ("2026-01-01", "2026-01-31"));
    let saved = std::fs::read_to_string(batch.save(dir.path(), false).unwrap()).unwrap();
    assert!(!saved.to_lowercase().contains("secret"), "{saved}");
    // 上一时期的次数取对了列，不是只差一个空格的变化率。
    assert_eq!(batch.cells.iter().map(|(_, c)| c.previous_sessions).sum::<u64>(), 20);

    // 同名的不覆盖，除非说了；存回来的一样。
    assert!(batch.save(dir.path(), false).is_err());
    let path = batch.save(dir.path(), true).unwrap();
    let again = Batch::load(&path).unwrap();
    assert_eq!(again.cells, batch.cells);
    assert!(!again.has(Dim::Month));
    #[cfg(unix)]
    {
        use std::os::unix::fs::PermissionsExt;
        assert_eq!(std::fs::metadata(&path).unwrap().permissions().mode() & 0o777, 0o600);
    }
}

#[test]
fn bad_input_is_refused_with_a_reason() {
    let dir = tempfile::tempdir().unwrap();
    let d = dir.path();
    let error = |paths: &[PathBuf]| import(paths, &options("bad")).unwrap_err().to_string();
    let bad = write(
        d,
        "a - 2026-01-01 - 2026-01-31.csv",
        &format!("{DETAIL}x,US,true,true,,https://s.example/,abc,0,0\n"),
    );
    assert!(error(&[bad]).contains("第 2 行的“abc”不是数字"));
    let row = format!("{DETAIL}x,US,true,true,,https://s.example/,5,0,0\n");
    let no_date = write(d, "明细.csv", &row);
    assert!(error(std::slice::from_ref(&no_date)).contains("--from"));
    let other = write(d, "b - 2026-01-01 - 2026-01-31.csv", &row);
    assert!(error(&[no_date, other.clone()]).contains("只留一份"));

    // 区间不同的报表不用，写明原因。
    let trend = write(
        d,
        "转化率随时间变化 - 2025-01-01 - 2025-01-31.csv",
        "月,访问,到达结账页面的访问,完成结账的访问\n2025-01-01,9,3,1\n",
    );
    let batch = import(&[other, trend], &options("ok")).unwrap();
    let note = batch.files.iter().find(|f| f.report == "按月转化").unwrap();
    assert!(!note.used && note.note.as_deref().unwrap().contains("区间"));
    assert!(batch.months.is_empty());
}

#[test]
fn empty_library_says_not_available() {
    let dir = tempfile::tempdir().unwrap();
    let err = Library::new(&dir.path().join("none"))
        .call("diagnosis_list", json!({}))
        .unwrap_err();
    assert!(err.to_string().starts_with("未取得"));
}
