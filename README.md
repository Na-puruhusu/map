# not-mattari (WW2 Arms)

第二次世界大戦の武器mod。小銃から戦車、航空機まで(War Thunder + 歩兵 のイメージ)。

- Minecraft 1.20.1 / Forge 47.4.28 / Java 17
- 計画・決定事項: [docs/ROADMAP.md](docs/ROADMAP.md)

## ビルド

pushするとGitHub Actionsがビルドし、`ww2arms-jar` というartifactに `.jar` を保存します。
ローカルでは `./gradlew build`(`./gradlew runClient` で起動確認)。

## 仮素材の生成

```
pip install pillow
python3 tools/gen_placeholder_assets.py
```

武器のidは `src/main/java/com/napuruhusu/ww2arms/item/GunDefs.java`、表示名は
`tools/assets_manifest.json` で管理します。両者が食い違うとスクリプトは停止します。
