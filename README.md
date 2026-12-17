# not-mattari (WW2 Arms)

第二次世界大戦の武器mod。小銃から戦車、航空機まで(War Thunder + 歩兵 のイメージ)。

- Minecraft 1.20.1 / Forge 47.4.28 / Java 17
- 計画・決定事項: [docs/ROADMAP.md](docs/ROADMAP.md)

## ビルド

pushするとGitHub Actionsがビルドし、`ww2arms-jar` というartifactに `.jar` を保存します。
ローカルでは `./gradlew build`(`./gradlew runClient` で起動確認)。

## 素材の生成

```
pip install pillow numpy
python3 tools/gen_placeholder_assets.py   # 2Dの仮アイコン・言語ファイル
python3 tools/gen_gun_models.py           # 3D銃モデル・アニメ・プレビュー(docs/preview)
python3 tools/gen_sounds.py               # 効果音(ffmpegが必要)
```

操作: 左クリック=発射 / 右クリック長押し=照準 / R=リロード

武器のidは `src/main/java/com/napuruhusu/ww2arms/item/GunDefs.java`、表示名は
`tools/assets_manifest.json` で管理します。両者が食い違うとスクリプトは停止します。
