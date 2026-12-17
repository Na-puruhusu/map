#!/usr/bin/env python3
"""Generate placeholder item textures, item models and language files.

Source of truth for ids / nations: the Java sources (Nation.java, GunDefs.java).
Source of truth for display names: tools/assets_manifest.json.
If the two disagree the script stops without writing anything, so generated
assets can never silently drift away from the code.

Usage (from the repository root):
  python3 tools/gen_placeholder_assets.py           write the files
  python3 tools/gen_placeholder_assets.py --check   fail if committed files are stale
Requires: Pillow.
"""
import json
import re
import sys
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
JAVA = ROOT / "src/main/java/com/napuruhusu/ww2arms"
ASSETS = ROOT / "src/main/resources/assets/ww2arms"
MANIFEST = ROOT / "tools/assets_manifest.json"


def read_java():
    nation_src = (JAVA / "Nation.java").read_text(encoding="utf-8")
    defs_src = (JAVA / "item/GunDefs.java").read_text(encoding="utf-8")
    nations = re.findall(r'^\s*[A-Z_]+\("([a-z0-9_]+)"\)\s*[,;]', nation_src, re.M)
    ammo = re.findall(r'new AmmoDef\("([a-z0-9_]+)",\s*Nation\.([A-Z_]+)\)', defs_src)
    guns = re.findall(
        r'new GunDef\("([a-z0-9_]+)",\s*Nation\.([A-Z_]+),\s*"([a-z0-9_]+)"', defs_src)
    return nations, ammo, guns


def nation_id_of(constant, nation_src_text):
    m = re.search(r'\b%s\("([a-z0-9_]+)"\)' % re.escape(constant), nation_src_text)
    if not m:
        sys.exit(f"ERROR: Nation.{constant} not found in Nation.java")
    return m.group(1)


def check(manifest, nations, ammo, guns):
    errors = []
    nation_text = (JAVA / "Nation.java").read_text(encoding="utf-8")
    if not nations:
        errors.append("no nations parsed from Nation.java")
    if not guns or not ammo:
        errors.append("no guns/ammo parsed from GunDefs.java")

    gun_ids = {g[0] for g in guns}
    for cm in manifest.get("custom_models", []):
        if cm not in gun_ids:
            errors.append(f"custom_models entry {cm} is not a gun in GunDefs.java")
    if set(nations) != set(manifest["nations"]):
        errors.append(f"nations differ: java={sorted(nations)} manifest={sorted(manifest['nations'])}")

    java_items = [a[0] for a in ammo] + [g[0] for g in guns]
    if len(java_items) != len(set(java_items)):
        errors.append("duplicate item ids in GunDefs.java")
    if set(java_items) != set(manifest["items"]):
        only_java = sorted(set(java_items) - set(manifest["items"]))
        only_manifest = sorted(set(manifest["items"]) - set(java_items))
        errors.append(f"item ids differ: only in java={only_java} only in manifest={only_manifest}")

    ammo_ids = {a[0] for a in ammo}
    for gid, _nation, ammo_id in guns:
        if ammo_id not in ammo_ids:
            errors.append(f"gun {gid} uses unknown ammo {ammo_id}")

    for label, constant in [(a[0], a[1]) for a in ammo] + [(g[0], g[1]) for g in guns]:
        if nation_id_of(constant, nation_text) not in manifest["nations"]:
            errors.append(f"{label}: nation {constant} missing from manifest")

    for key, names in list(manifest["items"].items()) + list(manifest["nations"].items()):
        for lang in ("en", "ja"):
            if not names.get(lang):
                errors.append(f"{key}: missing '{lang}' name")

    if errors:
        print("Consistency check FAILED, nothing was written:", file=sys.stderr)
        for e in errors:
            print("  - " + e, file=sys.stderr)
        sys.exit(1)


def shade(color, f):
    return tuple(max(0, min(255, int(c * f))) for c in color)


def gun_texture(color):
    img = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    px = img.load()
    wood, wood_dark = (122, 82, 44, 255), (92, 60, 30, 255)
    metal, metal_dark = (88, 88, 96, 255), (52, 52, 60, 255)
    accent = shade(color, 1.0) + (255,)
    # stock (bottom-left)
    for x, y in [(1, 14), (2, 14), (2, 13), (3, 13), (3, 12), (4, 12), (4, 11)]:
        px[x, y] = wood
    for x, y in [(1, 15), (2, 15), (3, 14), (4, 13)]:
        px[x, y] = wood_dark
    # nation colour band on the stock
    px[3, 12] = accent
    px[4, 11] = accent
    # receiver and barrel
    for x, y in [(5, 11), (5, 10), (6, 10), (6, 9)]:
        px[x, y] = metal_dark
    for i in range(7):
        px[7 + i, 8 - i] = metal
        px[8 + i, 8 - i] = metal_dark if i % 2 == 0 else metal
    px[14, 1] = metal_dark
    px[15, 0] = metal_dark
    return img


