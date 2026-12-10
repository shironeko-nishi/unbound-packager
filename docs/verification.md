# 検証と出典

自動で確認していることと、このリポジトリの文書とコードが根拠にした出典の一覧です。

## 自動で確認していること

### 自動テスト（`python3 -I tests/run_all.py`）

| 対象 | 内容 |
| --- | --- |
| バージョン番号とリリースの判定 | バージョン番号の読み取り・公開済みの判定<br>再ビルドのビルド番号<br>失敗回数による自動再試行の打ち切り |
| パッチの扱い | 実際の `patch` と `git` を使った判定（`-p` の値の扱いを含む）<br>適用：そのまま適用・3-way マージで修正してから適用<br>適用しない：取り込み済み・このビルドの方針・Changelog・NLnet Labs のセキュリティアドバイザリ・上流のコミット |
| spec と debian の書き換え | バージョンと Release・パッチの宣言<br>`configure` の統一（ライブラリだけのビルドの扱いを含む）<br>`%changelog`・サーバー設定の統一・Maintainer の置き換え |
| 署名とライセンス | 上流の署名：テスト用の鍵での検証・鍵の指紋の照合・同梱した G2 の鍵をネットワークなしで使うこと<br>リリースの署名：署名と検証・鍵の不一致と署名のない公開の拒否・公開鍵が各所で同じであること<br>ライセンス：パッケージングのライセンスの検査 |
| `unbound-update` | 取得と検証：署名の検証（未署名・改ざん済み・別鍵で署名されたリリースの拒否）・SHA-256 の照合<br>更新：依存関係の事前確認・更新・名前解決の確認と再試行・切り戻し（ロールバック）<br>初回インストール：設定の移行・OS 標準の unbound の除外とその解除<br>そのほか：二重実行の防止<br>テストの環境：ローカルの HTTP サーバーと、`dnf`・`apt-get`・`systemctl` のモック（模擬コマンド）を使用 |
| 公開と通知 | リリースの組み立て・署名・公開の呼び出し<br>失敗の記録<br>通知の文面とシークレットのマスク（トークンを含む）<br>テストの環境：GitHub API のモックを使用 |
| 実行ログ | 判定結果の要約・`GITHUB_OUTPUT` への書き出しの表示・変更されたファイルの一覧（最大 10 件）<br>アノテーション：ビルドとテストの失敗時のエラー（`::error`）・定期実行の維持に失敗したときの警告（`::warning`）と HTTP ステータス・エスケープとマスク |
| リポジトリ | ワークフロー：外部のアクションが SHA で固定した公式の成果物のアクションだけであること・ジョブごとの権限・シークレットの渡し先・`release` の起動が手動と毎日 1 回の定期実行だけであること（cron が `docs/maintenance.md` と同じこと）<br>コード：コメントがないこと |

### `ci` ワークフロー（プルリクエストごと）

1. 自動テスト
2. 上流の最新バージョンの取得と、リリース署名鍵 G2 による署名の検証
3. Rocky Linux 10 と Ubuntu 26.04 のコンテナでのビルド（各 OS のソースパッケージを使い、パッチを判定する）
4. 両 OS のコンテナでのパッケージのテスト
   - 全サブパッケージのインストール
   - 統一したビルドオプションとサーバー設定
   - リンクされたモジュール、PIE と RELRO NOW、リンク先のライブラリ
   - ライセンス文書の同梱
   - 各コマンド、Python バインディング、`unbound-checkconf`
   - unbound ユニットの起動と安定稼働
   - 名前解決と DNSSEC の検証
5. 両 OS のコンテナでの `unbound-update` の実地テスト（実行ごとに作成する一時的な鍵でリリースに署名する）
   - 署名のないリリースの拒否
   - 初回インストール（migrate）と、OS 標準の unbound の除外
   - 設定の保存と移行
   - 更新（update）と、確認に失敗したときの切り戻し
   - 改ざんされたパッケージの拒否
   - `unbound-update` 自体の更新（self-update）
   - アンインストール（uninstall）

文書（`README.md`、`SECURITY.md`、`NOTICE.md`、`CLAUDE.md`、`LICENSE`、`docs/` 以下）だけを変えたプルリクエストでは、1 だけを行います。

