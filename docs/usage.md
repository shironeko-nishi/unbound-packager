# unbound-update の使い方

`unbound-update` は、このリポジトリが公開する Unbound のパッケージを DNS サーバーにインストールし、更新するためのコマンドです。署名の検証、パッケージのインストール、動作の確認、失敗時の切り戻し（ロールバック）までを 1 つのコマンドで行います。対応する OS は Rocky Linux 10 と Ubuntu 26.04 です。

以下では、リポジトリを `shironeko-nishi/unbound-packager` として記載します。フォークして使う場合は読み替えてください。

1. [unbound-update のインストールと初期設定](#unbound-update-のインストールと初期設定)
2. [Unbound の初回インストール（migrate）](#unbound-の初回インストールmigrate)
3. [日常の運用とサブコマンド一覧](#日常の運用とサブコマンド一覧)
4. [設定ファイルリファレンス](#設定ファイルリファレンス)
5. [アンインストールと原状回復](#アンインストールと原状回復)
6. [セキュリティとシステムへの影響](#セキュリティとシステムへの影響)
7. [トラブルシューティング](#トラブルシューティング)

## unbound-update のインストールと初期設定

### 必要なパッケージ

署名の検証には `ssh-keygen` が必要です。多くの環境では最初からインストールされています。ない場合は、次のパッケージをインストールしてください。

| OS | インストールするパッケージ |
| --- | --- |
| Rocky Linux 10 | `openssh-clients` |
| Ubuntu 26.04 | `openssh-client` |

Rocky Linux 10 では、`ssh-keygen` は `openssh` パッケージに含まれています。`openssh-clients` をインストールすると、依存関係で `openssh` も一緒にインストールされます。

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
- 取得の途中でちょうど新しいリリースが公開された場合、新旧のファイルが混ざって署名の検証に失敗することがあります。その場合は、取得から再試行してください。

### インストールと初期設定

検証と照合に成功したら、`unbound-update` をインストールし、一時ディレクトリを削除してから、設定ファイルを作成します。

```
sudo install -m 755 unbound-update /usr/local/sbin/unbound-update
cd ~ && rm -rf "$work"
sudo unbound-update init --repository shironeko-nishi/unbound-packager
sudoedit /etc/unbound-packager/unbound-update.conf
```

標準設定のまま使う場合は編集不要ですが、`lan_address` を設定すると LAN 側のアドレスでの応答も確認できるため、設定を推奨します。各項目は「[設定ファイルリファレンス](#設定ファイルリファレンス)」を参照してください。

- `sudo unbound-update` でコマンドが見つからない場合は、`sudo /usr/local/sbin/unbound-update` のようにフルパスで実行してください。
- この時点で導入を取りやめる場合は、「[アンインストールと原状回復](#アンインストールと原状回復)」の③を参照してください。

## Unbound の初回インストール（migrate）

`unbound-update` で Unbound を初めてインストールするときは、`update` ではなく `migrate` を使います。`migrate` は、サーバーごとに 1 回だけ実行します。既存のサーバーの設定を引き継ぐかどうかで、次のどちらかの手順を選びます。

### パターン A：新規インストール（標準設定で始める）

既存の Unbound の設定を引き継がない場合は、次を実行します。設定は、パッケージ標準のままになります。

```
sudo unbound-update migrate
```

### パターン B：既存のサーバーから設定を移行する

移行元のサーバーにも `unbound-update` 本体を配置して設定を書き出し、移行先（新サーバー）で取り込みます。

1. 移行元のサーバーで、`unbound-update` を配置してから、設定を 1 つのファイルに書き出します。配置は、「[取得と検証](#取得と検証)」の手順と、「[インストールと初期設定](#インストールと初期設定)」の `sudo install` の行だけを実行します（`init` は不要です）。

   ```
   sudo unbound-update save --output unbound-config.tar
   ```

   書き出す設定ディレクトリは、`--config-dir` の指定 → 設定ファイルの `old_config_dir` → 動作中の `unbound` の `-c` オプション → `/usr/local/etc/unbound` → `/etc/unbound` の優先順で自動判定されます。書き出したファイルには `unbound-control` の鍵が含まれる場合があるため、取り扱いに注意してください。

2. 移行先のサーバーで、書き出したファイルを安全な方法でコピーしてから、設定を取り込んで初回インストールを行います。

   ```
   sudo unbound-update migrate --config unbound-config.tar
   ```

   - 移行元の設定ディレクトリが `/etc/unbound` 以外だった場合は、設定ファイルの中のそのパスを `/etc/unbound` に置き換えます。
   - 通常のファイル・ディレクトリ以外（シンボリックリンクなど）は復元しません。
   - 置き換えた箇所、`/etc/unbound` 以外を指す絶対パス（要確認）、復元しなかった項目は、実行時に表示されます。
   - 取り込んだ設定で `unbound-checkconf` が失敗した場合は、パッケージ標準の設定に戻してから中止します。

### migrate の動作フロー

`migrate` は、次の順に処理します。

1. リリースの署名を検証し、パッケージを取得して SHA-256 を照合してから、依存関係を確認します（ここまでは、インストール済みのパッケージや設定を変更しません）。
2. パッケージをインストールします。
3. 設定を移行する場合（`--config` を指定した場合）は、書き出した設定を `/etc/unbound` に展開します。
4. `unbound-checkconf` で設定を確認します。
5. OS 標準の unbound を自動更新の対象から外し、ファイアウォールで DNS を許可します（内容は「[unbound-update がシステムに加える変更](#unbound-update-がシステムに加える変更)」）。
6. unbound を起動し、安定して動作していることと、名前解決を確認します。

初回インストールには、切り戻し先がありません。失敗した場合は、表示された原因を解消してから再実行するか、「[アンインストールと原状回復](#アンインストールと原状回復)」の手順で移行前の状態に戻してください。

## 日常の運用とサブコマンド一覧

### パッケージの更新（update）

2 回目以降は、`update` で更新します。引数を省略すると、公開されている最新のリリースに更新します。

```
sudo unbound-update update
```

特定のバージョンに更新する場合は、`--version` で上流のバージョンを指定します。同じバージョンに複数のビルドがある場合は、ビルド番号が最も大きいものを使います。

```
sudo unbound-update update --version 1.26.2
```

| オプション | 内容 |
| --- | --- |
| `--version バージョン` | 上流のバージョン（例：`1.26.2`）を指定する |
| `--tag タグ` | リリースのタグ（例：`v1.26.2-1`）を指定する |
| `--force` | インストール済みと同じバージョンでも再インストールする |

複数のサーバーを運用している場合は、まず 1 台で更新して動作を確認してから、残りのサーバーに順に適用してください。新しいバージョンに不具合があった場合に、すべてのサーバーが同時に影響を受けることを防げます。

`update` は、次の順に処理します。

1. リリースの `SHA256SUMS` とその署名 `SHA256SUMS.sig` を取得し、埋め込みの公開鍵で署名を検証してから、`manifest.json` の SHA-256 を照合します。対象のバージョンがインストール済みと同じ場合は、ここで終了します（`--force` を指定した場合を除く）。続いてパッケージを取得し、SHA-256 を照合します。署名がない場合、署名を検証できない場合、SHA-256 が一致しない場合は、何も変更せずに中止します。
2. 依存関係を確認します。Ubuntu で解決できない場合は、パッケージ一覧を 1 回更新（`apt-get update`）してから再確認します。それでも解決できなければ、unbound を止めずに中止します。
3. 設定を退避し、パッケージを更新します。
4. `unbound-checkconf` を実行し、unbound が起動して安定して動作していることと、名前解決を確認します。名前解決の確認に失敗した場合は、上流との通信の一時的な失敗の可能性があるため、`unbound-control flush_bogus` で検証に失敗した応答のキャッシュを消去してから、10 秒間隔で最大 5 回再試行します（全体で約 1 分）。再試行で成功した場合は、再試行の回数を表示します。
5. いずれかに失敗した場合は、元のバージョンと設定へ切り戻します（終了コード 1）。切り戻しにも失敗した場合は、その旨を表示します（終了コード 3）。

### サブコマンド一覧

どのサブコマンドも、root 権限で実行します（`sudo` を付けます）。

| サブコマンド | 内容 | 主なオプション | 補足 |
| --- | --- | --- | --- |
| `init` | 設定ファイル `/etc/unbound-packager/unbound-update.conf` を作成する | `--repository 所有者/リポジトリ名`（必須） | 設定ファイルがすでにある場合は、上書きせずに中止します |
| `migrate` | Unbound を初回インストールする | `--config ファイル名`、`--version バージョン`、`--tag タグ` | サーバーごとに 1 回だけ実行します（「[Unbound の初回インストール（migrate）](#unbound-の初回インストールmigrate)」） |
| `update` | 公開されているリリースへ更新する | `--version バージョン`、`--tag タグ`、`--force` | 「[パッケージの更新（update）](#パッケージの更新update)」 |
| `check` | インストール済みのバージョンと、公開されている最新バージョンを表示する | なし | 何も変更しません |
| `verify` | unbound の状態、`unbound-checkconf` による設定、名前解決を確認する | なし | 設定を変更した後の確認にも使えます |
| `rollback` | 直前のバージョンへ手動で切り戻す | なし | パッケージだけを戻し、設定は変更しません |
| `self-update` | `unbound-update` 自体を、最新のリリースのものに更新する | なし | 署名の検証と SHA-256 の照合を行ってから置き換えます |
| `save` | 現在の Unbound の設定を 1 つのファイル（tar 形式）に書き出す | `--output ファイル名`（必須）、`--config-dir ディレクトリ` | 移行元のサーバーで使います。出力先のファイルがすでにある場合は、上書きしません |
| `uninstall` | OS 標準の unbound の除外設定と、`unbound-update` が追加したファイアウォールの許可を元に戻す | なし | パッケージと設定は残します（「[アンインストールと原状回復](#アンインストールと原状回復)」） |

- サブコマンドを省略して `sudo unbound-update` だけを実行した場合は、`update` として動作します。
- サーバーには、直前のバージョンのパッケージを 1 世代分残します。`rollback` はこのパッケージを使います。

## 設定ファイルリファレンス

設定ファイルは `/etc/unbound-packager/unbound-update.conf` です。`init` で作成し、`sudoedit` で編集します。

| セクション | キー | 内容 | 既定値 |
| --- | --- | --- | --- |
| `[source]` | `repository` | 取得元のリポジトリ（`所有者/リポジトリ名`） | 必須 |
| `[packages]` | `install` | インストールするパッケージ名（空白区切り） | 実行に必要なもの（開発用、dracut 用、デバッグ用を除く） |
| `[checks]` | `resolve` | 名前解決を確認するドメイン名（空白区切り） | `example.com` |
| `[checks]` | `dnssec_valid` | DNSSEC 検証に成功（AD フラグが付与）するドメイン名。空の場合は確認しない | `nlnetlabs.nl` |
| `[checks]` | `dnssec_bogus` | 意図的に不正な DNSSEC 署名が設定されており、SERVFAIL が返るドメイン名。空の場合は確認しない | 空 |
| `[checks]` | `local` | 名前解決を確認するローカルのホスト名（空白区切り） | 空 |
| `[checks]` | `lan_address` | このサーバーの LAN 側の IP アドレス。設定すると、127.0.0.1 に加えてこのアドレスにも問い合わせる | 空 |
| `[checks]` | `stable_seconds` | 起動後に安定して動作しているかを確認する秒数（0〜600） | 15 |
| `[migrate]` | `old_config_dir` | 移行元のサーバーの設定ディレクトリ（`save` と `migrate --config` で使う） | 自動判定 |

- 不明なキーや不正な値があると、行番号を付けてすべての誤りを表示し、何も変更せずに中止します。
- `lan_address` を設定すると、LAN 側のアドレスでも応答することを確認できます。設定することを推奨します。
- `dnssec_bogus` には、意図的に不正な DNSSEC 署名が設定されている公開のドメイン名を指定します。指定する前に、`dig +dnssec ドメイン名` が SERVFAIL を返すことを確認してください。
- 設定を変更したら、`sudo unbound-update verify` で確認できます。

## アンインストールと原状回復

### unbound-update uninstall が行うこと

`sudo unbound-update uninstall` は、`migrate` がシステムに加えた次の変更だけを元に戻します。

- OS 標準の unbound を自動更新の対象から外す設定（除外設定）を解除する
- `unbound-update` が追加したファイアウォールの許可を取り消す（`unbound-update` が許可を追加した場合だけ）

インストール済みの `unbound` パッケージと、その設定（`/etc/unbound`）は、変更せずに残します。`unbound-update` 自体、その設定ファイル（`/etc/unbound-packager`）、記録と保存したパッケージ（`/var/lib/unbound-packager`）も残ります。変更の内容は「[unbound-update がシステムに加える変更](#unbound-update-がシステムに加える変更)」を参照してください。

目的に応じて、次のいずれかの手順で元に戻します。

### ① unbound-update と管理ファイルを削除し、現在の Unbound は残す

```
sudo unbound-update uninstall
sudo rm -rf /usr/local/sbin/unbound-update /etc/unbound-packager /var/lib/unbound-packager
```

インストール済みの Unbound は、そのまま動作を続けます。以降は `unbound-update` による更新が行われないため、OS 標準のパッケージで更新を受けたい場合は、②の手順を使います。

### ② OS 標準の unbound パッケージへ戻す

1. 除外設定を解除します。

   ```
   sudo unbound-update uninstall
   ```

2. インストール済みの unbound 関連のパッケージを、OS のリポジトリにあるバージョンに戻します。

   Rocky Linux 10：

   ```
   dnf list --installed '*unbound*'
   sudo dnf distro-sync パッケージ名...
   ```

   `dnf distro-sync` には、1 行目で表示されたパッケージ名（`unbound`、`unbound-libs` など）をすべて指定します。`dnf distro-sync` は、指定したパッケージを、有効なリポジトリにある最新のバージョンに合わせます（必要に応じてバージョンを下げます）。

   Ubuntu 26.04：

   ```
   sudo apt-get update
   apt list --installed '*unbound*'
   apt-cache policy unbound
   sudo apt-get install パッケージ名=バージョン...
   ```

   `apt-cache policy unbound` の `Version table` で、OS のリポジトリにあるバージョン（`+local` を含まないもの）のうち、最も新しいものを確認します。`apt-get install` には、2 行目で表示されたパッケージ（`unbound`、`libunbound8` など）をすべて、そのバージョンを付けて `パッケージ名=バージョン` の形で指定します。バージョンを下げるため、確認を求められたら、内容を確認してから続行してください。

3. 設定を確認してから unbound を再起動し、動作を確認します。

   ```
   sudo unbound-checkconf
   sudo systemctl restart unbound
   sudo unbound-update verify
   ```

   新しいバージョンにしかない設定項目を使っている場合は、`unbound-checkconf` が失敗することがあります。その場合は、設定を直してから再起動してください。

4. `unbound-update` が不要になったら、①の 2 行目のコマンドで削除します。

### ③ migrate を実行する前に導入を取りやめる

`migrate` を実行する前は、パッケージ、除外設定、ファイアウォールを変更していません。`unbound-update` 自体と、その設定ファイルや記録を削除するだけで元に戻ります。

```
sudo rm -rf /usr/local/sbin/unbound-update /etc/unbound-packager /var/lib/unbound-packager
```

`migrate` を実行した後は（途中で失敗した場合も含めて）、①または②の手順を使います。

## セキュリティとシステムへの影響

### 署名の検証で防げること

`unbound-update` は、埋め込みの公開鍵で `SHA256SUMS` の署名を検証してから、`SHA256SUMS` に記載された各ファイルの SHA-256 を照合します。`self-update` でも同じ検証と照合を行います。

- **検出できること**: 署名後にリリースのファイルが第三者に差し替えられた場合や、通信経路上で破損・改ざんされた場合は、検出して処理を中止します。
- **検出できないこと**: 検証できるのは「このリポジトリの署名鍵で署名された時点のままか」までです。署名は GitHub Actions のワークフロー内で行うため、リポジトリ管理者などワークフローの実行権限を持つ人物による差し替えは検出できません。また、`unbound-update` の初回取得時に使う公開鍵はこのリポジトリの文書からコピーするため、その時点で GitHub 上のリポジトリ自体が書き換えられていた場合も検出できません。

### OS 標準パッケージとの違い

このリポジトリのパッケージは各 OS の公式ソースパッケージをもとにしていますが、ビルドオプションと設定の一部を両 OS で統一しているため、OS 標準の `unbound` とは次の違いがあります。

- **SHA-1 検証の無効化（両 OS 共通）**: `--disable-sha1`（RFC 9905 に準拠）を指定しているため、SHA-1 系の署名（アルゴリズム 5 および 7）のみを使うゾーンは、DNSSEC 検証済みではなく未署名として扱われます。名前解決自体は可能ですが、応答に AD フラグは付きません。
- **IPsec モジュールの無効化（Rocky Linux 10）**: `--disable-ipsecmod` に合わせ、既定の `module-config` から `ipsecmod` を外しています。
- **OS 暗号ポリシーパッチの不適用（Rocky Linux 10）**: Fedora / RHEL 由来の暗号ポリシー適用パッチ（`system-tls` / `crypto-policies` 関連）を除外しているため、Unbound の TLS 設定は OS 全体の暗号ポリシー（`update-crypto-policies`）には追従せず、Unbound 上流の標準動作になります。
- **`harden-referral-path` の既定値（Rocky Linux 10）**: Rocky Linux 標準では `yes` ですが、上流および Ubuntu の既定値に合わせて `no` に統一しています（委任元のネームサーバー情報を追加で再検証しません）。

### unbound-update がシステムに加える変更

| 変更 | 場所 | 副作用 | 元に戻す方法 |
| --- | --- | --- | --- |
| OS 標準 unbound の除外（Rocky Linux 10） | `/etc/dnf/dnf.conf` の `[main]` の `excludepkgs` | OS のリポジトリの unbound 関連パッケージが `dnf` から見えなくなり、OS 側の修正は自動では適用されません | `sudo unbound-update uninstall`。手動の場合は、その行から unbound 関連のパッケージ名を削除します |
| OS 標準 unbound の除外（Ubuntu 26.04） | `/etc/apt/preferences.d/unbound-packager`（APT の優先度 -1） | OS のリポジトリの unbound 関連パッケージがインストールの候補から外れ、OS 側の修正は自動では適用されません | `sudo unbound-update uninstall`。手動の場合は、このファイルを削除します |
| unattended-upgrades からの除外（Ubuntu 26.04） | `/etc/apt/apt.conf.d/52unbound-packager` | unattended-upgrades が unbound 関連パッケージを自動更新しません | `sudo unbound-update uninstall`。手動の場合は、このファイルを削除します |
| ファイアウォールで DNS を許可 | Rocky Linux 10：firewalld の `dns` サービス（firewalld が動作している場合だけ）。Ubuntu 26.04：ufw の 53 番ポート（ufw が有効な場合だけ） | 53 番ポートへの接続を受け付けます | `sudo unbound-update uninstall`（`unbound-update` が許可を追加した場合だけ取り消します） |
| GitHub への HTTPS 通信 | DNS サーバーから GitHub への外向きの接続 | `update`、`migrate`、`check`、`self-update` の実行時に、リリースを取得するため GitHub へ HTTPS で接続します | これらのコマンドを実行しなければ、接続しません |

除外設定とファイアウォールの許可は、`migrate` の実行時に加えます。

## トラブルシューティング

| 表示されるメッセージ | 原因と対処 |
| --- | --- |
| `別の unbound-update が実行中です`（終了コード 75） | 同じサーバーで、別の `unbound-update` が実行中です。終了を待ってから再実行します |
| `設定ファイルに誤りが … 件あります`（終了コード 2） | 表示された行番号の誤りを直します。何も変更していません |
| `リリースに署名（SHA256SUMS.sig）がありません` | 署名のないリリースです。インストールしません |
| `SHA256SUMS の署名を検証できませんでした` | 署名が埋め込みの公開鍵と一致しません。インストールしません。時間をおいて再試行し、解消しない場合はリリースを確認してください。署名鍵が変更された場合は、「[取得と検証](#取得と検証)」の手順と `sudo install` の行で、新しい `unbound-update` を再インストールします（`init` は不要です） |
| `ssh-keygen がないため、リリースの署名を検証できません` | `openssh-clients`（Rocky Linux）または `openssh-client`（Ubuntu）をインストールします |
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
