"""Turn a Grasshopper issue folder into the delivery site.

    python build.py <issue_dir> [--site <site_dir>] [--no-pdf]

Input  : <issue_dir>/issue.json (see ../docs/issue-format.md)
Output : <site>/<project>/<issue>/public/      marking plans (HTML + PDF)
         <site>/<project>/<issue>/restricted/  cutting list (HTML + PDF + XLSX)
         <site>/<project>/<issue>/qa.html      rule checks
         <site>/index.html                     the page people land on
Grasshopper only supplies numbers and coordinates; all layout lives here.
"""
import argparse
import datetime
import json
import math
import pathlib
import shutil
import subprocess
import sys

import jinja2
import openpyxl
from openpyxl.styles import Alignment, Font, PatternFill

HERE = pathlib.Path(__file__).parent
CHROME = [
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
]
SCALES = [50, 100, 200, 250, 500, 1000]
PAPER_W, PAPER_H = 841.0, 594.0      # A1 landscape, mm
DRAW_W, DRAW_H = 800.0, 470.0        # drawing area inside the border, mm
SECTION_SCALE = 50                   # preferred scale of the section sheets (labels stay readable)
SECTION_SCALES = (50, 75, 100)       # tried in order: the first at which the longest sheet leaves room on the page


def load(issue_dir):
    return json.loads((pathlib.Path(issue_dir) / "issue.json").read_text(encoding="utf-8"))


# ---------------------------------------------------------------- data

def assign_types(issue):
    """Taper types: sheets in one zone share a type when length, End 1 and End 2 all agree within tol."""
    tol = issue["rules"]["type_tolerance_mm"]
    types = {}  # zone -> list of representative dicts
    for s in issue["sheets"]:
        reps = types.setdefault(s["zone"], [])
        for r in reps:
            if (abs(r["length_mm"] - s["length_mm"]) <= tol and abs(r["w1_mm"] - s["w1_mm"]) <= tol
                    and abs(r["w2_mm"] - s["w2_mm"]) <= tol):
                s["type"] = r["type"]
                r["qty"] += 1
                break
        else:
            s["type"] = f"T{s['zone']}{len(reps) + 1:02d}"
            reps.append({"type": s["type"], "length_mm": s["length_mm"], "w1_mm": s["w1_mm"],
                         "w2_mm": s["w2_mm"], "qty": 1})
        s["tag"] = f"{s['id']}-{s['type']}"
    spacing = issue["rules"]["clip_spacing_mm"]
    for s in issue["sheets"]:
        s["clips"] = math.ceil(s["length_mm"] / spacing)
    cut_types = []
    for z in issue["zones"]:
        for r in types.get(z["id"], []):
            r["zone"] = z["id"]
            r["clips_each"] = math.ceil(r["length_mm"] / spacing)
            r["clips_total"] = r["clips_each"] * r["qty"]
            cut_types.append(r)
    return cut_types


def guide_edges(issue):
    """Interim rafter guide lines. A guide sits on the seam shared by two neighbouring zones: the first seam of the
    zone after it and the last seam of the zone before it. Returns {sheet id: [(guide id, 0|1 = which seam of that sheet)]}."""
    out = {}
    for g in issue.get("guides", []):
        for zone, pick, k in ((g["before"], 0, 0), (g["after"], -1, 1)):
            sh = [s for s in issue["sheets"] if s["zone"] == zone]
            if sh:
                out.setdefault(sh[pick]["id"], []).append((g["id"], k))
    return out


def qa(issue):
    rules = issue["rules"]
    mx, mn = rules["max_width_mm"], rules["min_width_mm"]
    checks, fails = [], []
    for s in issue["sheets"]:
        for end, w in (("End 1", s["w1_mm"]), ("End 2", s["w2_mm"])):
            if w > mx:
                fails.append((s["id"], f"{end} width {w:.1f} exceeds max {mx:.0f}"))
            if w < mn:
                fails.append((s["id"], f"{end} width {w:.1f} below min {mn:.0f}"))
        if s["length_mm"] <= 0:
            fails.append((s["id"], "non-positive length"))
    ids = [s["id"] for s in issue["sheets"]]
    if len(ids) != len(set(ids)):
        fails.append(("-", "duplicate sheet ids"))
    checks.append(("Maximum width", f"<= {mx:.0f} mm", "pass" if not any("exceeds" in m for _, m in fails) else "FAIL"))
    checks.append(("Minimum width", f">= {mn:.0f} mm", "pass" if not any("below" in m for _, m in fails) else "FAIL"))
    checks.append(("Unique sheet ids", f"{len(ids)} sheets", "pass" if len(ids) == len(set(ids)) else "FAIL"))
    # rules that need roof context are not testable from the sheet table alone
    pending = ["50 mm past apex purlins", "50 mm minimum into gutter"]
    return {"checks": checks, "fails": fails, "pending": pending, "ok": not fails}


