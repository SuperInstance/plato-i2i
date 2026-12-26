"""Tests for the I2I protocol.

Covers message formatting, parsing, wire serialization, validation, the
priority gate, and trust-based routing.
"""

import json

import pytest

from plato_i2i.protocol import I2IMessage, I2IProtocol, TrustRouter


class TestFormatAndParse:
    def test_format_message_fills_the_fields(self):
        msg = I2IProtocol.format_message("alice", "bob", "QUERY", "hello")
        assert msg.sender == "alice"
        assert msg.recipient == "bob"
        assert msg.msg_type == "QUERY"
        assert msg.content == "hello"
        assert msg.priority == "P2"
        assert msg.timestamp > 0

    def test_parse_message_round_trips(self):
        raw = "[I2I:QUERY] alice -> bob — hello world"
        msg = I2IProtocol.parse_message(raw)
        assert msg.msg_type == "QUERY"
        assert msg.sender == "alice"
        assert msg.recipient == "bob"
        assert msg.content == "hello world"

    def test_parse_message_accepts_the_hyphen_fallback(self):
        msg = I2IProtocol.parse_message("[I2I:RESPONSE] alice -> bob - plain text")
        assert msg.recipient == "bob"
        assert msg.content == "plain text"

    @pytest.mark.parametrize(
        "raw",
        [
            "no prefix at all",
            "[I2I:QUERY alice -> bob — hi",
            "[I2I:QUERY] alice bob — hi",
            "[I2I:QUERY] alice -> bob",
        ],
    )
    def test_parse_message_rejects_malformed_input(self, raw):
        with pytest.raises(ValueError):
            I2IProtocol.parse_message(raw)


class TestSerialization:
    def test_serialize_produces_json(self):
        msg = I2IProtocol.format_message("alice", "bob", "QUERY", "hello")
        raw = I2IProtocol.serialize(msg)
        assert json.loads(raw)["sender"] == "alice"

    def test_deserialize_round_trips(self):
        msg = I2IProtocol.format_message("alice", "bob", "QUERY", "hello")
        back = I2IProtocol.deserialize(I2IProtocol.serialize(msg))
        assert back.sender == msg.sender
        assert back.recipient == msg.recipient
        assert back.msg_type == msg.msg_type
        assert back.content == msg.content
        assert back.priority == msg.priority

    def test_deserialize_rejects_invalid_json(self):
        with pytest.raises(ValueError):
            I2IProtocol.deserialize("{not json")

    def test_deserialize_rejects_missing_fields(self):
        with pytest.raises(ValueError):
            I2IProtocol.deserialize('{"sender": "alice"}')


class TestValidation:
    def test_a_full_message_validates(self):
        msg = I2IMessage("alice", "bob", "QUERY", "hello")
        assert I2IProtocol.validate(msg) is True

    @pytest.mark.parametrize("field", ["sender", "recipient", "msg_type", "content"])
    def test_an_empty_field_fails_validation(self, field):
        values = {"sender": "alice", "recipient": "bob", "msg_type": "QUERY", "content": "hi"}
        values[field] = "   "
        msg = I2IMessage(**values)
        assert I2IProtocol.validate(msg) is False


class TestPriorityGate:
    def test_p0_passes_a_p1_threshold(self):
        msg = I2IMessage("a", "b", "QUERY", "hi", priority="P0")
        assert I2IProtocol.priority_gate(msg, "P1") is True

    def test_p2_fails_a_p1_threshold(self):
        msg = I2IMessage("a", "b", "QUERY", "hi", priority="P2")
        assert I2IProtocol.priority_gate(msg, "P1") is False

    def test_p2_passes_the_default_threshold(self):
        msg = I2IMessage("a", "b", "QUERY", "hi", priority="P2")
        assert I2IProtocol.priority_gate(msg) is True


class TestTrustRouter:
    def test_add_and_get_trust(self):
        router = TrustRouter()
        router.add_trust("alice", 0.8)
        assert router.get_trust("alice") == 0.8

    def test_an_unknown_agent_has_no_trust(self):
        assert TrustRouter().get_trust("nobody") == 0.0

    def test_trust_must_be_in_range(self):
        router = TrustRouter()
        with pytest.raises(ValueError):
            router.add_trust("alice", 1.5)
        with pytest.raises(ValueError):
            router.add_trust("alice", -0.1)

    def test_route_picks_the_most_trusted(self):
        router = TrustRouter()
        router.add_trust("alice", 0.4)
        router.add_trust("bob", 0.9)
        msg = I2IMessage("a", "b", "QUERY", "hi")
        assert router.route(msg, ["alice", "bob"]) == "bob"

    def test_route_returns_none_with_no_candidates(self):
        router = TrustRouter()
        router.add_trust("alice", 0.9)
        msg = I2IMessage("a", "b", "QUERY", "hi")
        assert router.route(msg, []) is None

    def test_route_returns_none_when_nobody_is_trusted(self):
        router = TrustRouter()
        msg = I2IMessage("a", "b", "QUERY", "hi")
        assert router.route(msg, ["alice"]) is None

    def test_is_trusted_uses_the_threshold(self):
        router = TrustRouter()
        router.add_trust("alice", 0.3)
        assert router.is_trusted("alice", 0.3) is True
        assert router.is_trusted("alice", 0.4) is False

    def test_stats_on_an_empty_table(self):
        stats = TrustRouter().stats()
        assert stats["count"] == 0
        assert stats["average_trust"] == 0.0

    def test_stats_over_a_populated_table(self):
        router = TrustRouter()
        router.add_trust("alice", 0.4)
        router.add_trust("bob", 0.8)
        stats = router.stats()
        assert stats["count"] == 2
        assert stats["max_trust"] == 0.8
        assert stats["min_trust"] == 0.4
        assert stats["average_trust"] == pytest.approx(0.6)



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
