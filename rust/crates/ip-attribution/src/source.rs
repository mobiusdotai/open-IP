//! 判来源：一次访问归入一个渠道，同时记下依据。
//!
//! 只看落地链接和引荐网站，不信 Shopify 自己的流量类型（原样另存一份）。依据有固定的先后，
//! 第一条对上的生效，所以每次访问只有一个来源。点击编号只看有没有，原文不留。

use std::collections::HashSet;

use serde::Deserialize;

use crate::Error;

/// 判定依据。文字会给员工和人看，也是漏斗的一个维度。
#[derive(Clone, Copy, Debug, PartialEq, Eq, Hash)]
pub enum Basis {
    /// 从结账链接开始：人是回来付款的，最初的来源已经丢了。
    CheckoutLink,
    /// 有 Google 广告点击编号，UTM 却写着免费。
    ClickConflict,
    /// 有 Google 广告点击编号，和 UTM 不矛盾。
    GoogleClick,
    /// 按 UTM 对照表。
    Utm,
    /// 只有 Meta 点击编号，看不出付费没有。
    MetaClick,
    /// 只有 `ref` 参数。
    RefParam,
    /// 引荐网站就是店铺自己：中途丢了来源，不算引荐。
    SelfReferral,
    /// 只有引荐网站。
    Referrer,
    /// 什么线索都没有。
    Direct,
}

impl Basis {
    pub const fn label(self) -> &'static str {
        match self {
            Self::CheckoutLink => "从结账链接开始",
            Self::ClickConflict => "Google 广告编号和 UTM 冲突",
            Self::GoogleClick => "Google 广告编号",
            Self::Utm => "UTM",
            Self::MetaClick => "只有 Meta 点击编号",
            Self::RefParam => "只有 ref 参数",
            Self::SelfReferral => "引荐是店铺自己",
            Self::Referrer => "引荐网站",
            Self::Direct => "没有线索",
        }
    }

    /// 能指出一个具体来源的依据。
    pub const fn identifies(self) -> bool {
        !matches!(self, Self::CheckoutLink | Self::SelfReferral | Self::Direct)
    }
}

pub const GOOGLE_ADS: &str = "Google 广告";
pub const LOST: &str = "来源丢失（结账链接）";
pub const DIRECT: &str = "直接访问或无来源";

#[derive(Clone, Debug, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Rules {
    #[serde(default)]
    pub core_countries: Vec<String>,
    #[serde(default)]
    utm: Vec<UtmRule>,
    #[serde(default)]
    referrers: Vec<ReferrerRule>,
}

#[derive(Clone, Debug, Deserialize)]
#[serde(deny_unknown_fields)]
struct UtmRule {
    channel: String,
    #[serde(default)]
    source: Vec<String>,
    #[serde(default)]
    medium: Vec<String>,
}

#[derive(Clone, Debug, Deserialize)]
#[serde(deny_unknown_fields)]
struct ReferrerRule {
    channel: String,
    domains: Vec<String>,
}

impl Default for Rules {
    fn default() -> Self {
        Self::parse(include_str!("default-rules.yaml")).expect("自带的来源对照表能解析")
    }
}

impl Rules {
    pub fn parse(yaml: &str) -> Result<Self, Error> {
        let rules: Self = serde_saphyr::from_str(yaml).map_err(|e| Error::Rules(e.to_string()))?;
        if let Some(r) = rules.utm.iter().find(|r| r.source.is_empty() && r.medium.is_empty()) {
            return Err(Error::Rules(format!(
                "utm 里“{}”这一条没写 source 或 medium",
                r.channel
            )));
        }
        Ok(rules)
    }

    fn by_utm(&self, source: &str, medium: &str) -> &str {
        let hit = |list: &[String], v: &str| list.is_empty() || list.iter().any(|x| x == v);
        self.utm
            .iter()
            .find(|r| hit(&r.source, source) && hit(&r.medium, medium))
            .map_or("其他 UTM", |r| &r.channel)
    }

    fn by_referrer(&self, domain: &str) -> &str {
        self.referrers
            .iter()
            .find(|r| r.domains.iter().any(|d| domain_matches(domain, d)))
            .map_or("其他网站", |r| &r.channel)
    }
}

/// `google.com` 认自己和子域名；`google.*` 认 `google.de`、`www.google.co.uk`。
fn domain_matches(domain: &str, pattern: &str) -> bool {
    if let Some(name) = pattern.strip_suffix(".*") {
        let labels: Vec<&str> = domain.split('.').collect();
        return labels.iter().position(|l| *l == name).is_some_and(|i| {
            // 后面只能是一到两段后缀，免得 google.example.com 冒充。
            let rest = &labels[i + 1..];
            rest.len() == 1 || (rest.len() == 2 && rest[0].len() <= 3 && rest[1].len() == 2)
        });
    }
    domain == pattern || domain.strip_suffix(pattern).is_some_and(|p| p.ends_with('.'))
}