# ---------------------------------------------------------------- svg

def zone_svg(issue, zone, scale, sheets=None, labels=True, chunks=None):
    """Exact-scale SVG of `sheets` (default: the whole zone). `chunks` = [(n, [sheets])] draws the key-plan overlay."""
    if sheets is None:
        sheets = [s for s in issue["sheets"] if s["zone"] == zone["id"]]
    pts = [p for s in sheets for p in s["end1"] + s["end2"]]
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    pad = 2500.0
    x0, x1, y0, y1 = min(xs) - pad, max(xs) + pad, min(ys) - pad, max(ys) + pad
    w, h = x1 - x0, y1 - y0
    fx = lambda x: round(x - x0, 1)
    fy = lambda y: round(y1 - y, 1)          # flip: model Y up, SVG Y down
    fs = 2.2 * scale                          # 2.2 mm text on paper
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{w / scale:.1f}mm" height="{h / scale:.1f}mm" '
           f'viewBox="0 0 {w:.1f} {h:.1f}" class="zone-svg">']
    for s in sheets:
        (a1, b1), (a2, b2) = s["end1"], s["end2"]
        poly = " ".join(f"{fx(p[0])},{fy(p[1])}" for p in (a1, b1, b2, a2))
        out.append(f'<polygon class="sheet" data-id="{s["id"]}" points="{poly}"/>')
    for s in sheets:
        (a1, b1), (a2, b2) = s["end1"], s["end2"]
        out.append(f'<line class="end1" x1="{fx(a1[0])}" y1="{fy(a1[1])}" x2="{fx(b1[0])}" y2="{fy(b1[1])}"/>')
        out.append(f'<line class="end2" x1="{fx(a2[0])}" y1="{fy(a2[1])}" x2="{fx(b2[0])}" y2="{fy(b2[1])}"/>')
    gedges = guide_edges(issue)
    for s in sheets:
        for gid, k in gedges.get(s["id"], []):
            (a1, b1), (a2, b2) = s["end1"], s["end2"]
            p, q = ((a1, a2) if k == 0 else (b1, b2))
            out.append(f'<line class="guide" x1="{fx(p[0])}" y1="{fy(p[1])}" x2="{fx(q[0])}" y2="{fy(q[1])}"/>')
            dx, dy = q[0] - p[0], q[1] - p[1]
            ang = math.degrees(math.atan2(-dy, dx))
            flip = ang > 90 or ang < -90
            mx, my = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
            out.append(f'<text class="glbl" font-size="{fs * 1.5:.0f}" text-anchor="middle" '
                       f'transform="translate({fx(mx)},{fy(my)}) rotate({ang + 180 if flip else ang:.2f}) translate(0,{-fs * 0.5:.0f})">'
                       f'{gid} guide - SHS150 top of steel</text>')
    for n, cs in (chunks or []):
        cx = sum(p[0] for s in cs for p in s["end1"] + s["end2"]) / (4 * len(cs))
        cy = sum(p[1] for s in cs for p in s["end1"] + s["end2"]) / (4 * len(cs))
        shade = "#f3f3f3" if n % 2 else "#dcdcdc"
        for s in cs:
            (a1, b1), (a2, b2) = s["end1"], s["end2"]
            poly = " ".join(f"{fx(p[0])},{fy(p[1])}" for p in (a1, b1, b2, a2))
            out.insert(1, f'<polygon fill="{shade}" stroke="none" points="{poly}"/>')
        out.append(f'<text class="pg" font-size="{fs * 5:.0f}" text-anchor="middle" '
                   f'transform="translate({fx(cx)},{fy(cy)})">{n}</text>')
    for s in (sheets if labels else []):
        (a1, b1), (a2, b2) = s["end1"], s["end2"]
        m1 = [(a1[0] + b1[0]) / 2, (a1[1] + b1[1]) / 2]
        m2 = [(a2[0] + b2[0]) / 2, (a2[1] + b2[1]) / 2]
        dx, dy = m2[0] - m1[0], m2[1] - m1[1]
        ang = math.degrees(math.atan2(-dy, dx))             # SVG angle of the End1 -> End2 direction
        d = math.hypot(dx, dy) or 1
        gap = 0.8 * scale
        lx, ly = m2[0] + dx / d * gap, m2[1] + dy / d * gap
        flip = ang > 90 or ang < -90
        rot = ang + 180 if flip else ang
        anchor = "end" if flip else "start"
        out.append(f'<text class="lbl" font-size="{fs:.0f}" text-anchor="{anchor}" '
                   f'transform="translate({fx(lx)},{fy(ly)}) rotate({rot:.2f})">{s["tag"]}</text>')
    out.append("</svg>")
    return "\n".join(out), w, h


