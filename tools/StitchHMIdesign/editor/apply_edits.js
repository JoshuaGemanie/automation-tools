// Screen editor: puts a page's edits (edits.json) on the page. The same code runs in the editor and, as a
// <script> at the end of code.html, in every renderer (render.py, stitch2svg, the box measurement), so the
// mock-up, the background SVG and the DIAScreen geometry all see the edits.
//
// edits = {"version": 1, "items": [item, ...]}, one item per element:
//   page element:  {"sel": CSS selector, "dx", "dy" (move, px), "w", "h" (size, px), "hide": true,
//                   "texts": {"<childNodes index>": "new text"}, "border", "radius", "fill", "color", "size"}
//   added:         {"add": "box" | "text", "id": "ed-N", "x", "y", "w", "h", "text", "border", "radius",
//                   "fill", "color", "size", "bold", "mono"}
function applyScreenEdits(doc, edits) {
  var imp = function (el, k, v) { el.style.setProperty(k, v, "important"); };
  var items = (edits && edits.items) || [];
  for (var n = 0; n < items.length; n++) {
    var e = items[n], el;
    if (e.add) {
      el = doc.getElementById(e.id);
      if (!el) {
        el = doc.createElement("div");
        el.id = e.id;
        doc.body.appendChild(el);
      }
      el.className = "ed-add ed-" + e.add;
      el.style.cssText = "position:absolute;box-sizing:border-box;z-index:20;pointer-events:none;margin:0;" +
        "left:" + (e.x || 0) + "px;top:" + (e.y || 0) + "px";
      if (e.w != null) imp(el, "width", e.w + "px");
      if (e.h != null) imp(el, "height", e.h + "px");
      if (e.add === "text") {
        el.textContent = e.text || "";
        imp(el, "white-space", "nowrap");
        imp(el, "line-height", "1.2");
        imp(el, "font-family", e.mono ? "'JetBrains Mono',monospace" : "Inter,sans-serif");
        imp(el, "font-weight", e.bold ? "700" : "500");
        if (e.size == null) imp(el, "font-size", "14px");
        if (e.color == null) imp(el, "color", "#191C1E");
      } else {
        el.textContent = "";
        if (e.border == null) imp(el, "border", "1px solid #C3C5D7");
      }
    } else {
      try { el = doc.querySelector(e.sel); } catch (err) { el = null; }
      if (!el) continue;
      if (e.hide) imp(el, "visibility", "hidden");
      if (e.dx || e.dy) imp(el, "translate", (e.dx || 0) + "px " + (e.dy || 0) + "px");
      if (e.w != null || e.h != null) imp(el, "flex", "0 0 auto");
      if (e.w != null) { imp(el, "width", e.w + "px"); imp(el, "min-width", "0"); imp(el, "max-width", "none"); }
      if (e.h != null) { imp(el, "height", e.h + "px"); imp(el, "min-height", "0"); imp(el, "max-height", "none"); }
      if (e.texts) {
        for (var i in e.texts) {
          var node = el.childNodes[+i];
          if (node && node.nodeType === 3) node.nodeValue = e.texts[i];
        }
      }
    }
    if (e.border != null) imp(el, "border", e.border);
    if (e.radius != null) imp(el, "border-radius", e.radius + "px");
    if (e.fill != null) imp(el, "background", e.fill);
    if (e.color != null) imp(el, "color", e.color);
    if (e.size != null) imp(el, "font-size", e.size + "px");
  }
}
