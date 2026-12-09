import datetime
import json
import urllib.request

from .util import add_secret, log

COLORS = {"info": 0x3498DB, "success": 0x2ECC71, "warning": 0xF1C40F, "error": 0xE74C3C}


class Notifier:
    def __init__(self, webhook_url="", sender=None):
        self.url = webhook_url or ""
        add_secret(self.url)
        self.sender = sender or self._post
        self.sent = []

    def _post(self, url, payload):
        request = urllib.request.Request(
            url,
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json", "User-Agent": "unbound-packager/1.0"},
            method="POST",
        )
        with urllib.request.urlopen(request, timeout=20) as response:
            response.read()

    def send(self, severity, title, body=""):
        payload = {
            "embeds": [
                {
                    "title": title[:250],
                    "description": body[:3900],
                    "color": COLORS[severity],
                    "timestamp": datetime.datetime.now(datetime.timezone.utc).isoformat(),
                    "footer": {"text": "unbound-packager"},
                }
            ]
        }
        self.sent.append((severity, title, body))
        log(f"通知 [{severity}] {title}")
        if not self.url:
            return False
        try:
            self.sender(self.url, payload)
            return True
        except Exception as exc:
            log(f"通知を送信できませんでした（{type(exc).__name__}）。処理を続行します。")
            return False


def new_version(version, run_url):
    return ("info", f"Unbound の新しいバージョン {version} を検知しました", f"ビルドとテストを開始します。\n実行ログ: {run_url}")


def released(version, tag, summary, unpackaged, release_url):
    body = (
        f"バージョン {version} のビルドとテストに合格し、公開しました（{tag}）。\n\n{summary}\n\n"
        "更新するには、各 DNS サーバーで次を実行してください。1 台で動作を確認してから、残りのサーバーへ進めてください。\n"
        f"```\nsudo unbound-update update --version {version}\n```\nリリース: {release_url}"
    )
    if unpackaged:
        listing = "\n".join(unpackaged[:30])
        body += f"\n\nパッケージに含まれていないファイルがあります。上流で追加されたファイルの可能性があります。\n```\n{listing}\n```"
    return ("success", f"Unbound {version} を公開しました", body)


def failed(version, stage, detail, attempt, max_attempts, run_url):
    remaining = max_attempts - attempt
    if remaining > 0:
        tail = f"次回の実行で再試行します（自動再試行は残り {remaining} 回）。"
    else:
        tail = "自動再試行の上限に達しました。原因を調べてから、手動で実行してください。"
    return (
        "error",
        f"Unbound {version}: {stage}に失敗しました（{attempt}/{max_attempts} 回目）",
        f"{detail[-1200:]}\n\n{tail}\n実行ログ: {run_url}",
    )


def gave_up(version, max_attempts):
    return (
        "warning",
        f"Unbound {version}: 自動再試行を終了しました",
        f"{max_attempts} 回失敗し、自動再試行の上限に達しました。新しいバージョンが公開されるか、手動で実行するまで、このバージョンは自動ではビルドしません。",
    )


def heartbeat(upstream, published):
    return (
        "info",
        "定期実行は動いています（月次の確認）",
        f"上流の最新バージョン: {upstream}\n公開済みの最新リリース: {published or 'なし'}\nこの通知が毎月 1 日に届かない場合は、定期実行が止まっています。",
    )