def pick_scale(issue, zone):
    sheets = [s for s in issue["sheets"] if s["zone"] == zone["id"]]
    pts = [p for s in sheets for p in s["end1"] + s["end2"]]
    w = max(p[0] for p in pts) - min(p[0] for p in pts) + 5000
    h = max(p[1] for p in pts) - min(p[1] for p in pts) + 5000
    for sc in SCALES:
        if w / sc <= DRAW_W and h / sc <= DRAW_H:
            return sc
    return SCALES[-1]


def bbox(sheets, pad=2500.0):
    pts = [p for s in sheets for p in s["end1"] + s["end2"]]
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    return max(xs) - min(xs) + 2 * pad, max(ys) - min(ys) + 2 * pad


def chunk_sheets(sheets, scale):
    """Greedy: consecutive sheets until the next one would no longer fit on a page at `scale`."""
    chunks, cur = [], []
    for s in sheets:
        w, h = bbox(cur + [s])
        if cur and (w / scale > DRAW_W or h / scale > DRAW_H):
            chunks.append(cur)
            cur = []
        cur.append(s)
    if cur:
        chunks.append(cur)
    return chunks


def zone_pages(issue, zone):
    sheets = [s for s in issue["sheets"] if s["zone"] == zone["id"]]
    full = pick_scale(issue, zone)
    types = len({s["type"] for s in sheets})
    widest = max(bbox([s])[0] for s in sheets)
    sec = next((k for k in SECTION_SCALES if widest / k <= DRAW_W * 0.85), SECTION_SCALES[-1])
    if full <= sec:
        svg, _, _ = zone_svg(issue, zone, full, sheets)
        return [dict(kind="plan", svg=svg, scale=full, title=f"Roof zone {zone['id']} - marking plan",
                     sub=zone["name"], count=len(sheets), types=types)]
    chunks = chunk_sheets(sheets, sec)
    numbered = list(enumerate(chunks, 1))
    pages = []
    svg, _, _ = zone_svg(issue, zone, full, sheets, labels=False, chunks=numbered)
    pages.append(dict(kind="key", svg=svg, scale=full, title=f"Roof zone {zone['id']} - key plan",
                      sub=f"{zone['name']} - {len(chunks)} section sheets, numbered as shown",
                      count=len(sheets), types=types))
    for n, cs in numbered:
        svg, _, _ = zone_svg(issue, zone, sec, cs)
        pages.append(dict(kind="section", svg=svg, scale=sec,
                          title=f"Roof zone {zone['id']} - section {n} of {len(chunks)}",
                          sub=f"{zone['name']} - sheets {cs[0]['id']} to {cs[-1]['id']}",
                          count=len(cs), types=len({s['type'] for s in cs})))
    return pages


# ---------------------------------------------------------------- outputs

