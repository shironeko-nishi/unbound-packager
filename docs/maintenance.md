# リポジトリの運用

このリポジトリを運用する人（管理者、またはフォークした人）向けの手順です。

## 構成

```
.github/workflows/release.yml   毎日の定期実行と手動実行。検知、ビルド、テスト、署名、公開、通知
.github/workflows/ci.yml        プルリクエスト用。自動テスト、ビルド、テスト（公開しない）
.github/dependabot.yaml         Dependabot の設定。ワークフローのアクションの新しいバージョンを週に 1 回調べる
lib/ubp/                        バージョン番号、パッチの判定、spec と debian の書き換え、署名の検証、リリースの署名、通知、公開
packaging/                      統一オプション（options.json）、rpm と deb の作成、コンテナ内テスト
packaging/keys/                 NLnet Labs のリリース署名鍵 G2、このリポジトリのリリース署名の公開鍵
containers/                     ビルド用とテスト用のコンテナの定義
server/unbound-update           DNS サーバーに置く 1 ファイルのコマンド
tests/                          自動テスト（python3 -I tests/run_all.py）
```

### `release` ワークフローのジョブ

ジョブごとに、必要な権限だけを付けています。ワークフロー全体の既定は読み取り専用です。

| ジョブ | 行うこと | 権限 | 受け取るシークレット |
| --- | --- | --- | --- |
| `detect` | 上流の新しいバージョンの検知 | `contents: read`、`issues: read` | 通知のステップだけが `DISCORD_WEBHOOK_URL` |
| `build` | 自動テスト、ビルド、パッケージのテスト。作ったパッケージを Actions の成果物として保存 | `contents: read` | なし（トークンも渡しません） |
| `publish` | 成果物の取得、`SHA256SUMS` への署名、リリースの公開 | `contents: write` | 署名のステップだけが `RELEASE_SIGNING_KEY` |
| `record` | 成功または失敗の記録（Issue）と通知 | `contents: read`、`issues: write` | 通知のステップだけが `DISCORD_WEBHOOK_URL` |
| `keepalive` | 定期実行の維持 | `actions: write` | `DISCORD_WEBHOOK_URL` |

ジョブの間で成果物を受け渡すため、GitHub 公式の `actions/upload-artifact` と `actions/download-artifact` を、コミットの SHA で固定して使います。外部のアクションはこの 2 つだけです。成果物は 7 日で消えます。

## 流れ

1. `release` ワークフローが毎日 2:07（日本時間）ごろに上流のバージョンを調べます（「定期実行」）。手動でも実行できます。
2. 新しいバージョンがあれば、両 OS のパッケージをコンテナでビルドし、テストします。
3. 両方に合格したら、`SHA256SUMS` に署名し、リリースとして公開して、Discord に通知します。
4. ビルドやテストに失敗したら、「ビルド失敗: Unbound 1.26.2」のような題の Issue に記録し、次の実行でもう一度試します。3 回失敗したら、自動の再試行をやめます。

## 注意事項

- **このリポジトリで公開したパッケージは、DNS サーバーに root 権限で導入されます。** GitHub のアカウントでは二要素認証を有効にし、`main` を保護してください。
- **このリポジトリは公開されています。** DNS サーバーの IP アドレス、ホスト名、ローカルの名前、Webhook URL を、リポジトリ、Issue、プルリクエストに書かないでください。

## 初期設定

画面の項目名は変わることがあるため、目的を先に書いています。

### Discord の Webhook URL を登録する

目的: 通知先をリポジトリの中ではなく GitHub のシークレットに置く。

1. リポジトリの「Settings」→「Secrets and variables」→「Actions」を開きます。
2. 「New repository secret」で、名前を `DISCORD_WEBHOOK_URL`、値を Webhook URL にして登録します。

登録しなければ通知しません（エラーにもなりません）。戻すには、このシークレットを削除します。

### Actions の設定を確かめる

目的: 外部の人のプルリクエストが勝手にワークフローを動かさないようにする。`release` が使うアクションを必要な 2 つだけ許可する。

