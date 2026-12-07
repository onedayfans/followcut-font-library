#!/usr/bin/env python3
"""Build the v1.1.0 additions to the FollowCut font library.

Each upstream font is subset to the same character set used by the v1.0.0
Traditional Chinese subsets (Taiwan's 4,808 common characters plus Latin and
punctuation), and its internal names are replaced with a neutral
"FollowCut Font <id>" name, as the OFL requires for modified versions of fonts
with Reserved Font Names. Copyright and license name records are kept.

Usage: build_v1_1_0.py <upstream-dir> <library-root>
"""
import hashlib
import json
import sys
from pathlib import Path

from fontTools import subset
from fontTools.ttLib import TTFont

UPSTREAM = {
    # id: (upstream file name in <upstream-dir>, display name, source URL)
    "mantousans": ("mantou.ttf", "饅頭黑體",
                   "https://raw.githubusercontent.com/mant0u0/MantouSans/826e7a941f3b722033bad786db364287dee55780/Font/MantouSans-Regular.ttf"),
    "maokenassortedtc": ("maoken.ttf", "貓啃什錦黑",
                         "https://raw.githubusercontent.com/Skr-ZERO/MaokenAssortedSans-TC/865bffaa9d8df8cc22a43852c1d9bb12d99e29df/MaokenAssortedSans-TC.ttf"),
    "gensekigothic": ("genseki.otf", "源石黑體 H",
                      "https://raw.githubusercontent.com/ButTaiwan/genseki-font/a262f8b764078353bbfa4f1124c46dd585594601/otf/TW/GenSekiGothic2TW-H.otf"),
    "sweisugar": ("sweisugar.ttf", "獅尾加糖宋體 Black",
                  "https://raw.githubusercontent.com/max32002/swei-sugar/0d0a9e1146d44d3d18ace54055e328a814dc49ef/CJK%20TC/SweiSugarCJKtc-Black.ttf"),
    "wdxllubrifont": ("wdxl.ttf", "WD-XL 滑油字",
                      "https://raw.githubusercontent.com/google/fonts/8b0a1d0f5983c89bc2b93f1b5fb55f9e252744b5/ofl/wdxllubrifonttc/WDXLLubrifontTC-Regular.ttf"),
    "lineseedtw": ("lineseed/LINE Seed TW_ver02/TTF/LINESeedTW_TTF_Eb.ttf", "LINE Seed TW ExtraBold",
                   "https://seed.line.me/src/images/fonts/LINE_Seed_TW.zip (LINE Seed TW_ver02/TTF/LINESeedTW_TTF_Eb.ttf)"),
}

# The v1.0.0 Traditional Chinese subsets share one character set.
REFERENCE_SUBSETS = ["gensen.otf", "sweigothic.ttf", "lxgwwenkaitc.ttf"]


def charset(library: Path) -> set:
    codepoints = set()
    for name in REFERENCE_SUBSETS:
        codepoints |= set(TTFont(library / "fonts" / name).getBestCmap())
    return codepoints


def rename(font: TTFont, font_id: str) -> None:
    family = f"FollowCut Font {font_id}"
    postscript = f"FollowCutFont-{font_id}"
    table = font["name"]
    keep = {0: None, 5: None, 13: None, 14: None}
    for record in table.names:
        if record.nameID in keep and record.platformID == 3 and record.langID == 0x409:
            keep[record.nameID] = record.toUnicode()
    table.names = []
    values = {1: family, 2: "Regular", 3: postscript, 4: f"{family} Regular", 6: postscript,
              16: family, 17: "Regular"}
    for name_id, text in keep.items():
        if text:
            values[name_id] = text
    for name_id, text in sorted(values.items()):
        table.setName(text, name_id, 3, 1, 0x409)
    if "CFF " in font:
        cff = font["CFF "].cff
        cff.fontNames = [postscript]
        top = cff.topDictIndex[0]
        top.FullName = f"{family} Regular"
        top.FamilyName = family


def build(upstream: Path, library: Path) -> list:
    unicodes = charset(library)
    results = []
    for font_id, (file_name, display, source) in UPSTREAM.items():
        src = upstream / file_name
        options = subset.Options()
        options.layout_features = ["*"]
        options.name_IDs = ["*"]
        options.name_languages = ["*"]
        options.notdef_outline = True
        options.glyph_names = False
        options.hinting = False
        font = TTFont(src)
        subsetter = subset.Subsetter(options)
        available = unicodes & set(font.getBestCmap())
        subsetter.populate(unicodes=available)
        subsetter.subset(font)
        rename(font, font_id)
        ext = ".otf" if "CFF " in font else ".ttf"
        out = library / "fonts" / f"{font_id}{ext}"
        font.save(out)
        data = out.read_bytes()
        results.append({
            "id": font_id,
            "displayName": display,
            "categories": ["繁體中文"],
            "source": source,
            "sourceBytes": src.stat().st_size,
            "license": "OFL-1.1",
            "status": "official source and license verified 2026-12-07",
            "asset": f"fonts/{out.name}",
            "bytes": len(data),
            "sha256": hashlib.sha256(data).hexdigest(),
            "licenseEvidence": f"licenses/{font_id}.txt",
            "releaseStatus": "OFL subset with neutral internal name; upstream copyright and license notice included",
            "release": "v1.1.0",
            "glyphCoverage": len(available),
        })
    return results


if __name__ == "__main__":
    upstream_dir, library_root = Path(sys.argv[1]), Path(sys.argv[2])
    entries = build(upstream_dir, library_root)
    print(json.dumps(entries, ensure_ascii=False, indent=2))