def write_xlsx(path, issue, cut_types):
    wb = openpyxl.Workbook()
    head = Font(bold=True, color="FFFFFF")
    fill = PatternFill("solid", fgColor="000000")

    def sheet(ws, title, header, rows, widths):
        ws.title = title
        ws.append(header)
        for c in ws[1]:
            c.font, c.fill, c.alignment = head, fill, Alignment(horizontal="center")
        for r in rows:
            ws.append(r)
        for i, w in enumerate(widths, 1):
            ws.column_dimensions[openpyxl.utils.get_column_letter(i)].width = w
        ws.freeze_panes = "A2"

    ws = wb.active
    sheet(ws, "Cut Types", ["Cut Type", "Zone", "Qty", "Length (mm)", "End 1 Width (mm)", "End 2 Width (mm)",
                            "Clips each", "Clips total"],
          [[t["type"], t["zone"], t["qty"], round(t["length_mm"]), round(t["w1_mm"]), round(t["w2_mm"]),
            t["clips_each"], t["clips_total"]] for t in cut_types],
          [12, 8, 8, 14, 18, 18, 12, 12])
    sheet(wb.create_sheet(), "Sheet Schedule", ["Sheet", "Zone", "Cut Type", "Length (mm)", "End 1 Width (mm)",
                                                "End 2 Width (mm)", "Clips"],
          [[s["id"], s["zone"], s["type"], round(s["length_mm"]), round(s["w1_mm"]), round(s["w2_mm"]), s["clips"]]
           for s in issue["sheets"]], [10, 8, 12, 14, 18, 18, 8])
    p = issue["project"]
    sheet(wb.create_sheet(), "Summary", ["Item", "Value"],
          [["Project", p["name"]], ["Issue", issue["issue"]["id"]], ["Date", issue["issue"]["date"]],
           ["Product", issue["product"]], ["Sheets", len(issue["sheets"])], ["Cut types", len(cut_types)],
           ["Clips (total)", sum(t["clips_total"] for t in cut_types)],
           ["Clip spacing (mm)", issue["rules"]["clip_spacing_mm"]],
           ["Max / min width (mm)", f'{issue["rules"]["max_width_mm"]:.0f} / {issue["rules"]["min_width_mm"]:.0f}']],
          [24, 40])
    if issue.get("synthetic"):
        wb["Summary"].append(["WARNING", "SYNTHETIC TEST DATA - NOT FOR USE"])
    wb.save(path)


def html_to_pdf(html_path, pdf_path):
    chrome = next((c for c in CHROME if pathlib.Path(c).exists()), None)
    if not chrome:
        print("  no Chrome/Edge found - skipping PDF")
        return False
    cmd = [chrome, "--headless=new", "--disable-gpu", "--no-pdf-header-footer",
           f"--print-to-pdf={pathlib.Path(pdf_path).resolve()}", html_path.resolve().as_uri()]
    subprocess.run(cmd, check=False, capture_output=True, timeout=180)
    return pathlib.Path(pdf_path).exists()


def build_3d(root, issue, site):
    """3D page: the roof sheets from their corner points (issue.json 'geo'), plus the IFC steel if it is in site/viewer."""
    sheets = [s for s in issue["sheets"] if s.get("geo") and len(s["geo"]) == 12]
    if not sheets:
        return False
    viewer = pathlib.Path(site) / "viewer"
    meta_p, tos_p = viewer / "amphitheatre.json", HERE.parent / "ifc" / "amphitheatre-tos.json"
    off = [0.0, 0.0, 0.0]
    if meta_p.exists() and tos_p.exists():
        ctr = json.loads(meta_p.read_text(encoding="utf-8")).get("_ctr_m")
        org = json.loads(tos_p.read_text(encoding="utf-8"))["origin_mm"]
        if ctr:
            off = [org[i] / 1000.0 - ctr[i] for i in range(3)]
    rows = [[s["id"], s["zone"]] + [round(v, 1) for v in s["geo"]] for s in sheets]
    byid = {s["id"]: s for s in sheets}
    guides = []                    # [guide id, x1,y1,z1, x2,y2,z2]: the shared seam, End 1 corner to End 2 corner
    for sid, lst in guide_edges(issue).items():
        g = byid.get(sid, {}).get("geo")
        for gid, k in lst:
            if g and not any(x[0] == gid for x in guides):
                guides.append([gid] + [round(v, 1) for v in (g[0:3] + g[6:9] if k == 0 else g[3:6] + g[9:12])])
    html = (HERE / "templates" / "model3d.html").read_text(encoding="utf-8")
    html = (html.replace("__TITLE__", issue["project"]["name"]).replace("__SUB__", "Issue %s - %s" % (issue["issue"]["id"], issue["issue"]["date"]))
            .replace("__SHEETS__", json.dumps(rows, separators=(",", ":"))).replace("__OFFSET__", json.dumps(off))
            .replace("__GUIDES__", json.dumps(guides, separators=(",", ":"))).replace("__NGUIDES__", str(len(guides))))
    (root / "public" / "3d-model.html").write_text(html, encoding="utf-8")
    d3 = root / "public" / "3d"
    d3.mkdir(exist_ok=True)
    if (viewer / "lib").exists():
        shutil.copytree(viewer / "lib", d3 / "lib")
    for f in ("amphitheatre.glb", "amphitheatre.json", "amphitheatre-elements.json"):
        if (viewer / f).exists() and off != [0.0, 0.0, 0.0]:
            shutil.copy2(viewer / f, d3 / f)
    return True


