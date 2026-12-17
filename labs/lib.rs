//! Standalone WASM module. Input is copied once into module-owned memory.
use std::cell::RefCell;
thread_local! {static INPUT: RefCell<Vec<u8>> = const { RefCell::new(Vec::new()) };}

#[unsafe(no_mangle)]
pub extern "C" fn input(len: usize) -> *mut u8 {
    INPUT.with_borrow_mut(|v| {
        v.resize(len.min(131072), 0);
        v.as_mut_ptr()
    })
}

#[unsafe(no_mangle)]
pub extern "C" fn frame(width: u32, height: u32, bytes: u32) -> u32 {
    width
        .checked_mul(height)
        .and_then(|n| n.checked_mul(bytes))
        .unwrap_or(0)
}

#[unsafe(no_mangle)]
pub extern "C" fn writes(batch: u32) -> u32 {
    if !(1..=64).contains(&batch) {
        return 0;
    }
    64_u32.div_ceil(batch) * 8
}

fn check(text: &str, topic: bool) -> u32 {
    if topic {
        return match text {
            "" => 1,
            s if s.len() > 512 => 2,
            s if s.contains(['+', '#', '\0']) => 3,
            _ => 0,
        };
    }
    let rules = [
        &[
            "目录", "范围", "仓库", "模块", "路径", "项目", "scope", "repo", "src/",
        ][..],
        &[
            "cargo ", "npm ", "pytest", "make ", "go test", "./", "bash ",
        ],
        &[
            "禁止", "别改", "不要", "不得", "仅", "只改", "must not", "only",
        ],
        &["预期", "通过", "验收", "断言", "退出码", "expect", "pass"],
        &["尽量", "适当", "酌情", "最好", "视情况", "as needed"],
    ];
    let lower = text.to_lowercase();
    let mut flags = 0;
    for (i, words) in rules.iter().enumerate() {
        if words.iter().any(|w| lower.contains(w)) {
            flags |= 1 << i;
        }
    }
    let mut lines = std::collections::BTreeSet::new();
    if lower
        .lines()
        .map(str::trim)
        .any(|l| !l.is_empty() && !lines.insert(l))
    {
        flags |= 32
    }
    flags
}

#[unsafe(no_mangle)]
pub extern "C" fn inspect(topic: bool) -> u32 {
    INPUT.with_borrow(|v| check(std::str::from_utf8(v).unwrap_or_default(), topic))
}

#[test]
fn cases() {
    assert_eq!(frame(320, 240, 2), 153600);
    assert_eq!(frame(u32::MAX, 2, 2), 0);
    assert_eq!([0, 8, 30, 32, 64].map(|n| writes(n)), [0, 64, 24, 16, 8]);
    for (s, result) in [("", 1), ("a\0", 3), ("a/#", 3), ("a/+", 3), ("a/b", 0)] {
        assert_eq!(check(s, true), result);
    }
    assert_eq!(check(&"屏".repeat(171), true), 2);
    assert_eq!(check(&"a".repeat(512), true), 0);
    assert_eq!(check("仅修改 src/\ncargo test 通过", false), 15);
    assert_eq!(check("尽量\n尽量", false), 48);
}