def ammo_texture(color):
    img = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    px = img.load()
    brass, brass_dark = (214, 170, 64, 255), (160, 120, 40, 255)
    tip = shade(color, 1.0) + (255,)
    tip_dark = shade(color, 0.7) + (255,)
    for y in range(7, 14):
        px[6, y] = brass
        px[7, y] = brass
        px[8, y] = brass_dark
        px[9, y] = brass_dark
    for x in range(6, 10):
        px[x, 14] = (130, 96, 32, 255)
    for y in range(4, 7):
        px[7, y] = tip
        px[8, y] = tip_dark
    px[7, 3] = tip
    px[8, 3] = tip_dark
    px[6, 6] = tip
    px[9, 6] = tip_dark
    return img


def json_text(data):
    return json.dumps(data, ensure_ascii=False, indent=2) + "\n"


def build_outputs(manifest, nations, ammo, guns):
    """Return {path: ("json", text) | ("png", Image)} for every generated file."""
    nation_text = (JAVA / "Nation.java").read_text(encoding="utf-8")
    outputs = {}

    entries = [(a[0], a[1], "ammo") for a in ammo] + [(g[0], g[1], "gun") for g in guns]
    custom = set(manifest.get("custom_models", []))  # drawn by gen_gun_models.py instead
    for item_id, constant, kind in entries:
        if item_id in custom:
            continue
        color = tuple(manifest["nations"][nation_id_of(constant, nation_text)]["color"])
        img = gun_texture(color) if kind == "gun" else ammo_texture(color)
        outputs[ASSETS / f"textures/item/{item_id}.png"] = ("png", img)
        parent = "minecraft:item/handheld" if kind == "gun" else "minecraft:item/generated"
        outputs[ASSETS / f"models/item/{item_id}.json"] = (
            "json", json_text({"parent": parent, "textures": {"layer0": f"ww2arms:item/{item_id}"}}))

    for lang_code, lang in (("en_us", "en"), ("ja_jp", "ja")):
        out = {}
        for item_id, names in manifest["items"].items():
            out[f"item.ww2arms.{item_id}"] = names[lang]
        for nation_id, names in manifest["nations"].items():
            out[f"nation.ww2arms.{nation_id}"] = names[lang]
        for key, names in manifest["ui"].items():
            out[key] = names[lang]
        outputs[ASSETS / f"lang/{lang_code}.json"] = ("json", json_text(out))
    return outputs


def check_up_to_date(outputs):
    """--check mode: compare committed files with freshly generated ones.

    PNGs are compared by decoded pixels (encoder output can differ between
    Pillow/zlib versions), JSON by text.
    """
    stale = []
    for path, (kind, content) in outputs.items():
        if not path.exists():
            stale.append(f"missing: {path.relative_to(ROOT)}")
        elif kind == "json":
            if path.read_text(encoding="utf-8") != content:
                stale.append(f"differs: {path.relative_to(ROOT)}")
        else:
            with Image.open(path) as existing:
                if existing.convert("RGBA").tobytes() != content.tobytes() \
                        or existing.size != content.size:
                    stale.append(f"differs: {path.relative_to(ROOT)}")
    if stale:
        print("Generated assets are out of date. Run tools/gen_placeholder_assets.py "
              "and commit the result:", file=sys.stderr)
        for s in stale:
            print("  - " + s, file=sys.stderr)
        sys.exit(1)
    print(f"OK: {len(outputs)} generated files are up to date")


def write_outputs(outputs):
    for path, (kind, content) in outputs.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        if kind == "json":
            path.write_text(content, encoding="utf-8", newline="\n")
        else:
            content.save(path)
    print(f"OK: wrote {len(outputs)} files -> {ASSETS.relative_to(ROOT)}")


def main():
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    nations, ammo, guns = read_java()
    check(manifest, nations, ammo, guns)
    outputs = build_outputs(manifest, nations, ammo, guns)
    if "--check" in sys.argv[1:]:
        check_up_to_date(outputs)
    else:
        write_outputs(outputs)


if __name__ == "__main__":
    main()
