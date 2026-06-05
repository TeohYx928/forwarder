"""
Searates spec-knowledge builder (demo mode).

Reads fowarder/searates/spec_url.xlsx (the section -> OpenAPI spec-URL index),
fetches every OpenAPI spec live from https://docs.searates.com, extracts each
endpoint's request + response BODY (example first, schema-derived sample as
fallback), and writes a styled Excel knowledge workbook to
fowarder/searates/output/.

No API key required -- the OpenAPI specs at docs.searates.com are public.
This is what `python -m fowarder.searates.client --demo` now runs.

ASCII-only output (Windows cp1252 console): use -> and | , no Unicode.
"""

import json
import os
from datetime import datetime

import requests
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter

_THIS_DIR    = os.path.dirname(os.path.abspath(__file__))
_SPEC_XLSX   = os.path.join(_THIS_DIR, "spec_url.xlsx")
_OUTPUT_DIR  = os.path.join(_THIS_DIR, "output")
_SPEC_BASE   = "https://docs.searates.com"

_HTTP_METHODS = ("get", "post", "put", "delete", "patch")
_MAX_CELL     = 30000   # openpyxl hard limit 32767; leave headroom + truncation note

# ---------------------------------------------------------------------------
# STYLES  (mirrors fowarder/excel_gen.py vocabulary)
# ---------------------------------------------------------------------------
FILL_HEADER  = PatternFill(start_color="1F4E79", end_color="1F4E79", fill_type="solid")
FILL_SECTION = PatternFill(start_color="BDD7EE", end_color="BDD7EE", fill_type="solid")
FILL_ALT     = PatternFill(start_color="DCE6F1", end_color="DCE6F1", fill_type="solid")
FILL_NONE    = PatternFill(fill_type=None)

FONT_HEADER  = Font(bold=True, color="FFFFFF", size=10)
FONT_TITLE   = Font(bold=True, color="1F4E79", size=14)
FONT_LINK    = Font(color="1F4E79", underline="single", size=10)
FONT_MONO    = Font(name="Consolas", size=9)
FONT_DEFAULT = Font(size=10)

ALIGN_HEADER = Alignment(horizontal="center", vertical="center", wrap_text=True)
ALIGN_TOP    = Alignment(vertical="top", wrap_text=True)
ALIGN_TOP_L  = Alignment(horizontal="left", vertical="top", wrap_text=True)


# ---------------------------------------------------------------------------
# SPEC INDEX  (read spec_url.xlsx)
# ---------------------------------------------------------------------------

def read_spec_index(xlsx_path=_SPEC_XLSX):
    """
    Parse spec_url.xlsx -> list of {section, endpoints, spec_path}.
    Skips the header row and the trailing 'Total' summary row.
    """
    from openpyxl import load_workbook
    wb = load_workbook(xlsx_path, data_only=True, read_only=True)
    ws = wb.active
    rows = []
    for section, endpoints, spec_path in ws.iter_rows(values_only=True):
        if section is None or section == "Section":
            continue
        if str(section).strip().lower() == "total":
            continue
        if not spec_path or not str(spec_path).startswith("/spec/"):
            continue
        rows.append({
            "section":   str(section).strip(),
            "endpoints": int(endpoints) if isinstance(endpoints, (int, float)) else None,
            "spec_path": str(spec_path).strip(),
        })
    wb.close()
    return rows


# ---------------------------------------------------------------------------
# OPENAPI PARSING
# ---------------------------------------------------------------------------

def _resolve_ref(ref, root):
    """Resolve a local '#/a/b/c' JSON pointer against the spec root."""
    if not isinstance(ref, str) or not ref.startswith("#/"):
        return None
    node = root
    for part in ref[2:].split("/"):
        part = part.replace("~1", "/").replace("~0", "~")
        if isinstance(node, dict) and part in node:
            node = node[part]
        else:
            return None
    return node