1. 「Settings」→「Actions」→「General」を開きます。
2. フォークからのプルリクエストのワークフローについて、外部の貢献者すべてに承認を求める設定を選びます。
3. ワークフローの権限の既定を、読み取り専用にします。
4. 「Actions permissions」で「Allow（アカウント名）, and select non-（アカウント名）, actions and reusable workflows」を選び、その下の「Allow or block specified actions and reusable workflows」に次の 1 行を書いて、「Save」を押します。自分のアカウントのアクションだけを許可する「Allow（アカウント名） actions and reusable workflows」のままでは、GitHub が作ったアクションも使えないため、`release` が「not allowed」というエラーで止まります。

   ```
   actions/upload-artifact@cf430e030ddbb5b0abf93d22962f4752f3646cd9, actions/download-artifact@9000827ccba6bdab643e8b6fd33ac0654aef8333
   ```

   この 1 行はワークフローと同じコミットの SHA で書きます。`actions/upload-artifact@*` のように書くと、どのバージョンでも使えるようになります。「Allow actions created by GitHub」にはチェックを入れません。GitHub が作ったアクションすべてが使えるようになるためです。戻すには、「Allow（アカウント名） actions and reusable workflows」を選び直して「Save」を押します（`release` は動かなくなります）。

`ci` ワークフロー自体にも、フォークからのプルリクエストでは動かない条件を入れています。シークレットはフォークから起動されたワークフローには渡りません。

### `main` を保護する

目的: 自動化の仕組みや第三者が、`main` を直接書き換えられないようにする。公開するパッケージは `main` からだけ作られます。

1. 「Settings」→「Rules」→「Rulesets」（または「Branches」）で、`main` を対象にした規則を作ります。
2. 次を有効にします。
   - プルリクエストを必須にする（必要な承認の数は 0。管理者自身がマージします）
   - 強制プッシュを禁止する
   - ブランチの削除を禁止する

副作用: 管理者自身も `main` へ直接プッシュできなくなります。戻すには、この規則を無効にします。

### 非公開の脆弱性報告を有効にする

目的: `SECURITY.md` で案内している「Report a vulnerability」から、脆弱性を非公開で報告できるようにする。

1. 「Settings」→「Advanced Security」を開きます。
2. 「Private vulnerability reporting」の右の「Enable」を押します。

報告の通知を受けるには、リポジトリの「Watch」で「All Activity」を選ぶか、「Custom」で「Security alerts」を選びます。戻すには、同じ場所で「Disable」を押します（報告を受け付けなくなります）。

### Dependabot alerts を有効にする

目的: 依存しているものに脆弱性が見つかったときに、通知を受ける。

1. 「Settings」→「Advanced Security」を開きます。
2. 「Dependabot alerts」の右の「Enable」を押します。

GitHub Actions のアラートはバージョン番号で指定したアクションにだけ出ます。このリポジトリのアクションはコミットの SHA で固定しているため、今はアラートの対象がありません。依存するものが増えたときのために有効にしておきます。アラートを有効にしても、プルリクエストは作られません。戻すには、同じ場所で「Disable」を押します。

### Code scanning を有効にする

目的: Python のコードとワークフローにある、よくある脆弱性や誤りを、CodeQL で見つける。

1. 「Settings」→「Advanced Security」を開きます。
2. 「CodeQL analysis」の右の「Set up」を押し、「Default」を選びます。
3. 言語に Python と GitHub Actions が入っていることを確かめ、「Enable CodeQL」を押します。

ワークフローのファイルは増えません。解析は、有効にしたとき、`main` へのプッシュ、`main` 向けのプルリクエスト（フォークからのものを除く）、毎週の定期実行で動きます。プルリクエストには `ci` とは別に CodeQL のチェックが付きます。戻すには、「CodeQL analysis」の右のメニュー（「…」）で「Disable CodeQL」を選びます。

### リリースの署名鍵を登録する

