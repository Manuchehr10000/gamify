import json
import re
from pathlib import Path

from tests.conftest import staff_headers
from tests.test_tasks import admin  # noqa: F401 (fixture)

# Piece 040: one look, the Marketing Forum site's, and no skins

ROOT = Path(__file__).parents[2]
FRONTEND = ROOT / "frontend" / "src"
CONSOLE = FRONTEND / "components" / "console"
RU = json.loads((FRONTEND / "locales" / "ru.json").read_text("utf-8"))
CSS = (CONSOLE / "console.css").read_text("utf-8")
FONTS = (CONSOLE / "fonts.css").read_text("utf-8")


def sources() -> dict[Path, str]:
    return {p: p.read_text("utf-8") for p in FRONTEND.rglob("*") if p.suffix in (".ts", ".tsx", ".css")}


def test_the_version_names_no_skin(client):
    assert set(client.get("/api/version").json()) == {"version"}


def test_the_settings_list_has_no_skin_and_saving_one_is_refused(client, admin):
    rows = client.get("/api/admin/settings", headers=admin).json()
    assert "skin" not in {s["key"] for s in rows}
    assert all("choices" not in s for s in rows)
    r = client.put("/api/admin/settings/skin?confirm=true", json={"value": "console", "version": 1}, headers=admin)
    assert r.status_code == 404, r.text
    assert client.put("/api/admin/settings/skin", json={"value": "console", "version": 1},
                      headers=staff_headers(client, "desk")).status_code in (401, 403)


def test_no_skin_is_left_in_the_words_or_the_code():
    sa = RU["settingsAdmin"]
    assert "skin" not in sa["choices"] and "theme" not in sa["choices"] and "skin" not in sa["impact"]
    assert "skin" not in sa["fields"]["settings"]
    assert not (CONSOLE / "skin.ts").exists() and not (CONSOLE / "fonts").exists() and not (CONSOLE / "glyphs.ts").exists()
    for path, text in sources().items():
        for word in ("useSkin", "setSkin", "SkinChoice", "gc-ribs", "gc-wood", "gc-stripe", "gc-crt", "gc-glow"):
            assert word not in text, (path, word)
    themes = set(re.findall(r'data-theme="([\w-]+)"', CSS))
    assert themes == {"forum", "forum-light"}


def test_only_montserrat_and_unbounded_ship_with_the_app():
    assert set(re.findall(r"font-family: '([^']+)'", FONTS)) == {"Montserrat", "Unbounded"}
    assert all(u.startswith("@fontsource/") for u in re.findall(r"url\('([^']+)'\)", FONTS))
    # Montserrat in Latin, Cyrillic and Cyrillic Extended (Tajik letters); Unbounded in Latin and Cyrillic, 800 only
    mont = set(re.findall(r"@fontsource/montserrat/files/montserrat-([\w-]+?)-\d+-normal", FONTS))
    assert mont == {"latin", "cyrillic", "cyrillic-ext"}
    assert {int(w) for w in re.findall(r"font-family: 'Montserrat';[^}]*font-weight: (\d+)", FONTS)} == {400, 500, 600, 700, 800}
    unb = re.findall(r"@font-face \{ font-family: 'Unbounded';[^}]*\}", FONTS)
    assert len(unb) == 2 and all("font-weight: 800;" in f for f in unb)
    assert set(re.findall(r"unbounded-([\w-]+?)-800-normal", FONTS)) == {"latin", "cyrillic"}
    pkg = json.loads((ROOT / "frontend" / "package.json").read_text("utf-8"))["dependencies"]
    assert {d for d in pkg if d.startswith("@fontsource/")} == {"@fontsource/montserrat", "@fontsource/unbounded"}
    for f in [*FRONTEND.rglob("*.css"), *FRONTEND.rglob("*.ts*"), FRONTEND.parent / "index.html"]:
        assert "fonts.googleapis" not in f.read_text("utf-8"), f
    # The first paint waits for the faces' stylesheet, so a reload shows no fallback faces first
    assert "fontsReady().then(" in (FRONTEND / "main.tsx").read_text("utf-8")


def test_headings_and_numbers_in_unbounded_text_in_montserrat():
    block = next(b for sel, b in re.findall(r"([^{}]+)\{([^}]*)\}", CSS) if '[data-theme="forum"]' in sel and "--font-sans" in b)
    assert '--font-sans: "Montserrat"' in block and '--font-display: "Montserrat"' in block
    assert '--font-heading: "Unbounded", "Montserrat"' in block and '--font-score: "Unbounded", "Montserrat"' in block
    assert re.search(r"\.gc-heading \{ font-family: var\(--font-heading\);", CSS)


def test_the_tokens_are_the_sites():
    themes = {t: dict(re.findall(r"(--[\w-]+): ([^;]+);", b)) for sel, b in re.findall(r"([^{}]+)\{([^}]*)\}", CSS)
              for t in ("forum", "forum-light") if sel.strip().endswith(f'[data-theme="{t}"]') and "--ground:" in b}
    dark, light = themes["forum"], themes["forum-light"]
    assert (dark["--ground"], dark["--surface"], dark["--primary"], dark["--on-primary"]) == ("#1e20b6", "#14158a", "#fed046", "#14158a")
    assert (light["--ground"], light["--surface"], light["--ink"], light["--ink-muted"]) == ("#eef0fb", "#ffffff", "#121436", "#4a4e7a")
    assert dark["--ink-muted"] == "#c9cbf5"


def test_the_site_parts_are_built():
    ui = (CONSOLE / "ui.tsx").read_text("utf-8")
    assert "export function TopBar" in ui and "export function Band" in ui and "MARKETING FORUM" in ui
    for part in (".gc-top-bar {", ".gc-band--royal {", ".gc-band--white {", ".gc-band--pale {", ".gc-eyebrow {", ".gc-pill {"):
        assert part in CSS, part
    assert re.search(r"\.gc-band \.gc-card \{[^}]*border-radius: 20px;", CSS)
    assert re.search(r"\.gc-pill\[aria-selected=\"true\"\][^{]*\{[^}]*background: var\(--pill\)", CSS)


def test_the_settings_page_has_the_top_bar_bands_and_pill_tabs():
    page = (FRONTEND / "pages" / "AdminSettings.tsx").read_text("utf-8")
    assert "<TopBar>" in page and "<LogoutButton" in page and "<Band " in page
    assert 'className="gc-pill"' in page and 'role="tab"' in page
    assert "skin" not in page.lower()


def test_an_unknown_address_still_goes_to_the_app():
    app = (FRONTEND / "App.tsx").read_text("utf-8")
    assert '<Route path="*" element={<Navigate to="/app" replace />} />' in app