/// 从落地链接里拿出来的线索。值都转成小写。
#[derive(Debug, Default, PartialEq)]
pub struct Landing {
    pub host: String,
    /// 去掉语言前缀、洗过的路径，见 [`clean_path`]。
    pub path: String,
    pub kind: &'static str,
    pub source: String,
    pub medium: String,
    pub campaign: String,
    pub google_click: bool,
    pub meta_click: bool,
    pub has_ref: bool,
}

pub fn parse_landing(url: &str) -> Landing {
    let url = url.trim();
    let (host, rest) = match url.split_once("://") {
        Some((_, r)) => r.split_at(r.find(['/', '?', '#']).unwrap_or(r.len())),
        None => ("", url),
    };
    let rest = rest.split('#').next().unwrap_or_default();
    let (path, query) = rest.split_once('?').unwrap_or((rest, ""));
    let (path, kind) = clean_path(path);
    let mut out = Landing {
        host: bare_host(host),
        path,
        kind,
        ..Landing::default()
    };
    for (key, value) in form_urlencoded::parse(query.as_bytes()) {
        let set = |slot: &mut String| {
            if slot.is_empty() {
                *slot = value.trim().to_lowercase();
            }
        };
        match key.as_ref() {
            "utm_source" => set(&mut out.source),
            "utm_medium" => set(&mut out.medium),
            "utm_campaign" => set(&mut out.campaign),
            "gclid" | "gbraid" | "wbraid" => out.google_click |= !value.is_empty(),
            "fbclid" => out.meta_click |= !value.is_empty(),
            "ref" => out.has_ref |= !value.is_empty(),
            _ => {}
        }
    }
    out
}

fn bare_host(host: &str) -> String {
    let host = host.trim().to_lowercase();
    let host = host.split(':').next().unwrap_or_default();
    host.strip_prefix("www.").unwrap_or(host).to_owned()
}

/// 洗路径：去掉语言前缀；结账、账户、订单这类路径里带着能认出人的编号，只留第一段。
fn clean_path(path: &str) -> (String, &'static str) {
    let mut parts: Vec<&str> = path.split('/').filter(|p| !p.is_empty()).collect();
    if parts.first().is_some_and(|p| is_locale(p)) {
        parts.remove(0);
    }
    if parts.contains(&"checkouts") || parts.first().is_some_and(|p| p.starts_with("checkout")) {
        return ("/checkouts".into(), "结账");
    }
    let Some(first) = parts.first() else {
        return ("/".into(), "首页");
    };
    // 商品可能挂在系列下面：/collections/x/products/y。
    if let Some(i) = parts.iter().position(|p| *p == "products") {
        return match parts.get(i + 1) {
            Some(handle) => (format!("/products/{handle}"), "商品"),
            None => ("/products".into(), "商品"),
        };
    }
    let keep = |n: usize| format!("/{}", parts[..parts.len().min(n)].join("/"));
    match *first {
        "collections" => (keep(2), "系列"),
        "pages" => (keep(2), "页面"),
        "blogs" => (keep(3), "博客"),
        "apps" => (keep(2), "应用页"),
        "search" => ("/search".into(), "搜索"),
        "cart" => ("/cart".into(), "购物车"),
        "account" => ("/account".into(), "账户"),
        _ => ("（其他路径）".into(), "其他"),
    }
}

/// `de`、`en-ca` 这样的语言前缀。
fn is_locale(part: &str) -> bool {
    let two = |s: &str| s.len() == 2 && s.bytes().all(|b| b.is_ascii_lowercase());
    match part.split_once('-') {
        Some((a, b)) => two(a) && two(&b.to_ascii_lowercase()),
        None => two(part),
    }
}

/// UTM 自己说是免费流量。
fn says_free(landing: &Landing) -> bool {
    landing.campaign.contains("organic") || matches!(landing.medium.as_str(), "organic" | "free")
}

/// 判一次访问的来源。`referrer` 是引荐域名，没有时可以给引荐来源名称。
pub fn classify<'a>(rules: &'a Rules, landing: &Landing, referrer: &str) -> (&'a str, Basis) {
    if landing.kind == "结账" {
        return (LOST, Basis::CheckoutLink);
    }
    if landing.google_click {
        let basis = if says_free(landing) {
            Basis::ClickConflict
        } else {
            Basis::GoogleClick
        };
        return (GOOGLE_ADS, basis);
    }
    if !landing.source.is_empty() || !landing.medium.is_empty() {
        return (rules.by_utm(&landing.source, &landing.medium), Basis::Utm);
    }
    if landing.meta_click {
        return ("Meta（付费与否待定）", Basis::MetaClick);
    }
    if landing.has_ref {
        return ("ref 链接", Basis::RefParam);
    }
    let referrer = bare_host(referrer);
    if referrer.is_empty() {
        (DIRECT, Basis::Direct)
    } else if referrer == landing.host {
        (DIRECT, Basis::SelfReferral)
    } else {
        (rules.by_referrer(&referrer), Basis::Referrer)
    }
}

