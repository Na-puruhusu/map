# Teleport Chat Filter

Minecraft 1.20.1 / Forge 47.4.28 向けのクライアント専用補助MODです。

## 目的

Xaero's World Map のテレポート機能が送信したコマンドに由来するチャット表示を、Xaero本体を変更せずに抑制します。

- Xaeroのテレポート送信処理から呼ばれたコマンド／チャット文字列の反響表示を抑制
- バニラのテレポート成功メッセージ（`commands.teleport.success.*`）を抑制
- 通常のチャットや、Xaero以外から実行したコマンドの結果は対象にしない
- サーバー側へのMOD導入やgamerule変更は不要

## 導入

1. Minecraft 1.20.1 と Forge 47.x のクライアントに導入します。
2. ビルドした `teleportchatfilter-0.1.0.jar` を `mods` フォルダに入れます。
3. Xaero's World Map は元のJARのまま使用します。

このMODはクライアント専用です。サーバーには導入しません。

## 設定

初回起動後に `config/teleportchatfilter-client.toml` が作成されます。

- `enabled`: 機能全体のON/OFF
- `hideCommandEcho`: Xaero由来の送信文字列と一致するチャット反響を非表示
- `hideVanillaTeleportSuccess`: バニラのテレポート成功メッセージを非表示
- `extraSuccessMessageText`: サーバープラグイン独自の成功メッセージ用。ここに文字列を追加すると、テレポート直後の一致メッセージも非表示にします。

## 仕組みと制限

MOD本体は変更せず、Minecraft 1.20.1 のクライアント送信処理をMixinで監視します。呼び出しスタックに `xaero.map.teleport.MapTeleporter.teleport` がある場合だけ、そのコマンドをテレポート要求として記録します。

受信側では、記録したコマンドと一致する反響表示、およびバニラのテレポート成功翻訳キーを抑制します。コマンド自体の送信やサーバー上のテレポート処理は止めません。

サーバー独自プラグインが通常の文章で成功通知を送る場合、翻訳キーでは判定できないため、`extraSuccessMessageText` に固有の文言を設定してください。サーバー側が実際に表示する文言によっては調整が必要です。