def _schema_to_sample(schema, root, depth=0, seen=None):
    """
    Build a representative sample value from a JSON Schema node.
    Resolves $ref, honours 'example'/'default'/'enum', recurses objects/arrays.
    Depth-limited and ref-cycle guarded.
    """
    if schema is None or depth > 6:
        return None
    seen = seen or set()

    if "$ref" in schema:
        ref = schema["$ref"]
        if ref in seen:
            return {}
        seen = seen | {ref}
        resolved = _resolve_ref(ref, root)
        return _schema_to_sample(resolved, root, depth + 1, seen)

    # composition keywords -> use first branch
    for key in ("allOf", "oneOf", "anyOf"):
        if key in schema and isinstance(schema[key], list) and schema[key]:
            return _schema_to_sample(schema[key][0], root, depth + 1, seen)

    if "example" in schema:
        return schema["example"]
    if "default" in schema:
        return schema["default"]
    if "enum" in schema and schema["enum"]:
        return schema["enum"][0]

    t = schema.get("type")
    if isinstance(t, list):
        t = next((x for x in t if x != "null"), t[0]) if t else None

    if t == "object" or "properties" in schema:
        out = {}
        for name, sub in (schema.get("properties") or {}).items():
            out[name] = _schema_to_sample(sub, root, depth + 1, seen)
        return out
    if t == "array":
        item = _schema_to_sample(schema.get("items"), root, depth + 1, seen)
        return [item] if item is not None else []
    if t == "string":
        fmt = schema.get("format")
        return {"date": "2026-01-01", "date-time": "2026-01-01T00:00:00Z"}.get(fmt, "string")
    if t == "integer":
        return 0
    if t == "number":
        return 0.0
    if t == "boolean":
        return False
    return None


def _extract_body(content_obj, root):
    """
    From an OpenAPI content map {ctype: {...}}, return (sample_value, source_tag).
    Priority: examples (named) -> example -> schema-derived sample.
    """
    if not isinstance(content_obj, dict):
        return None, "none"
    # pick application/json if present, else first content type
    co = content_obj.get("application/json")
    if co is None and content_obj:
        co = next(iter(content_obj.values()))
    if not isinstance(co, dict):
        return None, "none"

    examples = co.get("examples")
    if isinstance(examples, dict) and examples:
        first = next(iter(examples.values()))
        if isinstance(first, dict) and "$ref" in first:
            first = _resolve_ref(first["$ref"], root) or {}
        if isinstance(first, dict) and "value" in first:
            return first["value"], "example"
        return first, "example"

    if "example" in co:
        return co["example"], "example"

    schema = co.get("schema")
    if schema is not None:
        return _schema_to_sample(schema, root, 0, set()), "schema"

    return None, "none"


def _summarize_params(parameters, root):
    """One-line 'name(in,required); ...' summary of an operation's parameters."""
    if not parameters:
        return ""
    parts = []
    for p in parameters:
        if isinstance(p, dict) and "$ref" in p:
            p = _resolve_ref(p["$ref"], root) or {}
        if not isinstance(p, dict):
            continue
        name = p.get("name", "?")
        loc  = p.get("in", "?")
        req  = "*" if p.get("required") else ""
        parts.append(f"{name}{req}({loc})")
    return "; ".join(parts)


def extract_endpoints(spec):
    """
    Walk an OpenAPI spec -> list of endpoint knowledge dicts:
      method, path, summary, params, request (sample|None),
      responses: [{code, body, source}]
    """
    root = spec
    out = []
    for path, ops in (spec.get("paths") or {}).items():
        if not isinstance(ops, dict):
            continue
        shared_params = ops.get("parameters", [])
        for method, op in ops.items():
            if method.lower() not in _HTTP_METHODS or not isinstance(op, dict):
                continue
            params = (shared_params or []) + (op.get("parameters") or [])
            req_body, _ = _extract_body((op.get("requestBody") or {}).get("content"), root)
            responses = []
            for code, resp in (op.get("responses") or {}).items():
                if isinstance(resp, dict) and "$ref" in resp:
                    resp = _resolve_ref(resp["$ref"], root) or {}
                body, source = _extract_body((resp or {}).get("content"), root)
                responses.append({
                    "code":   str(code),
                    "desc":   (resp or {}).get("description", ""),
                    "body":   body,
                    "source": source,
                })
            out.append({
                "method":   method.upper(),
                "path":     path,
                "summary":  op.get("summary") or op.get("operationId") or "",
                "params":   _summarize_params(params, root),
                "request":  req_body,
                "responses": responses,
            })
    return out