/// 核心市场的集合，按小写比。
pub fn core_set(countries: &[String]) -> HashSet<String> {
    countries.iter().map(|c| c.to_lowercase()).collect()
}

#[cfg(test)]
mod tests {
    use super::*;

    fn judge(url: &str, referrer: &str) -> (String, Basis) {
        let rules = Rules::default();
        let (channel, basis) = classify(&rules, &parse_landing(url), referrer);
        (channel.to_owned(), basis)
    }

    #[test]
    fn priority_top_to_bottom() {
        let base = "https://shop.example";
        for (path, referrer, channel, basis) in [
            // 结账链接带着广告编号，也算来源丢失。
            ("/checkouts/cn/abc123?gclid=x", "google.com", LOST, Basis::CheckoutLink),
            ("/en-ca/checkouts/cn/abc123", "", LOST, Basis::CheckoutLink),
            (
                "/products/a?utm_source=google&utm_medium=product_sync&utm_campaign=sag_organic&gclid=x",
                "",
                GOOGLE_ADS,
                Basis::ClickConflict,
            ),
            (
                "/products/a?utm_campaign=spring&gbraid=x",
                "",
                GOOGLE_ADS,
                Basis::GoogleClick,
            ),
            (
                "/products/a?utm_source=google&utm_medium=product_sync&utm_campaign=sag_organic",
                "",
                "Google 免费商品展示",
                Basis::Utm,
            ),
            (
                "/products/a?utm_source=YouTube&utm_medium=product_shelf&fbclid=x",
                "",
                "YouTube 商品展示",
                Basis::Utm,
            ),
            (
                "/?utm_source=fb&utm_medium=paid_social&fbclid=x",
                "",
                "Meta 广告",
                Basis::Utm,
            ),
            ("/?utm_source=fb&utm_medium=social", "", "社交（非广告）", Basis::Utm),
            ("/?utm_source=someone", "", "其他 UTM", Basis::Utm),
            (
                "/?fbclid=x&ref=y",
                "facebook.com",
                "Meta（付费与否待定）",
                Basis::MetaClick,
            ),
            ("/?ref=y", "google.com", "ref 链接", Basis::RefParam),
            ("/", "www.google.co.uk", "Google 自然搜索", Basis::Referrer),
            ("/", "lm.facebook.com", "社交（非广告）", Basis::Referrer),
            ("/", "google.example.com", "其他网站", Basis::Referrer),
            ("/", "notbing.com", "其他网站", Basis::Referrer),
            ("/cart", "www.shop.example", DIRECT, Basis::SelfReferral),
            ("/", "", DIRECT, Basis::Direct),
            // 空的点击编号不算线索。
            ("/?gclid=", "", DIRECT, Basis::Direct),
        ] {
            assert_eq!(
                judge(&format!("{base}{path}"), referrer),
                (channel.into(), basis),
                "{path}"
            );
        }
    }

    #[test]
    fn paths_are_cleaned() {
        for (url, path, kind) in [
            (
                "https://a.example/de-de/collections/x/products/toy?variant=1",
                "/products/toy",
                "商品",
            ),
            ("https://a.example", "/", "首页"),
            ("https://a.example/fr?x=1", "/", "首页"),
            ("https://a.example/account/orders/9f8e7d", "/account", "账户"),
            ("https://a.example/12345/orders/secret-token", "（其他路径）", "其他"),
            ("https://a.example/apps/track/ABC123", "/apps/track", "应用页"),
            ("/pages/about/x", "/pages/about", "页面"),
        ] {
            let l = parse_landing(url);
            assert_eq!((l.path.as_str(), l.kind), (path, kind), "{url}");
        }
    }

    #[test]
    fn rules_can_be_replaced_and_are_checked() {
        let rules = Rules::parse("utm:\n  - { channel: 达人, source: [kol] }\n").unwrap();
        let l = parse_landing("https://a.example/?utm_source=KOL");
        assert_eq!(classify(&rules, &l, "").0, "达人");
        assert!(Rules::parse("utm:\n  - { channel: 空的 }\n").is_err());
        assert!(Rules::parse("utmm: []\n").is_err());
    }
}
