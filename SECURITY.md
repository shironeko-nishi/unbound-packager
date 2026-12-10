# セキュリティ

## このリポジトリについて

このリポジトリが公開する Unbound のパッケージは、個人による非公式のビルドです。NLnet Labs、Rocky Enterprise Software Foundation、Red Hat、Canonical、Debian のいずれとも関係がありません。無保証です。

## 報告先

| 対象 | 報告先 |
| --- | --- |
| Unbound 本体の脆弱性 | NLnet Labs に報告してください。手順は [https://nlnetlabs.nl/security-report/](https://nlnetlabs.nl/security-report/) にあります |
| このリポジトリの脆弱性（パッケージング、ビルドと公開の仕組み、`unbound-update`、リリースの署名） | このリポジトリの「Security」タブの「Report a vulnerability」から、非公開で報告してください |

- 公開の Issue やプルリクエストには、脆弱性の詳細を書かないでください。
- このリポジトリに由来しない問題（Rocky Linux や Ubuntu のパッケージングに元からある問題など）は、それぞれの配布元に報告してください。
- 個人による運用のため、報告への返信や修正の時期は約束できません。

## サポートの範囲

| 対象 | 範囲 |
| --- | --- |
| リリース | 最新のリリースのみ。過去のリリースはソースコードを入手できるように残していますが、修正の対象外です |
| OS | Rocky Linux 10 と Ubuntu 26.04 |
| Unbound の脆弱性の修正 | 上流が修正版を公開した後、このリポジトリのビルドに取り込みます。独自の修正パッチは作成しません |

## リリースの検証方法

各リリースの `SHA256SUMS` には、このリポジトリ専用の鍵で署名しています（`SHA256SUMS.sig`）。公開鍵は `packaging/keys/release-signing.pub` にあり、`unbound-update` にも埋め込んでいます。署名の検証と SHA-256 の照合の手順は、[docs/usage.md](docs/usage.md) の「取得と検証」を参照してください。