目的: 公開する `SHA256SUMS` に署名し、DNS サーバーの `unbound-update` がリリースの差し替えを検出できるようにする。

1. 手元の安全な場所で、パスフレーズのない ed25519 の鍵を作ります。

   ```
   ssh-keygen -t ed25519 -N "" -C "unbound-packager release" -f unbound-packager-release
   ```

2. 「Settings」→「Secrets and variables」→「Actions」で、名前を `RELEASE_SIGNING_KEY`、値を秘密鍵のファイル（`unbound-packager-release`）の中身全体にして登録します。
3. 公開鍵（`unbound-packager-release.pub` の 1 行）を、次の 4 か所に書き、プルリクエストで出します。
   - `packaging/keys/release-signing.pub`
   - `server/unbound-update` の `RELEASE_SIGNING_KEY`
   - `README.md` と `docs/usage.md` の `allowed_signers` の行
4. 秘密鍵のファイルはシークレットに登録したら手元から消すか、オフラインの場所に保管します。

4 か所の公開鍵が同じであることは、自動テストで確かめています。シークレットがない、または公開鍵と対応しない場合は、`publish` ジョブが署名の段階で止まり、公開しません。

鍵を替えると、古い鍵を埋め込んだ `unbound-update` は、新しいリリースの署名を確かめられなくなります。各サーバーで、`docs/usage.md` の「導入」の手順で `unbound-update` を入れ直す必要があります。鍵が漏れた疑いがあるときは、すぐにシークレットを削除し、新しい鍵に替えてください。

## 最初のリリース

`ci` が通り、リリースの署名鍵を登録してから行います。`release` には毎日の定期実行が入っています。フォークした場合など、準備が終わる前に動かしたくないときは、「Actions」→「release」で「Disable workflow」を選んでおき、準備が終わったら「Enable workflow」で戻します。

1. リポジトリの「Actions」→「release」→「Run workflow」を開き、そのまま実行します。
2. 終わると、「Releases」に `v1.26.2-1` のようなタグのリリースができ、Discord に通知が届きます。
3. 失敗した場合は、「ビルド失敗: Unbound 1.26.2」のような題の Issue ができます。Issue に書かれた実行の記録を見て、原因を調べます。

## 日常の運用

| したいこと | 方法 |
| --- | --- |
| 同じバージョンを作り直す（OS 側の修正を取り込む） | 「Actions」→「release」→「Run workflow」で、バージョンを入れ、作り直しにチェックを入れる |
| バージョンを指定してビルドする | 同じ画面で、バージョンだけを入れる |
| 定期実行の時刻を変える、止める | 「定期実行」を参照 |

- 作り直すと、ビルド番号が上がります（`v1.26.2-2`、rpm は `2.local`、deb は `+local2`）。
- リリースは削除しません。deb には GPL-3 のパッケージング（`debian/` 以下）が含まれ、バイナリを受け取った人が、対応するソースを必要な期間入手できるようにする義務があるためです（GPL-3 第 6 条）。各リリースには、バイナリと同じ場所にソースパッケージを置いています。
- 失敗の記録（Issue）は公開されます。内容はビルドのログの要約です。
- **毎月 1 日に「定期実行は動いています」という通知が届きます。** 届かなければ、定期実行が止まっています。GitHub は、公開リポジトリで 60 日間動きがないと、定期実行を自動で無効にします。「Actions」→「release」で有効化し直してください。

### 定期実行

`release` は毎日 2:07（日本時間）ごろに動きます。時刻は、`release.yml` の `on:` にある次の 2 行の cron（UTC で書く）で決めています。

```
  schedule:
    - cron: "7 17 * * *"
```

GitHub の混雑で遅れることがあります。毎時 0 分ちょうどは混み合う時間に当たり、遅れたり、実行が取りやめられたりしやすいため、避けています。