ファイアウォールの操作は、コンテナでは実行できないため、実地テストに含まれません。

## 出典

情報取得日：2026年11月15日（上流の配布ページと署名鍵は 2026年11月14日）

出典はすべて一次情報（その事柄を定めたり発表したりした当事者自身が公開している情報）です。取得日が上の日付と異なるものは、「確認した箇所」に取得日を書いています。

### Unbound 上流とライセンス

| 内容 | 確認した箇所 | URL |
| --- | --- | --- |
| 上流の最新バージョンと、署名・チェックサムのファイル名 | 配布ページの一覧 | https://nlnetlabs.nl/downloads/unbound/ |
| リリース署名鍵 G2 の指紋と公開場所 | 告知 | https://www.nlnetlabs.nl/news/2025/Dec/09/keyroll-2025/ |
| リリース署名鍵 G2 の配布場所 | 鍵のファイル | https://nlnetlabs.nl/downloads/keys/releases-g2.asc |
| CVE の影響を受けるバージョン（パッチの判定に使う「Affects:」） | Security Advisories の各項目 | https://nlnetlabs.nl/projects/unbound/security-advisories/ |
| `--disable-sha1` で SHA-1 系の署名のゾーンが未署名扱いになること | 上流の開発者の投稿（公式のメーリングリスト） | https://lists.nlnetlabs.nl/pipermail/unbound-users/2021-May/007383.html |
| `harden-referral-path` の内容（参照経路上で出会うネームサーバーの NS レコードとアドレスを、追加の問い合わせで DNSSEC 検証すること）と、上流の既定値が `no` であること | 上流のリポジトリにある unbound.conf(5) の原稿の `harden-referral-path`（2026年12月10日取得） | https://raw.githubusercontent.com/NLnetLabs/unbound/master/doc/unbound.conf.5.in |
| Unbound の脆弱性の報告先 | NLnet Labs の「Security Report」 | https://nlnetlabs.nl/security-report/ |
| Unbound と同梱ファイルのライセンス、`debian/` 以下が GPL-3 以降であること | Debian 安定版の `debian/copyright` | https://metadata.ftp-master.debian.org/changelogs/main/u/unbound/stable_copyright |
| 対応するソースを必要な期間入手できるようにする義務 | GPL-3 第 6 条 d | https://www.gnu.org/licenses/gpl-3.0.txt |

### OS パッケージングと商標

| 内容 | 確認した箇所 | URL |
| --- | --- | --- |
| Rocky Linux 10 の unbound のソースパッケージの作り（`%autopatch -p2`、`%{gpgverify}` の鍵、`root.key` がトラストアンカーであること） | SRPM の spec の `%prep` と `%install` | https://dl.rockylinux.org/pub/rocky/10/AppStream/source/tree/Packages/u/unbound-1.24.2-7.el10_2.6.src.rpm |
| Fedora で、ライセンスの指定がない貢献の既定が MIT であること | Fedora Project Contributor Agreement | https://docs.fedoraproject.org/az/legal/fpca/ |
| Ubuntu の改変版を配るときの商標の扱い | Canonical の知的財産権の方針 | https://canonical.com/legal/intellectual-property-policy?format=md |
| RESF（Rocky Linux）の商標の指針 | 商標の利用指針 | https://wiki.rockylinux.org/team/design/branding/ |

### OS のパッケージ管理

| 内容 | 確認した箇所 | URL |
| --- | --- | --- |
| `dnf list --installed` でインストール済みのパッケージを表示できること、`dnf distro-sync` が指定したパッケージを有効なリポジトリの最新のバージョンに合わせる（必要に応じてバージョンを下げる）こと、パッケージの指定でグロブを使えること | DNF の「Command Reference」の「List Command」「Distro-Sync Command」と、「Specifying Packages」の「Globs」（2026年12月10日取得） | https://raw.githubusercontent.com/rpm-software-management/dnf/master/doc/command_ref.rst |
| `apt-get install` で `パッケージ名=バージョン` を指定するとバージョンを下げられること、`apt list --installed` でグロブを使えること、`apt-cache policy` でパッケージの優先度とバージョンを表示できること | APT の apt-get(8) の「install」、apt(8) の「list」、apt-cache(8) の「policy」の原稿（APT のリポジトリの GitHub ミラー、2026年12月10日取得） | https://raw.githubusercontent.com/Debian/apt/main/doc/apt-get.8.xml<br>https://raw.githubusercontent.com/Debian/apt/main/doc/apt.8.xml<br>https://raw.githubusercontent.com/Debian/apt/main/doc/apt-cache.8.xml |

