# unbound-update の使い方

DNS サーバーにパッケージを導入し、更新するための手順です。対応する OS は Rocky Linux 10 と Ubuntu 26.04 です。

以下、リポジトリを `shironeko-nishi/unbound-packager` として書きます。フォークして使う場合は、読み替えてください。

## 導入

署名の確認には `ssh-keygen` が必要です。多くの環境では最初から入っています。ない場合は、Rocky Linux では openssh-clients（`ssh-keygen` を含む openssh も一緒に入ります）、Ubuntu では openssh-client を導入してください。

まず、ファイルを取得して確かめます。

```
cd ~
curl -fsSLO https://github.com/shironeko-nishi/unbound-packager/releases/latest/download/unbound-update
curl -fsSLO https://github.com/shironeko-nishi/unbound-packager/releases/latest/download/SHA256SUMS
curl -fsSLO https://github.com/shironeko-nishi/unbound-packager/releases/latest/download/SHA256SUMS.sig
echo 'unbound-packager namespaces="unbound-packager-release" ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAIPo9E4zPNh46kOUFbk8L9L4EcHQcr5mzWUR7TEhtwmiy unbound-packager release' > allowed_signers
ssh-keygen -Y verify -f allowed_signers -I unbound-packager -n unbound-packager-release -s SHA256SUMS.sig < SHA256SUMS
sha256sum --ignore-missing -c SHA256SUMS
```

`ssh-keygen` が `Good "unbound-packager-release" signature for unbound-packager` で始まる行を表示し、`sha256sum` が `unbound-update: OK` と表示したことを確かめてください。どちらかが失敗したら、ここで止めて、導入しないでください。

確かめられたら、導入して設定します。

```
sudo install -m 755 unbound-update /usr/local/sbin/unbound-update
rm unbound-update SHA256SUMS SHA256SUMS.sig allowed_signers
sudo unbound-update init --repository shironeko-nishi/unbound-packager
sudoedit /etc/unbound-packager/unbound-update.conf
```

- `allowed_signers` に書く公開鍵はこのリポジトリの `packaging/keys/release-signing.pub` と同じものです。`unbound-update` にも同じ鍵が埋め込まれていて、以後の更新では毎回この鍵で署名を確かめます。
- 取得の途中で新しいリリースが出ると、ファイルの組み合わせが合わず、署名の確認に失敗します。その場合は最初からやり直してください。
- `sudo unbound-update` が見つからないと表示された場合は、`sudo /usr/local/sbin/unbound-update` のようにフルパスで実行してください。
- 戻すには `sudo rm -rf /usr/local/sbin/unbound-update /etc/unbound-packager /var/lib/unbound-packager` を実行します。

設定ファイルの項目は次のとおりです。

| セクション | キー | 意味 | 既定 |
| --- | --- | --- | --- |
| `[source]` | `repository` | 取得元のリポジトリ（所有者/名前） | 必須 |
| `[packages]` | `install` | 導入するパッケージ名（空白区切り） | 実行に必要なもの（開発用と dracut を除く） |
| `[checks]` | `resolve` | 名前解決を確かめる名前（空白区切り） | `example.com` |
| `[checks]` | `dnssec_valid` | 検証済み（AD）になるはずの名前。空なら確認しない | `nlnetlabs.nl` |
| `[checks]` | `dnssec_bogus` | SERVFAIL になるはずの、署名が壊れた名前。空なら確認しない | 空 |
| `[checks]` | `local` | 確認に加えるローカルの名前（空白区切り） | なし |
| `[checks]` | `lan_address` | このサーバーの LAN 側の IP アドレス。書くと、ここにも問い合わせる | 空 |
| `[checks]` | `stable_seconds` | 起動後に動き続けているかを確かめる秒数 | 15 |
| `[migrate]` | `old_config_dir` | 旧サーバーの設定ディレクトリ | 自動判定 |

- 知らないキーや不正な値があると、行番号を付けてまとめて表示し、何も変えずに止まります。
- `lan_address` を書くと、ファイアウォールと `access-control` を通る経路も確かめられます。書くことを勧めます。
- `dnssec_bogus` にはわざと署名を壊してある公開の名前を書きます。書く前に、`dig +dnssec 名前` が SERVFAIL になることを確かめてください。既定では空です。

## 最初の導入

最初は `update` ではなく `migrate` を実行します。

```
sudo unbound-update migrate
```

`migrate` は次のことを行います。

1. パッケージを取得して SHA-256 を照合し、依存関係を確かめます（ここまではサーバーを変更しません）。
2. パッケージを導入します。
3. `unbound-checkconf` を実行します。
4. OS 標準の unbound を自動更新の対象から外し、ファイアウォールで DNS を許可します（内容は「副作用と戻し方」）。
5. unbound を起動し、動き続けることと名前解決を確かめます。

別のサーバーの設定を引き継ぐ場合は、元のサーバーで `sudo unbound-update save --output ファイル` を実行して設定を保存し、新しいサーバーで `sudo unbound-update migrate --config ファイル` を実行します。設定ディレクトリが `/etc/unbound` 以外だった場合は、設定の中のそのパスを `/etc/unbound` に置き換えます。

## 更新

```
sudo unbound-update update --version 1.26.2
```

`update` は次のことを行います。