def build(issue_dir, site, pdf=True):
    issue = load(issue_dir)
    cut_types = assign_types(issue)
    report = qa(issue)
    env = jinja2.Environment(loader=jinja2.FileSystemLoader(HERE / "templates"), autoescape=True)
    proj, iss = issue["project"]["code"], issue["issue"]["id"]
    root = pathlib.Path(site) / proj / iss
    if root.exists():
        shutil.rmtree(root)
    (root / "public").mkdir(parents=True)
    (root / "restricted").mkdir()

    zones = []
    for z in issue["zones"]:
        pages = zone_pages(issue, z)
        zones.append({**z, "pages": pages})
    all_pages = [(z, pg) for z in zones for pg in z["pages"]]
    for i, (_, pg) in enumerate(all_pages, 1):
        pg["no"], pg["of"] = i, len(all_pages)

    ctx = dict(issue=issue, project=issue["project"], iss=issue["issue"], zones=zones,
               all_pages=all_pages, cut_types=cut_types, qa=report, paper_w=PAPER_W, paper_h=PAPER_H,
               built=datetime.datetime.now().strftime("%Y-%m-%d %H:%M"))
    files = {}
    jobs = [("public/marking-plans.html", "marking_plan.html.j2"),
            ("restricted/cutting-list.html", "cutting_list.html.j2"),
            ("qa.html", "qa.html.j2")]
    for rel, tpl in jobs:
        (root / rel).write_text(env.get_template(tpl).render(**ctx), encoding="utf-8")
        files[rel] = True
    write_xlsx(root / "restricted" / "cutting-list.xlsx", issue, cut_types)
    (root / "issue.json").write_text(json.dumps(issue, indent=1), encoding="utf-8")
    if build_3d(root, issue, site):
        print("  3D model: public/3d-model.html")
    if pdf:
        for rel in ("public/marking-plans", "restricted/cutting-list"):
            ok = html_to_pdf(root / f"{rel}.html", root / f"{rel}.pdf")
            print(f"  pdf {rel}.pdf: {'ok' if ok else 'FAILED'}")
    build_index(pathlib.Path(site), env)
    print(f"built {root}  sheets={len(issue['sheets'])} types={len(cut_types)} qa={'PASS' if report['ok'] else 'FAIL'}")
    return report["ok"]


def build_index(site, env):
    projects = []
    for pdir in sorted(p for p in site.iterdir() if p.is_dir()):
        issues = []
        for idir in sorted((i for i in pdir.iterdir() if i.is_dir() and (i / "issue.json").exists()), reverse=True):
            data = json.loads((idir / "issue.json").read_text(encoding="utf-8"))
            issues.append({"id": idir.name, "date": data["issue"]["date"], "note": data["issue"].get("note", ""),
                           "synthetic": data.get("synthetic", False), "sheets": len(data["sheets"]),
                           "path": f"{pdir.name}/{idir.name}",
                           "has_pdf": (idir / "public" / "marking-plans.pdf").exists(),
                           "has_3d": (idir / "public" / "3d-model.html").exists()})
        if issues:      # folders without issues (for example the 3D viewer) are not projects
            projects.append({"code": pdir.name, "name": data["project"]["name"], "issues": issues})
    (site / "index.html").write_text(env.get_template("index.html.j2").render(projects=projects), encoding="utf-8")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("issue_dir")
    ap.add_argument("--site", default=str(HERE.parent / "site"))
    ap.add_argument("--no-pdf", action="store_true")
    a = ap.parse_args()
    sys.exit(0 if build(a.issue_dir, a.site, pdf=not a.no_pdf) else 2)
