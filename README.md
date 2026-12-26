# plato-i2i
I2I inter-agent messaging protocol with trust-weighted routing. pip install plato-i2i

## Install

```bash
cargo add plato-i2i
pip install plato-i2i
```

The newest version number: see crates.io, or PyPI for Python.

## Messages

`[I2I:TYPE] sender -> recipient — content`. A `- ` can stand for the dash. All four parts must be non-empty.

`priority_gate` knows `P0`, `P1` and `P2`. Anything else is blocked. The sender name is not authenticated.

## Version history

See [CHANGELOG.md](CHANGELOG.md).

## License

MIT