# ---------------------------------------------------------------------------
# BUILD KNOWLEDGE  (fetch all specs live)
# ---------------------------------------------------------------------------

def build_knowledge(xlsx_path=_SPEC_XLSX):
    """
    Read the spec index, fetch each spec live, extract endpoints.
    Returns list of {section, endpoints_declared, spec_path, url, ok, error,
                     title, version, endpoints: [...]}.
    """
    index = read_spec_index(xlsx_path)
    print(f"  [searates] spec index: {len(index)} sections from {os.path.basename(xlsx_path)}")
    knowledge = []
    for entry in index:
        url = _SPEC_BASE + entry["spec_path"]
        rec = {
            "section":            entry["section"],
            "endpoints_declared": entry["endpoints"],
            "spec_path":          entry["spec_path"],
            "url":                url,
            "ok":                 False,
            "error":              "",
            "title":              "",
            "version":            "",
            "endpoints":          [],
        }
        try:
            resp = requests.get(url, timeout=30)
            resp.raise_for_status()
            spec = resp.json()
        except Exception as e:
            rec["error"] = str(e)
            print(f"  [searates] {entry['section']:<24} -> FETCH FAIL: {e}")
            knowledge.append(rec)
            continue
        info = spec.get("info") or {}
        rec["title"]     = info.get("title", "")
        rec["version"]   = info.get("version", "")
        rec["endpoints"] = extract_endpoints(spec)
        rec["ok"]        = True
        print(f"  [searates] {entry['section']:<24} -> {len(rec['endpoints'])} endpoints")
        knowledge.append(rec)
    return knowledge


# ---------------------------------------------------------------------------
# EXCEL OUTPUT
# ---------------------------------------------------------------------------

def _clip(text):
    """JSON-dump a value to a wrapped string, clipped to Excel's cell limit."""
    if text is None:
        return ""
    if not isinstance(text, str):
        text = json.dumps(text, indent=2, ensure_ascii=False, default=str)
    if len(text) > _MAX_CELL:
        text = text[:_MAX_CELL] + "\n... [truncated]"
    return text


def _safe_sheet_title(name, used):
    """Excel sheet titles: <=31 chars, no \\ / ? * [ ] : , unique."""
    for ch in '\\/?*[]:':
        name = name.replace(ch, "-")
    name = name[:31].strip() or "Sheet"
    base, n = name, 1
    while name.lower() in used:
        suffix = f"~{n}"
        name = base[:31 - len(suffix)] + suffix
        n += 1
    used.add(name.lower())
    return name


_INDEX_HEADERS   = ["Section", "Endpoints", "Spec URL", "Status", "API Title", "Version"]
_ENDPOINT_HEADERS = ["Method", "Path", "Summary", "Parameters",
                     "Request Body", "Resp Code", "Body Source", "Response Body"]