- 時刻を変えるには、`release.yml` とこの文書の cron を同じ値に直すプルリクエストを出します。値が違うと、自動テスト（`test_release_runs_by_hand_or_on_the_documented_schedule`）が失敗します。
- 止めるには、「Actions」→「release」で「Disable workflow」を選びます（手動実行もできなくなります）。ワークフローから定期実行をなくす場合は、この 2 行を消し、自動テストも直すプルリクエストを出します。

### Dependabot のプルリクエスト

Dependabot は、週に 1 回、ワークフローのアクションの新しいバージョンを調べます（`.github/dependabot.yaml`）。新しいバージョンがあれば、ワークフローの SHA を書き換えるプルリクエストを出します。2 つのアクションの更新は 1 つのプルリクエストにまとめます。

このプルリクエストは、そのままでは `ci` の自動テストが失敗します。ワークフローの SHA と、「Actions の設定を確かめる」の許可の 1 行が合わなくなるためです。次の順で取り込みます。

1. 新しいバージョンの変更点を、アクションのリリースノートで確かめます。
2. 同じブランチで、「Actions の設定を確かめる」の許可の 1 行と、`docs/verification.md` の出典のアクションの行を、新しい SHA とバージョンに直します。
3. リポジトリの設定の許可に、新しい SHA を足します。古い SHA はマージするまで残します。
4. `ci` が通ったらマージし、設定から古い SHA を消します。

Dependabot の更新を止めるには、`.github/dependabot.yaml` を消すプルリクエストを出します。

## うまくいかないとき

| 症状 | 原因と対処 |
| --- | --- |
| `release` が「パッチ … は … 当て直せませんでした」で失敗する | OS 側のパッチが新しいバージョンと衝突しています。人の判断が必要です。原因を調べ、パッチの扱いを直します |
| `release` が「サブパッケージが欠けています」で失敗する | 上流か OS 側のパッケージングが変わっています。同上 |
| `release` が「パッケージングのライセンスが想定と違います」で失敗する | OS 側のライセンスの表記が変わっています。公開してよい条件かを確かめてから、許可リストを見直します |
| `release` が「The actions … are not allowed in …」で止まる | リポジトリの設定で、`release` が使うアクションが許可されていません。「Actions の設定を確かめる」の 4 のとおりに設定します |
| `release` が「シークレット RELEASE_SIGNING_KEY がないため、リリースに署名できません」で失敗する | シークレットを登録します（「リリースの署名鍵を登録する」） |
| `release` が「署名をリポジトリの公開鍵（…）で確かめられませんでした」で失敗する | シークレットの秘密鍵と、`packaging/keys/release-signing.pub` の公開鍵が対応していません。どちらかを直します |
| 通知が届かない | シークレット `DISCORD_WEBHOOK_URL` を確かめます。毎月 1 日の通知も届かなければ、定期実行が無効になっています |

## 直すときに守ること

- 処理は Python で書き、`-I` で動かす。モジュール名を標準ライブラリと重ねない。
- tar を展開するときは、`./` を取り除き、`..` と絶対パスを拒否する。
- 二重実行はロックファイルで防ぐ。
- ある OS のパッケージがそろっていないバージョンは、公開しない。
- ワークフローの `run:` の中に `${{ }}` を直接書かない（`env:` で渡す）。
- 外部のアクションは `actions/upload-artifact` と `actions/download-artifact` をコミットの SHA で固定して使うものだけにする。SHA を変えたときは、「Actions の設定を確かめる」の許可の 1 行も同じ SHA に直し、リポジトリの設定も書き換える。
- ビルドとテストのジョブには、書き込みの権限、トークン、シークレットを渡さない。

変更はプルリクエストで出します。`ci` ワークフローが自動テスト、実ビルド、パッケージのテスト、`unbound-update` の実地テストを行います。

`README.md`、`SECURITY.md`、`NOTICE.md`、`CLAUDE.md`、`LICENSE`、`docs/` 以下だけを変えたプルリクエストでは、`ci` は自動テストだけを行い、ビルド以降を省きます（ジョブは成功になります）。自動テストは文書の中身も確かめるため、省きません。変更されたファイルを調べられなかったときと、手動で実行したときは、すべて行います。
