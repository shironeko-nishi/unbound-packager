# unbound-update の使い方

`unbound-update` は、このリポジトリが公開する Unbound のパッケージを DNS サーバーにインストールし、更新するためのコマンドです。署名の検証、パッケージのインストール、動作の確認、失敗時の切り戻し（ロールバック）までを 1 つのコマンドで行います。対応する OS は Rocky Linux 10 と Ubuntu 26.04 です。

以下では、リポジトリを `shironeko-nishi/unbound-packager` として記載します。フォークして使う場合は読み替えてください。

1. [unbound-update のインストールと初期設定](#unbound-update-のインストールと初期設定)
2. [Unbound の初回インストール（migrate）](#unbound-の初回インストールmigrate)
3. [日常の運用](#日常の運用)
4. [設定ファイルリファレンス](#設定ファイルリファレンス)
5. [セキュリティとシステムへの影響](#セキュリティとシステムへの影響)
6. [トラブルシューティング](#トラブルシューティング)

## unbound-update のインストールと初期設定

### 必要なパッケージ

署名の検証には `ssh-keygen` が必要です。多くの環境では最初からインストールされています。ない場合は、次のパッケージをインストールしてください。

| OS | パッケージ |
| --- | --- |
| Rocky Linux 10 | openssh-clients（`ssh-keygen` を含む openssh も、依存関係で一緒にインストールされます） |
| Ubuntu 26.04 | openssh-client |

### 取得と検証

一時ディレクトリを作成し、その中で `unbound-update`、`SHA256SUMS`、その署名 `SHA256SUMS.sig` を取得して検証します。この節と次の節のコマンドは、同じシェルで続けて実行してください。

```
work=$(mktemp -d) && cd "$work"
curl -fsSLO https://github.com/shironeko-nishi/unbound-packager/releases/latest/download/unbound-update
curl -fsSLO https://github.com/shironeko-nishi/unbound-packager/releases/latest/download/SHA256SUMS
curl -fsSLO https://github.com/shironeko-nishi/unbound-packager/releases/latest/download/SHA256SUMS.sig
echo 'unbound-packager namespaces="unbound-packager-release" ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAIPo9E4zPNh46kOUFbk8L9L4EcHQcr5mzWUR7TEhtwmiy unbound-packager release' > allowed_signers
ssh-keygen -Y verify -f allowed_signers -I unbound-packager -n unbound-packager-release -s SHA256SUMS.sig < SHA256SUMS
sha256sum --ignore-missing -c SHA256SUMS
```

次の 2 点を確認してください。どちらかが失敗した場合は、ここで中止し、インストールしないでください。

- 署名の検証：`ssh-keygen` が `Good "unbound-packager-release" signature for unbound-packager` で始まる行を表示する
- SHA-256 の照合：`sha256sum` が `unbound-update: OK` と表示する

補足：

- `allowed_signers` に書く公開鍵は、このリポジトリの `packaging/keys/release-signing.pub` と同じものです。`unbound-update` にも同じ鍵が埋め込まれていて、以降の更新では毎回この鍵で署名を検証します。
- 取得の途中で新しいリリースが公開されると、ファイルの組み合わせが合わず、署名の検証に失敗します。その場合は、取得から再試行してください。

### インストールと初期設定

検証と照合に成功したら、`unbound-update` をインストールし、一時ディレクトリを削除してから、設定ファイルを作成します。

```
sudo install -m 755 unbound-update /usr/local/sbin/unbound-update
cd ~ && rm -rf "$work"
sudo unbound-update init --repository shironeko-nishi/unbound-packager
sudoedit /etc/unbound-packager/unbound-update.conf
```

- `init` が作成する設定ファイルは、そのままでも動作します。`lan_address` など、環境に合わせて変更する項目は「[設定ファイルリファレンス](#設定ファイルリファレンス)」を参照してください。
- `sudo unbound-update` でコマンドが見つからない場合は、`sudo /usr/local/sbin/unbound-update` のようにフルパスで実行してください。
- この時点で元に戻すには、`sudo rm -rf /usr/local/sbin/unbound-update /etc/unbound-packager /var/lib/unbound-packager` を実行します。`migrate` を実行した後で元に戻す場合は、「[システムへの影響と元に戻す方法](#システムへの影響と元に戻す方法)」を参照してください。

## Unbound の初回インストール（migrate）

`unbound-update` で Unbound を初めてインストールするときは、`update` ではなく `migrate` を使います。`migrate` は、サーバーごとに 1 回だけ実行します。

`migrate` は次の順に処理します。

1. パッケージを取得して SHA-256 を照合し、依存関係を確認します（ここまでは、サーバーを変更しません）。
2. パッケージをインストールします。
3. 設定を移行する場合（`--config` を指定した場合）は、保存した設定を `/etc/unbound` に展開します。
4. `unbound-checkconf` で設定を確認します。
5. OS 標準の unbound を自動更新の対象から外し、ファイアウォールで DNS を許可します（内容は「[システムへの影響と元に戻す方法](#システムへの影響と元に戻す方法)」）。
6. unbound を起動し、安定して動作していることと、名前解決を確認します。

初回インストールには、切り戻し先がありません。失敗した場合は、表示された原因を解消してから再実行するか、移行前の環境に戻してください。

### 新規インストール

既存の Unbound の設定を引き継がない場合は、次を実行します。設定は、パッケージ標準のままになります。

```
sudo unbound-update migrate
```

### 別のサーバーから設定を移行する

既存の Unbound サーバー（移行元）の設定を引き継ぐ場合は、移行元で設定を 1 つのファイルに保存してから、新しいサーバーで `migrate --config` を実行します。

1. 移行元のサーバーにも `unbound-update` をインストールし（「[取得と検証](#取得と検証)」と、`sudo install` の行を実行します。`init` は不要です）、設定を保存します。

   ```
   sudo unbound-update save --output unbound-config.tar
   ```

   保存する設定ディレクトリは、`--config-dir` の指定、設定ファイルの `old_config_dir`、動作中の unbound の `-c` オプション、`/usr/local/etc/unbound`、`/etc/unbound` の順に決まります。保存したファイルには unbound-control の鍵が含まれる場合があるため、取り扱いに注意してください。

2. 保存したファイルを新しいサーバーへ安全な方法でコピーし、設定を移行して初回インストールを行います。

   ```
   sudo unbound-update migrate --config unbound-config.tar
   ```

   移行元の設定ディレクトリが `/etc/unbound` 以外だった場合は、設定の中のそのパスを `/etc/unbound` に置き換えます。置き換えた箇所、`/etc/unbound` 以外を指す絶対パス（要確認）、復元しなかった項目（通常のファイル以外）は、実行時に表示されます。移行した設定で `unbound-checkconf` が失敗した場合は、パッケージ標準の設定に戻してから中止します。

## 日常の運用

### 更新

2 回目以降は、`update` で更新します。引数を省くと、公開されている最新のリリースに更新します。

```
sudo unbound-update update
```

特定のバージョンに更新する場合は、`--version` で上流のバージョンを指定します。同じバージョンに複数のビルドがある場合は、ビルド番号が最も大きいものを使います。

```
sudo unbound-update update --version 1.26.2
```

| オプション | 内容 |
| --- | --- |
| `--version バージョン` | 上流のバージョン（例 `1.26.2`）を指定する |
| `--tag タグ` | リリースのタグ（例 `v1.26.2-1`）を指定する |
| `--force` | インストール済みと同じバージョンでも再インストールする |

`update` は次の順に処理します。

1. リリースの `SHA256SUMS` とその署名 `SHA256SUMS.sig` を取得し、埋め込みの公開鍵で署名を検証します。続いて `manifest.json` とパッケージを取得し、SHA-256 を照合します。署名がない場合、署名を検証できない場合、SHA-256 が一致しない場合は、何も変更せずに中止します。
2. 依存関係を確認します。Ubuntu で解決できない場合は、パッケージ一覧を 1 回更新（`apt-get update`）してから再確認します。それでも解決できなければ、unbound を止めずに中止します。
3. 設定を退避し、パッケージを更新します。
4. `unbound-checkconf` を実行し、unbound が起動して安定して動作していることと、名前解決を確認します。名前解決の確認に失敗した場合は、上流との通信の一時的な失敗の可能性があるため、`unbound-control flush_bogus` で検証に失敗した応答のキャッシュを消去してから、10 秒間隔で最大 5 回再試行します（全体で約 1 分）。再試行で成功した場合は、再試行の回数を表示します。
5. いずれかに失敗した場合は、元のバージョンと設定へ切り戻します（終了コード 1）。切り戻しにも失敗した場合は、その旨を表示します（終了コード 3）。

複数のサーバーがある場合は、1 台で更新して動作を確認してから、残りのサーバーを更新してください。同じバージョンに不具合があると、全台が影響を受けます。

### そのほかのコマンド

| 目的 | コマンド | 補足 |
| --- | --- | --- |
| インストール済みのバージョンと、公開されている最新バージョンを表示する | `sudo unbound-update check` | 何も変更しません |
| 状態と名前解決を確認する | `sudo unbound-update verify` | 設定を変更した後の確認にも使えます |
| 直前のバージョンへ手動で切り戻す | `sudo unbound-update rollback` | パッケージだけを戻し、設定は変更しません |
| `unbound-update` 自体を更新する | `sudo unbound-update self-update` | 署名の検証と SHA-256 の照合を行ってから置き換えます |
| 現在の設定を 1 つのファイルに保存する | `sudo unbound-update save --output ファイル名` | 設定の移行に使います |
| 除外設定とファイアウォールの許可を元に戻す | `sudo unbound-update uninstall` | 「[システムへの影響と元に戻す方法](#システムへの影響と元に戻す方法)」を参照してください |

- サブコマンドを省略して `sudo unbound-update` だけを実行した場合も、`update` として動作します。
- サーバーには、直前のバージョンのパッケージを 1 世代分残します。`rollback` はこのパッケージを使います。

## 設定ファイルリファレンス

設定ファイルは `/etc/unbound-packager/unbound-update.conf` です。`init` で作成し、`sudoedit` で編集します。

| セクション | キー | 内容 | 既定値 |
| --- | --- | --- | --- |
| `[source]` | `repository` | 取得元のリポジトリ（`所有者/リポジトリ名`） | 必須 |
| `[packages]` | `install` | インストールするパッケージ名（空白区切り） | 実行に必要なもの（開発用、dracut 用、デバッグ用を除く） |
| `[checks]` | `resolve` | 名前解決を確認するドメイン名（空白区切り） | `example.com` |
| `[checks]` | `dnssec_valid` | DNSSEC の検証済み（AD）になるはずのドメイン名。空なら確認しない | `nlnetlabs.nl` |
| `[checks]` | `dnssec_bogus` | 署名が壊れていて SERVFAIL になるはずのドメイン名。空なら確認しない | 空 |
| `[checks]` | `local` | 名前解決を確認するローカルのホスト名（空白区切り） | 空 |
| `[checks]` | `lan_address` | このサーバーの LAN 側の IP アドレス。設定すると、127.0.0.1 に加えてこのアドレスにも問い合わせる | 空 |
| `[checks]` | `stable_seconds` | 起動後に安定して動作しているかを確認する秒数（0〜600） | 15 |
| `[migrate]` | `old_config_dir` | 移行元のサーバーの設定ディレクトリ（`save` と `migrate --config` で使う） | 自動判定 |

- 不明なキーや不正な値があると、行番号を付けてすべての誤りを表示し、何も変更せずに中止します。
- `lan_address` を設定すると、ファイアウォールと `access-control` を通る経路も確認できます。設定することを推奨します。
- `dnssec_bogus` には、意図的に署名を壊してある公開のドメイン名を指定します。指定する前に、`dig +dnssec ドメイン名` が SERVFAIL を返すことを確認してください。既定では空です。
- 設定を変更したら、`sudo unbound-update verify` で確認できます。

## セキュリティとシステムへの影響

### 署名の検証で防げること

`unbound-update` は、埋め込みの公開鍵で `SHA256SUMS` の署名を検証してから、`SHA256SUMS` で各ファイルの SHA-256 を照合します。`self-update` も同じ手順です。

- 署名の後でリリースのファイルが差し替えられた場合は、検出して中止します。
- 検証できるのは、ファイルがこのリポジトリの署名鍵で署名されたときのままであることまでです。署名は GitHub Actions の中で行うため、リポジトリ管理者などワークフローの実行権限を持つ人物は署名もでき、その人物による差し替えは検出できません。
- 最初にインストールするときの公開鍵は、このリポジトリから取得します。GitHub 上のリポジトリそのものが書き換えられた場合は、検出できません。

### システムへの影響と元に戻す方法

| 変更 | 場所 | 副作用 | 元に戻す方法 |
| --- | --- | --- | --- |
| OS 標準 unbound の除外（Rocky Linux） | `/etc/dnf/dnf.conf` の `[main]` の `excludepkgs` | OS のリポジトリの unbound 関連パッケージが `dnf` から見えなくなり、OS 側の修正は自動では適用されません | `sudo unbound-update uninstall`。手動の場合は、その行から unbound 関連のパッケージ名を削除します |
| OS 標準 unbound の除外（Ubuntu） | `/etc/apt/preferences.d/unbound-packager`（優先度 -1）、`/etc/apt/apt.conf.d/52unbound-packager`（unattended-upgrades の除外） | 同上 | `sudo unbound-update uninstall`。手動の場合は、2 つのファイルを削除します |
| ファイアウォールで DNS を許可 | Rocky Linux: firewalld の dns サービス。Ubuntu: ufw が有効な場合だけ 53 番 | 53 番への接続を受け付けます | `sudo unbound-update uninstall`（`unbound-update` が許可した場合だけ取り消します） |
| 統一したビルドオプション | パッケージ | `--disable-sha1` により、SHA-1 系の署名（アルゴリズム 5 と 7）だけのゾーンは、検証済みではなく未署名として扱われます。名前解決はできますが、AD フラグは付きません | OS 標準のパッケージに戻すか、`packaging/options.json` を変更して再ビルドします |
| Rocky Linux の既定設定の変更 | パッケージ | `module-config` から `ipsecmod` が外れ、TLS は OS の暗号ポリシーに従わなくなります。`harden-referral-path` が `no`（上流と Ubuntu の既定）になり、名前解決の途中で受け取ったネームサーバーの情報を追加で検証しません | 同上 |
| GitHub への外向きの接続 | DNS サーバー | 更新のたびに、GitHub へ HTTPS で接続します | 更新しなければ接続しません |

`uninstall` が元に戻すのは、除外設定と、`unbound-update` が追加したファイアウォールの許可だけです。インストール済みの unbound のパッケージと設定は残ります。`unbound-update` 自体と、その設定ファイルや記録も削除する場合は、続けて次を実行します。

```
sudo rm -rf /usr/local/sbin/unbound-update /etc/unbound-packager /var/lib/unbound-packager
```

## トラブルシューティング

| 表示されるメッセージ | 原因と対処 |
| --- | --- |
| `別の unbound-update が実行中です`（終了コード 75） | 同じサーバーで、別の `unbound-update` が実行中です。終了を待ってから再実行します |
| `設定ファイルに誤りが … 件あります`（終了コード 2） | 表示された行番号の誤りを直します。何も変更していません |
| `リリースに署名（SHA256SUMS.sig）がありません` | 署名のないリリースです。インストールしません |
| `SHA256SUMS の署名を検証できませんでした` | 署名が埋め込みの公開鍵と一致しません。インストールしません。時間をおいて再試行し、解消しない場合はリリースを確認してください。署名鍵が変更された場合は、新しい `unbound-update` を「[unbound-update のインストールと初期設定](#unbound-update-のインストールと初期設定)」の手順で再インストールします |
| `ssh-keygen がないため、リリースの署名を検証できません` | openssh-clients（Rocky Linux）または openssh-client（Ubuntu）をインストールします |
| `SHA-256 が一致しません` | 取得したファイルが `SHA256SUMS` と一致しません。インストールしません。時間をおいて再試行し、解消しない場合はリリースを確認してください |
| `取得できませんでした` | GitHub に接続できません。サーバーから `curl -I https://github.com` で接続を確認します |
| `まだ unbound-update でインストールしたバージョンがありません` | 初回は `update` ではなく `migrate` を実行します（「[Unbound の初回インストール（migrate）](#unbound-の初回インストールmigrate)」） |
| `依存関係を解決できません` | OS のパッケージが古い可能性があります。`dnf update` または `apt upgrade` を実行してから再試行します |
| `名前解決の確認に失敗しました` | `update` では、元のバージョンへ切り戻しています。表示されたドメイン名と問い合わせ先（127.0.0.1 または `lan_address`）をもとに、unbound の設定、ファイアウォール、上流への通信、`[checks]` の設定値を確認します |
| `切り戻しにも失敗しました`（終了コード 3） | unbound が正常に動作していない可能性があります。至急、`sudo unbound-update verify` や `systemctl status unbound` で状態を確認してください |
| `対応していない OS です` | Rocky Linux 10 と Ubuntu 26.04 だけに対応しています |

### 終了コード

| 終了コード | 意味 |
| --- | --- |
| 0 | 成功 |
| 1 | 処理に失敗（詳細はメッセージを参照）。`update` では、変更前に中止したか、元のバージョンへ切り戻しています |
| 2 | 設定ファイルや引数の誤り、または実行の前提を満たしていない（root で実行していない、初回インストールの前に `update` を実行したなど）。何も変更していません |
| 3 | `update` に失敗し、切り戻しにも失敗した |
| 75 | 別の `unbound-update` が実行中 |
