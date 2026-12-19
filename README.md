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

## 特徴
- 自作レンダラーの3D銃モデル + 一人称アニメ(全7挺。G=インスペクト、歩行ボブ、ADS)
- カメラ演出(反動・近弾フリンチ・着地・リーン・ADS呼吸・ビネット)。`config/ww2arms-client.toml`で調整
- 弾道音響(音速遅延・衝撃波・距離別音色・屋内残響・耳鳴り・跳弾)
- 開発ツール: `tools/preview_clip.py <gun> <view> <clip> <time> out.png` でアニメの静止画を確認
- PBR描画: 金属の反射・法線マップ付きの専用シェーダー(`graphics.pbrShader`で切替、失敗時は自動で通常描画)
