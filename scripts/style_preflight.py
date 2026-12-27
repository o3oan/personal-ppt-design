"""Read-only requirement check for the chosen style. Installs nothing.

Usage: python scripts/style_preflight.py --style formal|illustrated|flat [--font gensen|sans|serif] [--illustration-only]
Exit 0 = ready, 3 = something is missing (ask the user before installing anything).
"""
import argparse, importlib.util, json, shutil, subprocess, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
FONTS = {
    'gensen': ('GenSenRounded2 TW', '源泉圓體 TW', 'https://github.com/ButTaiwan/gensen-font/releases/tag/v2.100'),
    'sans': ('Source Han Sans TC', '思源黑體 TC', 'https://github.com/adobe-fonts/source-han-sans/releases/tag/2.005R'),
    'serif': ('Source Han Serif TC', '思源宋體 TC', 'https://github.com/adobe-fonts/source-han-serif/releases/tag/2.003R'),
}
DEFAULT_FONT = {'formal': 'sans', 'illustrated': 'gensen', 'flat': 'sans'}
TITLE_FONT = {'flat': 'serif'}  # styles that set titles in a second family
# import name -> package name for packages whose two names differ
MODULES = {'python-pptx': 'pptx', 'pillow': 'PIL', 'fonttools': 'fontTools', 'pymupdf': 'fitz', 'pyyaml': 'yaml'}


def required_packages(illustration_only=False):
    if illustration_only:
        return ['Pillow', 'fonttools']
    names = []
    for line in (HERE.parent / 'requirements.txt').read_text(encoding='utf-8').splitlines():
        line = line.split('#')[0].strip()
        if line:
            for sep in '<>=!~;[ ':
                line = line.split(sep)[0]
            names.append(line)
    return names


def installed(package):
    return importlib.util.find_spec(MODULES.get(package.lower(), package.lower().replace('-', '_'))) is not None


def import_error(package):
    """A package can be present and still fail to load (CairoSVG without the cairo library)."""
    name = MODULES.get(package.lower(), package.lower().replace('-', '_'))
    run = subprocess.run([sys.executable, '-c', f'import {name}'], capture_output=True, text=True)
    return None if run.returncode == 0 else (run.stderr.strip().splitlines() or ['import failed'])[-1][:200]


# broken but not blocking: what stops working
OPTIONAL_WHEN_BROKEN = {'cairosvg': '只影響 SVG 圖片（compiler 置入與自備 SVG）'}


def check(style, font=None, illustration_only=False):
    key = font or DEFAULT_FONT[style]
    family, label, url = FONTS[key]
    needed = required_packages(illustration_only)
    if style in ('flat', 'illustrated') and illustration_only:
        needed = needed + ['python-pptx', 'lxml']
    missing = [p for p in needed if not installed(p)]
    broken = []
    for package in needed:
        if package not in missing and (error := import_error(package)):
            affects = OPTIONAL_WHEN_BROKEN.get(package.lower())
            blocking = not (affects and style in ('flat', 'formal'))
            broken.append(dict(package=package, error=error, blocking=blocking, affects=affects))
    font_status = 'UNKNOWN'
    if installed('fonttools'):
        sys.path.insert(0, str(HERE))
        from font_manager import inventory, resolve
        rows = inventory()
        font_status = 'AVAILABLE' if resolve(family, rows=rows)['faces'] else 'MISSING'
        others = [FONTS[k][1] for k in FONTS if k != key and resolve(FONTS[k][0], rows=rows)['faces']]
    else:
        others = []
    title = None
    if style in TITLE_FONT:
        name, title_label, title_url = FONTS[TITLE_FONT[style]]
        state = ('AVAILABLE' if resolve(name, rows=rows)['faces'] else 'MISSING') if installed('fonttools') else 'UNKNOWN'
        title = dict(family=name, name=title_label, status=state, download=title_url)
    tools = [t for t, names in (('LibreOffice（渲染檢查用）', ('soffice', 'libreoffice')), ('Poppler（渲染檢查用）', ('pdftoppm',)))
             if not any(shutil.which(n) for n in names)
             and not ('soffice' in names and Path('/Applications/LibreOffice.app/Contents/MacOS/soffice').is_file())]
    return dict(style=style, title_font=title,
                ready=not missing and not any(b['blocking'] for b in broken) and font_status == 'AVAILABLE' and (title is None or title['status'] == 'AVAILABLE'),
                missing_packages=missing, broken_packages=broken, install_packages_after_consent=(f'"{sys.executable}" -m pip install ' + ' '.join(missing)) if missing else None,
                font=dict(family=family, name=label, status=font_status, download=url, installed_alternatives=others),
                missing_optional_tools=tools)


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('--style', required=True, choices=sorted(DEFAULT_FONT))
    p.add_argument('--font', choices=sorted(FONTS))
    p.add_argument('--illustration-only', action='store_true')
    a = p.parse_args()
    result = check(a.style, a.font, a.illustration_only)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    sys.exit(0 if result['ready'] else 3)
