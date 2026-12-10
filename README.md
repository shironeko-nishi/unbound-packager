# unbound-packager

[Unbound](https://nlnetlabs.nl/projects/unbound/about/) を上流の最新ソースからビルドした、Rocky Linux 10 向けの rpm と Ubuntu 26.04 向けの deb を公開するリポジトリです。

個人による非公式のビルドです。NLnet Labs、Rocky Enterprise Software Foundation、Red Hat、Canonical、Debian のいずれとも関係がありません。無保証です。

## 公開するもの

各[リリース](../../releases)で、次のファイルを公開しています。

| 対象 | 内容 |
| --- | --- |
| Rocky Linux 10 | OS 標準の unbound と同じ構成の rpm 一式（ライブラリ、Python バインディング、開発用ヘッダ、unbound-anchor などを含む）と、ソースパッケージ（SRPM） |
| Ubuntu 26.04 | OS 標準の unbound と同じ構成の deb 一式（ライブラリ、Python バインディング、開発用ヘッダ、unbound-anchor などを含む）と、ソースパッケージ（`.dsc` など） |
| 共通 | `SHA256SUMS` とその署名 `SHA256SUMS.sig`、`manifest.json`（OS のパッチごとの適用の有無と理由を含む）、更新用のコマンド `unbound-update` |

## 特徴

- 上流で新しいバージョンが公開されると、GitHub Actions が自動でビルドし、コンテナでテストしてから公開します。
- パッケージングには各 OS の公式ソースパッケージを使い、上流のバージョンだけを差し替えます。新しいバージョンに取り込み済みのパッチは外します。
- ビルドオプションを両 OS で統一しています（[`packaging/options.json`](packaging/options.json)）。
  - 有効: Python モジュールとバインディング、subnet、dnstap、systemd、DoH、TCP Fast Open、ECDSA、SHA-2
  - 無効: cachedb、ipsecmod、GOST、SHA-1 署名の検証（RFC 9905 に準拠）、既定での chroot（設定ファイルで指定したときのみ有効）
- 上流のソースの署名は、NLnet Labs のリリース署名鍵 G2 で検証します。
- 公開する `SHA256SUMS` には、このリポジトリ専用の鍵で署名します（OpenSSH の `ssh-keygen -Y`）。`unbound-update` は、埋め込みの公開鍵で署名を検証してから、各パッケージの SHA-256 を照合します。

## クイックスタート

DNS サーバーで次の手順を実行します。署名の検証には `ssh-keygen` が必要です（ない場合は、Rocky Linux では openssh-clients、Ubuntu では openssh-client をインストールします）。

1. 一時ディレクトリで `unbound-update` を取得し、署名の検証と SHA-256 の照合を行います（手順 2 まで同じシェルで続けて実行します）。

   ```
   work=$(mktemp -d) && cd "$work"
   curl -fsSLO https://github.com/shironeko-nishi/unbound-packager/releases/latest/download/unbound-update
   curl -fsSLO https://github.com/shironeko-nishi/unbound-packager/releases/latest/download/SHA256SUMS
   curl -fsSLO https://github.com/shironeko-nishi/unbound-packager/releases/latest/download/SHA256SUMS.sig
   echo 'unbound-packager namespaces="unbound-packager-release" ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAIPo9E4zPNh46kOUFbk8L9L4EcHQcr5mzWUR7TEhtwmiy unbound-packager release' > allowed_signers
   ssh-keygen -Y verify -f allowed_signers -I unbound-packager -n unbound-packager-release -s SHA256SUMS.sig < SHA256SUMS
   sha256sum --ignore-missing -c SHA256SUMS
   ```

2. 検証と照合の両方に成功したら、`unbound-update` をインストールして初期設定します。

   ```
   sudo install -m 755 unbound-update /usr/local/sbin/unbound-update
   cd ~ && rm -rf "$work"
   sudo unbound-update init --repository shironeko-nishi/unbound-packager
   ```

3. Unbound の初回インストールでは、`migrate` を 1 回だけ実行します。

   ```
   sudo unbound-update migrate
   ```

4. 2 回目以降の更新では、`update` を実行します。

   ```
   sudo unbound-update update
   ```

`unbound-update` は、パッケージの SHA-256 を照合してからインストールし、`unbound-checkconf`、起動、名前解決を確認します。`migrate` では、OS 標準の unbound を自動更新の対象から外します。`update` では、インストールや確認のいずれかに失敗すると、元のバージョンと設定へ切り戻し（ロールバック）します。詳しい手順と設定項目は [docs/usage.md](docs/usage.md) にあります。

## 注意

- 署名で検証できるのは、「このリポジトリの署名鍵で署名された時点からファイルが改ざんされていないこと」までです。リリース後にファイルだけが差し替えられた場合は検出できますが、署名は GitHub Actions 上で行うため、リポジトリ管理者などワークフローの実行権限を持つ人物による差し替えは検出できません。ビルドから署名までを自分で管理したい場合は、フォークして運用してください（手順は [docs/maintenance.md](docs/maintenance.md)）。
- SHA-1 署名の検証を無効化しているため（`--disable-sha1`）、SHA-1 系のアルゴリズムのみで署名されたゾーンは未署名として扱われます。

## ライセンス

このリポジトリのコードと文書は MIT License です（[LICENSE](LICENSE)）。公開するパッケージのライセンスとソースの入手元は、[NOTICE.md](NOTICE.md) にあります。

## ドキュメント

| 文書 | 内容 |
| --- | --- |
| [docs/usage.md](docs/usage.md) | `unbound-update` の使い方（インストール、初回インストール、更新、設定、アンインストール、トラブルシューティング） |
| [docs/maintenance.md](docs/maintenance.md) | リポジトリの運用（自動リリースの仕組み、初期セットアップ、日常の運用、改修時のガイドライン） |
| [docs/verification.md](docs/verification.md) | 自動テストと CI で確認していることと、仕様の出典 |
| [SECURITY.md](SECURITY.md) | 脆弱性の報告先とサポートの範囲 |
| [NOTICE.md](NOTICE.md) | 公開するパッケージのライセンスとソースの入手元 |