def generate_excel(knowledge, output_path):
    """Write the knowledge workbook: an Index sheet + one sheet per section."""
    generated_at = datetime.now().strftime("%Y-%m-%d %H:%M")
    wb = Workbook()
    used_titles = set()

    # --- Index sheet -------------------------------------------------------
    idx = wb.active
    idx.title = _safe_sheet_title("Index", used_titles)

    title_cell = idx.cell(row=1, column=1,
                          value=f"Searates API Spec Knowledge  |  generated {generated_at}")
    title_cell.font = FONT_TITLE
    idx.merge_cells(start_row=1, start_column=1, end_row=1, end_column=len(_INDEX_HEADERS))
    idx.row_dimensions[1].height = 24

    for col, name in enumerate(_INDEX_HEADERS, start=1):
        c = idx.cell(row=2, column=col, value=name)
        c.font, c.fill, c.alignment = FONT_HEADER, FILL_HEADER, ALIGN_HEADER

    # one section sheet per record; index row links to it
    section_sheets = []
    for rec in knowledge:
        title = _safe_sheet_title(rec["section"], used_titles)
        section_sheets.append((rec, title))

    r = 3
    for rec, sheet_title in section_sheets:
        status = "OK" if rec["ok"] else f"FAIL: {rec['error']}"
        n_ep = len(rec["endpoints"]) if rec["ok"] else (rec["endpoints_declared"] or 0)
        vals = [rec["section"], n_ep, rec["url"], status, rec["title"], rec["version"]]
        for col, v in enumerate(vals, start=1):
            c = idx.cell(row=r, column=col, value=v)
            c.font = FONT_DEFAULT
            c.fill = FILL_ALT if r % 2 == 0 else FILL_NONE
            c.alignment = ALIGN_TOP_L
        # clickable in-workbook link on the Section cell
        if rec["ok"]:
            link_cell = idx.cell(row=r, column=1)
            link_cell.hyperlink = f"#'{sheet_title}'!A1"
            link_cell.font = FONT_LINK
        r += 1

    for col, w in {1: 26, 2: 11, 3: 48, 4: 30, 5: 30, 6: 12}.items():
        idx.column_dimensions[get_column_letter(col)].width = w
    idx.freeze_panes = "A3"

    # --- one sheet per section --------------------------------------------
    for rec, sheet_title in section_sheets:
        ws = wb.create_sheet(title=sheet_title)

        banner = (f"{rec['section']}  |  {rec['title']} v{rec['version']}  |  {rec['url']}"
                  if rec["ok"] else
                  f"{rec['section']}  |  FETCH FAILED: {rec['error']}  |  {rec['url']}")
        bc = ws.cell(row=1, column=1, value=banner)
        bc.font = FONT_TITLE
        ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=len(_ENDPOINT_HEADERS))
        ws.row_dimensions[1].height = 22

        for col, name in enumerate(_ENDPOINT_HEADERS, start=1):
            c = ws.cell(row=2, column=col, value=name)
            c.font, c.fill, c.alignment = FONT_HEADER, FILL_HEADER, ALIGN_HEADER

        row = 3
        for ep in rec["endpoints"]:
            responses = ep["responses"] or [{"code": "", "desc": "", "body": None, "source": "none"}]
            first_resp = True
            for resp in responses:
                vals = [
                    ep["method"]  if first_resp else "",
                    ep["path"]    if first_resp else "",
                    ep["summary"] if first_resp else "",
                    ep["params"]  if first_resp else "",
                    _clip(ep["request"]) if first_resp else "",
                    resp["code"],
                    resp["source"],
                    _clip(resp["body"]),
                ]
                for col, v in enumerate(vals, start=1):
                    c = ws.cell(row=row, column=col, value=v)
                    c.fill = FILL_SECTION if first_resp else (FILL_ALT if row % 2 == 0 else FILL_NONE)
                    # JSON body columns in monospace
                    c.font = FONT_MONO if col in (5, 8) else FONT_DEFAULT
                    c.alignment = ALIGN_TOP_L
                row += 1
                first_resp = False
            # blank separator between endpoints
            row += 1

        for col, w in {1: 9, 2: 34, 3: 34, 4: 30, 5: 46, 6: 11, 7: 12, 8: 70}.items():
            ws.column_dimensions[get_column_letter(col)].width = w
        ws.freeze_panes = "A3"

    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    wb.save(output_path)
    return output_path


# ---------------------------------------------------------------------------
# ENTRY  (called by client._run_demo)
# ---------------------------------------------------------------------------

def run(xlsx_path=_SPEC_XLSX, output_dir=_OUTPUT_DIR):
    """Full demo pipeline: read index -> fetch specs live -> write Excel. Returns path."""
    print()
    print("[DEMO MODE]  Searates API spec knowledge (live OpenAPI fetch, no API key)")
    print(f"             index: {xlsx_path}")
    print(f"             source: {_SPEC_BASE}/spec/*.json")
    knowledge = build_knowledge(xlsx_path)

    stamp = datetime.now().strftime("%Y%m%d_%H%M")
    output_path = os.path.join(output_dir, f"Searates_Spec_Knowledge_{stamp}.xlsx")
    generate_excel(knowledge, output_path)

    ok = sum(1 for r in knowledge if r["ok"])
    total_ep = sum(len(r["endpoints"]) for r in knowledge if r["ok"])
    print()
    print(f"  [searates] sections: {ok}/{len(knowledge)} fetched OK | endpoints: {total_ep}")
    print(f"  [searates] knowledge workbook -> {output_path}")
    return output_path


if __name__ == "__main__":
    run()