1. リリースの `SHA256SUMS` とその署名を取得し、埋め込んだ公開鍵で署名を確かめます。続いて `manifest.json` とパッケージを取得して照合します。署名がない、署名が合わない、または照合が合わない場合は、何も変えずに止まります。
2. 依存関係を確かめます。Ubuntu で解決できないときは、パッケージの一覧を 1 回更新（`apt-get update`）してから、もう一度確認します。それでも解決できなければ、unbound を止めずに、ここで中止します。
3. 設定を退避し、パッケージを入れ替えます。
4. `unbound-checkconf` を実行し、unbound が起動して動き続けることと、名前解決を確かめます。名前解決の確認に失敗したときは、上流との通信の一時的な失敗かもしれないため、`unbound-control flush_bogus` で検証に失敗した応答のキャッシュを消してから、10 秒おきに最大 5 回確かめ直します（全体で 1 分ほど）。確かめ直して成功したときは、その回数を表示します。
5. どれかに失敗したら、元のバージョンと設定へ切り戻します（終了コード 1）。切り戻しにも失敗した場合は、その旨を表示します（終了コード 3）。

`--version` を省くと、公開されている最新バージョンになります。

複数のサーバーがある場合は、1 台で更新して様子を見てから、残りを更新してください。同じバージョンに不具合があれば、全台が影響を受けます。

## そのほかのコマンド

| したいこと | コマンド |
| --- | --- |
| 導入済みのバージョンと、公開されている最新バージョンを見る | `sudo unbound-update check` |
| サーバーの状態を確かめる | `sudo unbound-update verify` |
| 直前のバージョンへ手動で戻す | `sudo unbound-update rollback`（パッケージだけを戻し、設定は変えません） |
| `unbound-update` 自体を更新する | `sudo unbound-update self-update` |
| 除外設定とファイアウォールの許可を元に戻す | `sudo unbound-update uninstall` |

サーバーには直前のバージョンのパッケージを 1 世代分残しています。

## 署名と照合で確かめられること

`unbound-update` は、埋め込んだ公開鍵で `SHA256SUMS` の署名を確かめてから、`SHA256SUMS` で各ファイルを照合します。`self-update` も同じ手順で確かめます。

- リリースのファイルが署名のあとで差し替えられた場合は、検出して止まります。
- 確かめられるのは、ファイルがこのリポジトリの署名鍵で署名されたときのままであることまでです。署名は GitHub Actions の中で行うため、このリポジトリのワークフローを動かせる人は署名もでき、その人による差し替えは検出できません。
- 最初に導入するときの公開鍵は、このリポジトリから取得します。GitHub 上のリポジトリそのものが書き換えられた場合は、検出できません。

## 副作用と戻し方

| 変更 | 場所 | 副作用 | 戻し方 |
| --- | --- | --- | --- |
| OS 標準 unbound の除外（Rocky） | `/etc/dnf/dnf.conf` の `[main]` の `excludepkgs` | OS のリポジトリの unbound 関連が `dnf` から見えなくなり、OS 側の修正は自動では入りません | `sudo unbound-update uninstall`。手動なら、その行から unbound 関連の名前を消します |
| OS 標準 unbound の除外（Ubuntu） | `/etc/apt/preferences.d/unbound-packager`（優先度 -1）、`/etc/apt/apt.conf.d/52unbound-packager`（unattended-upgrades の除外） | 同上 | `sudo unbound-update uninstall`。手動なら 2 つのファイルを消します |
| ファイアウォールで DNS を許可 | Rocky: firewalld の dns サービス。Ubuntu: ufw が有効な場合だけ 53 | 53 番への接続を受け付けます | `sudo unbound-update uninstall`（`unbound-update` が許可した場合だけ取り消します） |
| 統一したビルドオプション | パッケージ | `--disable-sha1` により、SHA-1 系の署名（アルゴリズム 5 と 7）だけのゾーンは、検証済みではなく未署名として扱われます。名前解決はできますが、AD フラグは付きません | OS 標準のパッケージへ戻すか、`packaging/options.json` を変えて作り直します |
| Rocky の既定設定の変更 | パッケージ | `module-config` から `ipsecmod` が外れ、TLS は OS の暗号ポリシーに従わなくなります。`harden-referral-path` が `no`（上流と Ubuntu の既定）になり、名前解決の途中で受け取ったネームサーバーの情報を、追加で検証しません | 同上 |
| GitHub への外向きの接続 | DNS サーバー | 更新のたびに、GitHub へ HTTPS で接続します | 更新しなければ接続しません |

`uninstall` は、導入済みの unbound のパッケージと設定を残します。

## うまくいかないとき

| 症状 | 原因と対処 |
| --- | --- |
| `別の unbound-update が実行中です`（終了コード 75） | 同じサーバーで、もう 1 つ動いています。終わるのを待ちます |
| `リリースに署名（SHA256SUMS.sig）がありません` | 署名のないリリースです。導入しません |
| `SHA256SUMS の署名を確かめられませんでした` | 署名が埋め込んだ公開鍵と合いません。導入しません。時間をおいてやり直し、続くならリリースを確かめてください。署名鍵が替わった場合は、新しい `unbound-update` を「導入」の手順で入れ直します |
| `ssh-keygen がないため、リリースの署名を確かめられません` | openssh-clients（Rocky Linux）または openssh-client（Ubuntu）を導入します |
| `SHA-256 が一致しません` | 取得したファイルが `SHA256SUMS` と違います。導入しません。時間をおいてやり直し、続くならリリースを確かめてください |
| `取得できませんでした` | GitHub へ接続できません。サーバーから `curl -I https://github.com` で確かめます |
| `まだ unbound-update で導入したバージョンがありません` | 最初は `update` ではなく `migrate` を実行します |
| `依存関係を解決できません` | OS が古い可能性があります。`dnf update` や `apt upgrade` のあとでやり直します |
| `対応していない OS です` | Rocky Linux 10 と Ubuntu 26.04 だけに対応しています |
