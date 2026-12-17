use regex::{Captures, Regex};
use std::{
    collections::{HashMap, HashSet},
    fs,
    path::{Path, PathBuf},
};

const SERIES: [(&str, &str, &str, &str); 4] = [
    (
        "ai-coding",
        "AI",
        "AI 编程实战",
        "用 MoteMQ 的 Rust 源码练习编写 AGENTS.md、拆分任务和设计边界测试，核对 AI 的回答。",
    ),
    (
        "rust-course",
        "RS",
        "Rust 100 讲",
        "从 RGB565 图像的内存计算入门，动手用 Cargo 测试 Rust 的整数运算、溢出与 Option。",
    ),
    (
        "embedded-rust",
        "ER",
        "Rust 嵌入式",
        "在电脑上模拟智慧屏刷新，比较像素缓冲区、内存和写入次数，再规划开发板上的测量。",
    ),
    (
        "open-source-lab",
        "OS",
        "开源工坊",
        "从 MoteMQ 的 MQTT 主题名校验出发，按版本定位 Rust 源码、追踪调用点并运行回归测试。",
    ),
];

fn discover(dir: &Path, list: &mut Vec<PathBuf>) {
    for entry in fs::read_dir(dir).unwrap() {
        let e = entry.unwrap();
        if e.file_type().unwrap().is_dir() {
            discover(&e.path(), list)
        } else if e.file_type().unwrap().is_file() && e.file_name() == "README.md" {
            list.push(e.path())
        }
    }
}
fn rewrite(
    link: &str,
    base: &Path,
    root: &Path,
    repo: &str,
    sha: &str,
    urls: &HashMap<String, String>,
) -> String {
    let (path, frag) = link
        .split_once('#')
        .map_or((link, String::new()), |(p, f)| (p, format!("#{f}")));
    if let Some(url) = urls.get(path.trim_end_matches('/')) {
        return format!("{url}{frag}");
    }
    if path.is_empty()
        || path.starts_with("https://")
        || path.starts_with("http://")
        || path.starts_with("mailto:")
    {
        return link.to_owned();
    }
    let p = base
        .join(path)
        .canonicalize()
        .unwrap_or_else(|_| panic!("Missing link {link} in {}", base.display()));
    let rel = p.strip_prefix(root).expect("link outside source");
    let kind = if p.is_dir() { "tree" } else { "blob" };
    format!(
        "https://github.com/MCAI-Labs/{repo}/{kind}/{sha}/{}{frag}",
        rel.display()
    )
}
fn main() {
    let pattern = Regex::new(r"^([a-z]{2})-([0-9]{3,})(?:-[a-z0-9-]+)?$").unwrap();
    let links = Regex::new(r"\]\(([^)\s]+)\)").unwrap();
    let mut urls = HashMap::new();
    let mut pages = Vec::new();
    let mut seen = HashSet::new();
    let out = Path::new("content");
    fs::create_dir_all(out).unwrap();
    fs::write(out.join("_index.md"), "+++\ntitle = \"沐宸AI\"\n+++\n").unwrap();
    for (repo, prefix, label, desc) in SERIES {
        let root = fs::canonicalize(format!("sources/{repo}")).unwrap();
        let sha = fs::read_to_string(format!("sources/{repo}.sha"))
            .unwrap()
            .trim()
            .to_owned();
        assert!(sha.len() == 40 && sha.bytes().all(|c| c.is_ascii_hexdigit()));
        let mut paths = vec![];
        discover(&root, &mut paths);
        let section = out.join(repo);
        fs::create_dir_all(&section).unwrap();
        fs::write(section.join("_index.md"),format!("+++\ntitle = {label:?}\ndescription = {desc:?}\nsort_by = \"weight\"\n[extra]\ncode = {prefix:?}\nrepo = {repo:?}\n+++\n")).unwrap();
        for file in paths {
            let dir = file.parent().unwrap();
            let Some(m) = pattern.captures(dir.file_name().unwrap().to_str().unwrap()) else {
                continue;
            };
            if !m[1].eq_ignore_ascii_case(prefix) {
                continue;
            }
            let id = format!("{prefix}-{}", &m[2]);
            assert!(seen.insert(id.clone()), "duplicate {id}");
            let source = format!(
                "https://github.com/MCAI-Labs/{repo}/tree/main/{}",
                dir.strip_prefix(&root).unwrap().display()
            );
            let slug = id.to_lowercase();
            urls.insert(source.clone(), format!("/{repo}/{slug}/"));
            pages.push((
                repo,
                root.clone(),
                file,
                sha.clone(),
                source,
                id,
                section.join(format!("{slug}.md")),
            ));
        }
        assert!(
            seen.contains(&format!("{prefix}-001")),
            "missing {prefix}-001"
        );
    }
    for (repo, root, file, sha, source, id, dest) in pages {
        let md = fs::read_to_string(&file).unwrap();
        let (h, b) = md.split_once('\n').unwrap();
        let title = h
            .strip_prefix(&format!("# {id} · "))
            .expect("check title")
            .trim();
        let summary = b
            .lines()
            .find_map(|l| l.strip_prefix("**摘要**"))
            .expect("missing summary")
            .trim()
            .replace('`', "");
        let published = b
            .lines()
            .take_while(|line| !line.starts_with("## "))
            .find_map(|line| line.strip_prefix("**发布日期**"))
            .unwrap_or_default()
            .trim();
        let number = id[3..].parse::<usize>().unwrap();
        let mut code = false;
        let body = b
            .lines()
            .map(|l| {
                if l.starts_with("```") {
                    code = !code
                }
                if code {
                    return l.to_string();
                }
                links
                    .replace_all(l, |c: &Captures| {
                        format!(
                            "]({})",
                            rewrite(&c[1], file.parent().unwrap(), &root, repo, &sha, &urls)
                        )
                    })
                    .to_string()
            })
            .collect::<Vec<_>>()
            .join("\n");
        assert!(!code, "unclosed code block {id}");
        fs::write(dest,format!("+++\ntitle = {title:?}\ndescription = {summary:?}\nweight = {number}\n[extra]\ncode = {id:?}\npublished = {published:?}\nsource = {source:?}\nrepo = {repo:?}\nrev = {sha:?}\n+++\n{body}\n")).unwrap();
        println!("{id} {title}");
    }
}

#[test]
fn keeps_fragment_and_maps_peer() {
    let urls = HashMap::from([(
        "https://example.org/test".into(),
        "/rust-course/rs-001/".into(),
    )]);
    for (link, wanted) in [
        (
            "https://example.org/test/#part",
            "/rust-course/rs-001/#part",
        ),
        ("#local", "#local"),
        ("https://example.org/x#L7", "https://example.org/x#L7"),
    ] {
        assert_eq!(
            rewrite(link, Path::new("."), Path::new("."), "", "", &urls),
            wanted
        );
    }
}
