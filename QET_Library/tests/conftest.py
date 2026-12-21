import textwrap

import pytest

GOOD = textwrap.dedent("""
brand: Siemens
model: CPU 1214C DC/DC/DC
order_no: 6ES7214-1AG40-0XB0
key: plc_test
names: {en: A, fr: B, de: C}
description: d
supply: 24VDC
source: s
unverified: true
blocks:
  - {id: X10, edge: n, pins: [{name: L+}, {name: M}, {name: L+.OUT, label: L+}]}
  - {id: X12, edge: s, pins: [{name: DQa.0, address: Q0.0}]}
""")


@pytest.fixture
def good_spec(tmp_path):
    from qetlibrary import spec
    p = tmp_path / "good.yaml"
    p.write_text(GOOD, encoding="utf-8")
    return spec.load(str(p))
