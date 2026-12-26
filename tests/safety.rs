use plato_i2i::{I2IMessage, I2IProtocol};

#[test]
fn em_dash_separator_does_not_panic() {
    let m = I2IProtocol::parse_message("[I2I:STATUS] a -> b — hello").unwrap();
    assert_eq!((m.recipient.as_str(), m.content.as_str()), ("b", "hello"));
}

#[test]
fn the_first_separator_wins() {
    let m = I2IProtocol::parse_message("[I2I:STATUS] a -> b - see — this").unwrap();
    assert_eq!(
        (m.recipient.as_str(), m.content.as_str()),
        ("b", "see — this")
    );
}

#[test]
fn empty_parts_are_errors() {
    for raw in [
        "[I2I:] a -> b — x",
        "[I2I:S] -> b — x",
        "[I2I:S] a -> — x",
        "[I2I:S] a -> b —  ",
    ] {
        assert!(I2IProtocol::parse_message(raw).is_err(), "{raw}");
    }
}

#[test]
fn any_text_after_the_prefix_does_not_panic() {
    let pieces = ["[I2I:", "]", "->", "—", "- ", " ", "é", "a"];
    for n in 0..8usize.pow(5) {
        let raw: String = (0..5).map(|i| pieces[n / 8usize.pow(i) % 8]).collect();
        let _ = I2IProtocol::parse_message(&format!("[I2I:{raw}"));
    }
}

#[test]
fn an_unknown_threshold_lets_nothing_through() {
    for priority in ["P0", "P2", "P9"] {
        let m = I2IMessage::with_priority("a", "b", "S", "x", priority);
        for min in ["p0", "", "P3"] {
            assert!(!I2IProtocol::priority_gate(&m, min), "{priority} {min}");
        }
    }
    let odd = I2IMessage::with_priority("a", "b", "S", "x", "P9");
    assert!(!I2IProtocol::priority_gate(&odd, "P2"));
}
