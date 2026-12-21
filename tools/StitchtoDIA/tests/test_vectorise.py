from s2s.vectorise import audit, fix_mask_backdrops, pdf_to_svg


def test_root_size_and_outlined_text(pump_rendered):
    s = pdf_to_svg(pump_rendered.pdf, (1024, 600))
    root = s[:s.index(">", s.index("<svg"))]
    assert 'width="1024"' in root and 'height="600"' in root and "viewBox=" in root
    assert "<text" not in s


def test_mask_backdrop_white_to_black():
    s = ('<mask id="mask_1"><use xlink:href="#mask_1_contents"/></mask>'
         '<g id="mask_1_contents">\n<rect x="0" y="0" width="100%" height="100%" fill="white"/>\n<g/></g>')
    out, n = fix_mask_backdrops(s)
    assert n == 1 and 'fill="black"' in out and 'fill="white"' not in out


def test_backdrop_fix_leaves_other_white_rects():
    s = '<g id="card"><rect x="0" y="0" width="100%" height="100%" fill="white"/></g>'
    assert fix_mask_backdrops(s) == (s, 0)


def test_audit_names_each_forbidden_feature():
    bad = '<svg><style>a{}</style><rect fill="rgba(1,2,3,.5)" filter="url(#f)" mask="url(#m)"/><text>x</text></svg>'
    found = " ".join(audit(bad))
    for k in ("<style", "rgba(", "filter", "mask", "<text"):
        assert k in found
    assert audit('<svg><rect fill="#fff"/></svg>') == []
