import pytest

from plato_i2i.protocol import I2IMessage, I2IProtocol


def test_first_separator_wins():
    m = I2IProtocol.parse_message("[I2I:STATUS] a -> b - see — this")
    assert (m.recipient, m.content) == ("b", "see — this")


@pytest.mark.parametrize(
    "raw", ["[I2I:] a -> b — x", "[I2I:S] -> b — x", "[I2I:S] a -> — x", "[I2I:S] a -> b —  "]
)
def test_empty_parts_are_errors(raw):
    with pytest.raises(ValueError):
        I2IProtocol.parse_message(raw)


@pytest.mark.parametrize("minimum", ["p0", "", "P3"])
def test_unknown_threshold_lets_nothing_through(minimum):
    for priority in ["P0", "P9"]:
        message = I2IMessage("a", "b", "S", "x", priority=priority)
        assert not I2IProtocol.priority_gate(message, minimum)
