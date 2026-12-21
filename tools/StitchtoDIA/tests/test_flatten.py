from s2s.flatten import flatten_masks
from helpers import chromium_png, edge_pixels, first_embedded_png, pct_diff

MASKED = ('<svg xmlns="http://www.w3.org/2000/svg" width="200" height="100" viewBox="0 0 200 100">'
          '<defs><mask id="m"><rect width="200" height="100" fill="black"/>'
          '<circle cx="{cx}" cy="50" r="30" fill="white"/></mask></defs>'
          '<g transform="translate(5 0)"><g mask="url(#m)"><rect width="200" height="100" fill="#00ff00"/></g></g></svg>')


def test_mask_replaced_by_image(browser):
    out, n = flatten_masks(browser, MASKED.format(cx=100), (200, 100))
    assert n == 1 and "mask" not in out and out.count("<image") == 1


def test_flattened_looks_the_same_in_chromium(browser):
    src = MASKED.format(cx=100)
    out, _ = flatten_masks(browser, src, (200, 100))
    assert pct_diff(chromium_png(browser, src, (200, 100)), chromium_png(browser, out, (200, 100))) < 0.5


def test_edge_alpha_zero_after_padding(browser):
    out, _ = flatten_masks(browser, MASKED.format(cx=100), (200, 100))
    assert max(edge_pixels(first_embedded_png(out).getchannel("A"))) == 0


def test_mask_at_canvas_edge_clamps(browser):
    out, n = flatten_masks(browser, MASKED.format(cx=5), (200, 100))
    assert n == 1 and "<image" in out
