# WW2 Arms ロードマップ

対象: Minecraft 1.20.1 / Forge 47.4.28 / Java 17
コンセプト: War Thunder(車両・航空機)+ 歩兵戦闘。小銃から戦車、航空機まで。

## 決定事項

| 項目 | 内容 |
|---|---|
| mod_id / 名前 | `ww2arms` / WW2 Arms(仮。変更は今のうちが最も安い) |
| パッケージ | `com.napuruhusu.ww2arms` |
| 最初の範囲 | 歩兵武器 → 地上車両 → 航空機の順 |
| 陣営 | アメリカ・ドイツ・ソ連・イギリス・日本・イタリア・フランス(`Nation.java`。要確認) |
| 素材 | 仮素材(テクスチャ・モデル・言語)をスクリプトで生成し、後から差し替え |
| プレイ形態 | マルチ(PvP/チーム戦)とシングル/少人数PvEの両対応 |

## 設計方針

- 武器の数値は `item/GunDefs.java` に一元化。表示名は `tools/assets_manifest.json`。
- 仮素材は `python3 tools/gen_placeholder_assets.py` で生成し、生成物もcommitする。
  Javaのidとmanifestが食い違うとスクリプトが停止する(CIでも確認)。
- ゲームロジックは全てサーバー側で判定(PvP/PvE共通)。クライアント専用処理は別パッケージに分ける。
- 通信を追加する際は `SimpleChannel` の `PROTOCOL_VERSION` を設定し、通信仕様を変えたら必ず上げる。

## マイルストーン

1. **M1 歩兵小銃(完了)**: 7陣営×1丁のボルトアクション/半自動小銃。右クリックで発射、弾薬消費、ヒットスキャン。
2. **M2 歩兵戦闘の基礎(進行中)**: 装填・ADS・反動・キー入力+通信・自作レンダラーでのアニメーション。
   Kar98k を見本として実装済み(下記「武器の見た目とアニメーション」)。残り: 他の6丁のモデル化、ヘッドショット、専用ダメージタイプ。
3. **M3 歩兵武器の拡充**: 機関銃・短機関銃・拳銃・手榴弾・対戦車兵器。
4. **M4 地上車両**: 搭乗、操縦、砲塔、砲撃、装甲・被弾部位。
5. **M5 航空機**: 搭乗、飛行モデル、機銃・爆弾。
6. **M6 ゲームモード**: チーム分け、リスポーン、拠点戦(マルチ向け)、PvE用の敵。

## 未決事項

- 陣営の最終リスト(中国・スウェーデンを含めるか)
- 3Dモデルの方式(バニラモデル / GeckoLib等のライブラリ導入可否)
- ライセンス(現在 All Rights Reserved)
- 戦車・航空機のスケール(実寸に近づけるか、遊びやすさ優先か)

## 武器の見た目とアニメーション(依存mod無しの自作方式)

- モデルは `tools/<gun>_def.py` にPythonで定義(ボックス/円柱/ロフト、ボーン階層、mm単位)。
  `python3 tools/gen_gun_models.py` が 形状JSON・アニメJSON・1024pxテクスチャ・確認用プレビュー(`docs/preview/`)を生成。
- アニメは「clip(idle/fire/reload/draw/dry)」のキーフレーム列。clipの長さはJavaの `cycleTicks` / `reloadTicks` と一致必須(不一致なら生成が停止)。
  音の再生タイミングはclipの `cues` で指定し、`tools/gen_sounds.py` が音を合成する。
- Java側: `client/GunRenderer`(描画)、`ClientGunState`(状態機械・ADS・スウェイ)、`GunBewlr`(インベントリ/三人称)。
  サーバー側の判定は `GunItem`(NBTに弾数・リロード終了時刻)。クライアントの操作は `GunInputPacket` で送信。
- 操作: 左クリック=発射、右クリック長押し=ADS、R=リロード(キー設定で変更可)。
- 新しい銃を3D化する手順: `tools/<gun>_def.py` を作る → `gen_gun_models.py` の `GUNS` と `assets_manifest.json` の `custom_models` に追加。

## 三本柱: 武器 + 視点の動き + 音響

このmodは「武器」「カメラ演出(Camera Overhaul風)」「音響」を売りにする。

### 視点の動き (`client/CameraEffects.java`, `ClientConfig.java`)
- 射撃キック・近弾(スーッと通過)時のフリンチをバネ(ピッチ/ヨー/ロール)で表現
- 着地ディップ、横移動のリーン、ADS中の呼吸スウェイ(しゃがみで半減)、ADS中の移動減速、射撃時のFOVパルス
- Camera Overhaul風の常時レイヤー(銃を持っていなくても有効): 歩行/走行ヘッドボブ、前進の前傾、マウス旋回でのロール、ジャンプ/しゃがみ/落下のピッチ、被ダメージのフリンチ、待機時の呼吸スウェイ
- 近弾による圧迫ビネット(`textures/gui/vignette.png`)
- 設定: `config/ww2arms-client.toml`(強度0〜2、動き軽減、各効果のON/OFF)

### 音響 (`client/BallisticAudio.java`, `AcousticEnvironment.java`, `audio/GunSounds.java`)
- サーバーが射撃を半径512ブロックに`GunShotPacket`で放送。クライアントが距離/343 m/s 遅れて発砲音、
  弾道の最接近点で距離/850 m/s 遅れて衝撃波(crack)・風切り(whiz)を再生
- 距離帯で音色を切替(近<35 / 中<120 / 遠)。レイキャストで屋内/屋外を判定し残響(tail)を付加
- 至近弾で耳鳴り、着弾パーティクルと跳弾音
- 音は `tools/gen_sounds.py` による合成(仮素材。実際の録音に差し替え予定)

### 武器
- 全7挺が自作3Dモデル+アニメ付き(Kar98k/M1ガーランドは手作り、他5挺は `tools/bolt_rifle.py` のパラメトリック生成)。全ての銃でADS可能。
- TaCZ風アニメ: インスペクト(Gキー)、歩行/走行ボブ、ジャンプ時の揺れ(ADS中は抑制)、ボルト操作/クリップ装填/最後の1発など。
- モデルの無い銃でもADSできるフォールバック描画あり(`ClientGunState.renderFallback`)。
- 未検証: ゲーム内での見た目・向き・音・カメラのリーン方向(開発環境でゲームを起動できないため)

### リアル描画 (PBR)
- `tools/gunlib.py` が素材ごとに高さ→法線マップ(+空洞AO)と金属度/粗さマップを生成(`*_n.png`, `*_s.png`)。縁は丸め(ベベル)法線、円筒は頂点ごとの滑らかな法線。
- 一人称の銃は専用シェーダー `shaders/core/gun_pbr.*`(GGX反射・太陽光・空の映り込み・バニラのライトマップ)で描画。
  失敗時/Iris・Oculus導入時/`graphics.pbrShader=false` では従来描画に自動で戻る。
- 検証: `python3 tools/shader_preview.py <gun> <view> <clip> <time> out.png [day|dusk|night|cave]` が本番と同じGLSLをヘッドレスChromiumで描画する。
- 次の候補: 指の動く手、ガーランド以外の手作りモデル化、手甲/袖のしわ、Blender(bpy)での高ポリ→焼き込み。
- 注意: テクスチャ合計 約43MB(2048px×3枚×7挺)。再生成のたびにgit履歴が増えるので、頻繁な再生成は避ける。