### GitHub Actions とセキュリティ設定

| 内容 | 確認した箇所 | URL |
| --- | --- | --- |
| 公開リポジトリで標準のランナーが無料であること | 「GitHub Actions の課金」 | https://docs.github.com/en/billing/concepts/product-billing/github-actions |
| ランナーのラベル `ubuntu-26.04` | runner-images の「Available Images」の表 | https://raw.githubusercontent.com/actions/runner-images/main/README.md |
| `ubuntu-26.04` のランナーに Podman（5.7.0）と systemd（259.9）が入っていること | Ubuntu 26.04 のイメージの説明（イメージのバージョン 20261111.196.1） | https://raw.githubusercontent.com/actions/runner-images/main/images/ubuntu/Ubuntu2604-Readme.md |
| 定期実行の cron が既定では UTC で評価されること、毎時 0 分ちょうどなどの混雑時に遅延や実行のスキップが起きること | 「Events that trigger workflows」の「schedule」と、そこから読み込まれる共通の文面（`schedule-delay`、`actions-scheduled-workflow-example`）（2026年12月10日取得） | https://raw.githubusercontent.com/github/docs/main/content/actions/reference/workflows-and-actions/events-that-trigger-workflows.md<br>https://raw.githubusercontent.com/github/docs/main/data/reusables/actions/schedule-delay.md<br>https://raw.githubusercontent.com/github/docs/main/data/reusables/repositories/actions-scheduled-workflow-example.md |
| 公開リポジトリで、60 日間動きがないと定期実行が無効になること | 「ワークフローの無効化と有効化」 | https://docs.github.com/en/enterprise-server@3.16/actions/how-tos/manage-workflow-runs/disable-and-enable-workflows |
| ワークフローを止める「Disable workflow」と、元に戻す「Enable workflow」 | 「Disabling and enabling a workflow」の「Disabling a workflow」と「Enabling a workflow」（2026年12月1日取得） | https://raw.githubusercontent.com/github/docs/main/content/actions/how-tos/manage-workflow-runs/disable-and-enable-workflows.md |
| ジョブの `env` で `runner` コンテキストを使えないこと | 「Contexts reference」の「Context availability」の表 | https://raw.githubusercontent.com/github/docs/main/content/actions/reference/workflows-and-actions/contexts.md |
| ランナーの既定の環境変数 `RUNNER_TEMP` | 「Variables reference」の既定の環境変数の表 | https://raw.githubusercontent.com/github/docs/main/content/actions/reference/workflows-and-actions/variables.md |
| 実行ログにエラーや警告のアノテーションを出すコマンド（`::error`、`::warning`）、ログのグループ化（`::group::`、`::endgroup::`）、指定できるパラメーター（`title` など） | 「Workflow commands for GitHub Actions」の「Setting an error message」「Setting a warning message」「Grouping log lines」と、そこから読み込まれる共通の文面（`message-parameters`、`message-annotation-explanation`）（2026年12月9日取得） | https://raw.githubusercontent.com/github/docs/main/content/actions/reference/workflows-and-actions/workflow-commands.md<br>https://raw.githubusercontent.com/github/docs/main/data/reusables/actions/message-parameters.md<br>https://raw.githubusercontent.com/github/docs/main/data/reusables/actions/message-annotation-explanation.md |
| ワークフローコマンドのエスケープ（メッセージでは `%`、CR、LF、パラメーターの値ではさらに `:` と `,`） | `actions/toolkit` の `packages/core/src/command.ts` の `escapeData` と `escapeProperty`、`Command.toString`（2026年12月9日取得） | https://raw.githubusercontent.com/actions/toolkit/main/packages/core/src/command.ts |
| 成果物は REST API では作れず、アクションで保存すること | 「REST API endpoints for GitHub Actions artifacts」 | https://raw.githubusercontent.com/github/docs/main/content/rest/actions/artifacts.md |
| `actions/upload-artifact` v7.0.2 のコミットと入力（`name`、`path`、`if-no-files-found`、`retention-days`） | タグ v7.0.2 の `action.yml` | https://raw.githubusercontent.com/actions/upload-artifact/cf430e030ddbb5b0abf93d22962f4752f3646cd9/action.yml |
| `actions/download-artifact` v8.0.2 のコミットと入力（`name`、`path`） | タグ v8.0.2 の `action.yml` | https://raw.githubusercontent.com/actions/download-artifact/9000827ccba6bdab643e8b6fd33ac0654aef8333/action.yml |
| リポジトリの「Actions permissions」の選択肢の表記、許可するアクションの書き方（`OWNER/REPOSITORY@TAG-OR-SHA`、`,` 区切り）、自分のアカウントのアクションだけを許可すると GitHub が作成したアクションも使えなくなること、`*` でバージョンを問わず許可できること | GitHub 公式ドキュメント（`github/docs` リポジトリ）の該当ページと共通パーツ（`data/reusables/actions/` の `allow-specific-actions-intro`、`actions-use-policy-settings`、`policy-label-for-select-actions-workflows`）（2026年11月19日取得） | https://github.com/github/docs/blob/main/content/repositories/managing-your-repositorys-settings-and-features/enabling-features-for-your-repository/managing-github-actions-settings-for-a-repository.md<br>https://github.com/github/docs/blob/main/data/reusables/actions/allow-specific-actions-intro.md |
| フォークからのプルリクエストのワークフローを承認する設定の表記（「Approval for running fork pull request workflows from contributors」、`Require approval for all external contributors`）と、ワークフローの権限の既定を設定する「Workflow permissions」 | GitHub 公式ドキュメント（`github/docs` リポジトリ）の同じページの「Controlling changes from forks to workflows in public repositories」「Setting the permissions of the `GITHUB_TOKEN` for your repository」と共通パーツ（`data/reusables/actions/` の `workflows-from-public-fork-setting`、`workflows/github-token-access`）（2026年12月10日取得） | https://raw.githubusercontent.com/github/docs/main/content/repositories/managing-your-repositorys-settings-and-features/enabling-features-for-your-repository/managing-github-actions-settings-for-a-repository.md<br>https://raw.githubusercontent.com/github/docs/main/data/reusables/actions/workflows-from-public-fork-setting.md<br>https://raw.githubusercontent.com/github/docs/main/data/reusables/actions/workflows/github-token-access.md |
| 外部の貢献者のワークフローに承認が必要なこと | 「公開フォークからのワークフロー実行の承認」 | https://docs.github.com/en/enterprise-server@3.12/actions/managing-workflow-runs-and-deployments/managing-workflow-runs/approving-workflow-runs-from-public-forks |
| パスの条件でワークフローをスキップすると、必須のチェックが「Pending」のまま残ること（`paths-ignore` を使わない理由） | 「Troubleshooting required status checks」の表 | https://raw.githubusercontent.com/github/docs/main/content/pull-requests/how-tos/merge-and-close-pull-requests/troubleshooting-required-status-checks.md |
| 非公開の脆弱性報告を、公開リポジトリの管理者が有効にできること、有効にする手順、報告の通知を受ける条件 | 「Configuring private vulnerability reporting for a repository」の冒頭、「Enabling or disabling private vulnerability reporting for a repository」、通知の節（手順と通知は 2026年11月30日取得） | https://raw.githubusercontent.com/github/docs/main/content/code-security/how-tos/report-and-fix-vulnerabilities/configure-vulnerability-reporting/configure-for-a-repository.md |
| 報告する人が「Security」から「Report a vulnerability」で非公開の報告を送ること | 報告の手順（再利用される文書の断片） | https://raw.githubusercontent.com/github/docs/main/data/reusables/security-advisory/reporting-a-vulnerability-non-admin.md |
| Dependabot alerts を有効にする手順と、有効にすると依存関係のグラフが作成されること | 「Dependabot alerts」と「Configuring Dependabot alerts」の「Enabling or disabling Dependabot alerts for a repository」（2026年11月30日取得） | https://raw.githubusercontent.com/github/docs/main/content/code-security/concepts/supply-chain-security/dependabot-alerts.md<br>https://raw.githubusercontent.com/github/docs/main/content/code-security/how-tos/secure-your-supply-chain/secure-your-dependencies/configure-dependabot-alerts.md |
| GitHub Actions のアラートが、SHA で固定したアクションには出ないこと | 依存関係のグラフの対応表の注記（再利用される文書の断片、2026年11月30日取得） | https://raw.githubusercontent.com/github/docs/main/data/reusables/dependabot/dependabot-alert-actions-semver.md |
| Dependabot の設定ファイルの置き場所（`.github/dependabot.yml` または `.github/dependabot.yaml`）と、必須の項目（`version`、`updates`、`package-ecosystem`、`directory`、`schedule.interval`） | 「About the dependabot.yml file」の「Where to store the dependabot.yml file」、「Dependabot options reference」の「Required keys」（2026年11月30日取得） | https://raw.githubusercontent.com/github/docs/main/content/code-security/concepts/supply-chain-security/about-the-dependabot-yml-file.md<br>https://raw.githubusercontent.com/github/docs/main/content/code-security/reference/supply-chain-security/dependabot-options-reference.md |
| `github-actions` で `directory` を `/` にすると `.github/workflows` を調べ、アクションの参照（バージョン番号やコミット）を新しいバージョンに書き換えるプルリクエストを出すこと | 「Keeping your actions up to date with Dependabot」、「Dependabot version updates」の「Updates for actions」（2026年11月30日取得） | https://raw.githubusercontent.com/github/docs/main/content/code-security/how-tos/secure-your-supply-chain/secure-your-dependencies/auto-update-actions.md<br>https://raw.githubusercontent.com/github/docs/main/content/code-security/concepts/supply-chain-security/dependabot-version-updates.md |
| `groups` の `patterns` に合う更新を 1 つのプルリクエストにまとめること、`*` を使えること | 「Dependabot options reference」の「groups」と「patterns and exclude-patterns」（2026年11月30日取得） | https://raw.githubusercontent.com/github/docs/main/content/code-security/reference/supply-chain-security/dependabot-options-reference.md |
| Code scanning の既定のセットアップの手順、前提、無効にする手順 | 「Configuring default setup for code scanning」と、「Results different than expected」の「Disable CodeQL」（2026年11月30日取得） | https://raw.githubusercontent.com/github/docs/main/content/code-security/how-tos/find-and-fix-code-vulnerabilities/configure-code-scanning/configure-code-scanning.md<br>https://raw.githubusercontent.com/github/docs/main/content/code-security/reference/code-scanning/troubleshoot-analysis-errors/results-different-than-expected.md |
| 既定のセットアップがワークフローのファイルを作成しないことと、解析が動く契機 | 「About setup types for code scanning」の「About default setup」（2026年11月30日取得） | https://raw.githubusercontent.com/github/docs/main/content/code-security/concepts/code-scanning/setup-types.md |
| CodeQL が Python と GitHub Actions のワークフローを解析できること | 対応言語の一覧（再利用される文書の断片、2026年11月30日取得） | https://raw.githubusercontent.com/github/docs/main/data/reusables/code-scanning/codeql-languages-bullets.md |

### 署名・暗号ツール

| 内容 | 確認した箇所 | URL |
| --- | --- | --- |
| `ssh-keygen -Y sign` と `-Y verify`、`allowed_signers` の書式（`namespaces=`） | ssh-keygen(1) の `-Y sign`、`-Y verify`、「ALLOWED SIGNERS」 | https://man.openbsd.org/ssh-keygen.1 |
| Rocky Linux 10 で `ssh-keygen` が openssh に入っていて、openssh-clients が openssh を必要とすること | BaseOS のパッケージ情報（primary.xml）の、各パッケージのファイルと依存関係（2026年11月20日取得） | https://dl.rockylinux.org/pub/rocky/10/BaseOS/x86_64/os/repodata/repomd.xml が示す primary.xml |
