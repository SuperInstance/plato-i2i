# Changelog

## 0.1.1

Rust and Python.

- `parse_message` no longer panics on the `—` separator (Rust).
- The first `—` or `- ` starts the content.
- A message with an empty type, sender, recipient or content is an error.
- `priority_gate` blocks everything when the threshold or the priority is not `P0`, `P1` or `P2`.
