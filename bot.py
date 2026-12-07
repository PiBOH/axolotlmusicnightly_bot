#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Post the nightly Axolotl Music APKs to Telegram.

The nightlies live on the `apk-nightly` branch of the source repository: the
`Nightly APK` workflow replaces that branch on every run with the two signed
APKs of the commit it built and a `nightly.json` record (version, version code,
channel, commit, build time, size and SHA-256 of each APK). This script reads
that record, posts each APK as a document with a short caption, then one text
message with the details the caption cannot hold.

Nothing is tagged, released or edited here: the branch is a build artefact, and
a build is identified by its commit, not by its name.

Usage:
  python3 bot.py --stamp    print the stamp of the current nightly and exit
  python3 bot.py            post it

Environment:
  TELEGRAM_BOT_TOKEN  bot token from @BotFather (required to post)
  TELEGRAM_CHAT_ID    channel to post to (default: @axolotlmusic)
  TELEGRAM_THREAD_ID  optional message_thread_id for forum topics
  SOURCE_REPO         GitHub repository holding the branch (default: PiBOH/axolotl-music)
  NIGHTLY_BRANCH      branch that carries the nightlies (default: apk-nightly)
  FORCE               "1" posts even when the stamp says it was posted already

Exit code is 0 only when every APK and the summary were posted.
"""

import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid

SOURCE_REPO = os.environ.get("SOURCE_REPO", "PiBOH/axolotl-music")
NIGHTLY_BRANCH = os.environ.get("NIGHTLY_BRANCH", "apk-nightly")
BOT_TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN", "")
CHAT_ID = os.environ.get("TELEGRAM_CHAT_ID") or "@axolotlmusic"
THREAD_ID = (os.environ.get("TELEGRAM_THREAD_ID") or "").strip()

RECORD_URL = f"https://raw.githubusercontent.com/{SOURCE_REPO}/{NIGHTLY_BRANCH}/nightly.json"
RAW_BASE = f"https://raw.githubusercontent.com/{SOURCE_REPO}/{NIGHTLY_BRANCH}/"
TG_BASE = "https://api.telegram.org/bot" + BOT_TOKEN

CAPTION_LIMIT = 1000


def read_record():
    with urllib.request.urlopen(RECORD_URL, timeout=60) as response:
        return json.load(response)


def stamp_of(record):
    """What makes this nightly different from the previous one."""
    return f"{record.get('commit', '')[:12]}-{record.get('builtAt', '')}"


def human_size(size):
    value = float(size)
    for unit in ("B", "KB", "MB", "GB"):
        if value < 1024 or unit == "GB":
            return f"{value:.0f} {unit}" if unit == "B" else f"{value:.1f} {unit}"
        value /= 1024
    return f"{value:.1f} GB"


def flavour(name):
    if name.endswith("-gms.apk"):
        return "GMS (with the Play Services car descriptor)"
    if name.endswith("-foss.apk"):
        return "FOSS (without Play Services)"
    return "APK"


def post_document(path, filename, caption):
    boundary = "----axolotl" + uuid.uuid4().hex
    fields = {"chat_id": CHAT_ID, "caption": caption, "parse_mode": "HTML"}

    if THREAD_ID:
        fields["message_thread_id"] = THREAD_ID

    body = bytearray()
    for key, value in fields.items():
        body += (
            f"--{boundary}\r\n"
            f'Content-Disposition: form-data; name="{key}"\r\n\r\n'
            f"{value}\r\n"
        ).encode("utf-8")
    with open(path, "rb") as handle:
        payload = handle.read()
    body += (
        f"--{boundary}\r\n"
        f'Content-Disposition: form-data; name="document"; filename="{filename}"\r\n'
        f"Content-Type: application/vnd.android.package-archive\r\n\r\n"
    ).encode("utf-8")
    body += payload
    body += f"\r\n--{boundary}--\r\n".encode("utf-8")

    request = urllib.request.Request(
        TG_BASE + "/sendDocument",
        data=bytes(body),
        headers={"Content-Type": f"multipart/form-data; boundary={boundary}"},
    )
    with urllib.request.urlopen(request, timeout=300) as response:
        answer = json.load(response)
    if not answer.get("ok"):
        raise RuntimeError(f"sendDocument failed for {filename}: {answer}")


def post_message(html):
    data = urllib.parse.urlencode(
        {
            "chat_id": CHAT_ID,
            "text": html,
            "parse_mode": "HTML",
            "disable_web_page_preview": "true",
            **({"message_thread_id": THREAD_ID} if THREAD_ID else {}),
        }
    ).encode("utf-8")
    request = urllib.request.Request(
        TG_BASE + "/sendMessage",
        data=data,
        headers={"Content-Type": "application/x-www-form-urlencoded"},
    )
    with urllib.request.urlopen(request, timeout=120) as response:
        answer = json.load(response)
    if not answer.get("ok"):
        raise RuntimeError(f"sendMessage failed: {answer}")


def download(name, target):
    url = RAW_BASE + urllib.parse.quote(name)
    with urllib.request.urlopen(url, timeout=300) as response, open(target, "wb") as out:
        out.write(response.read())


def main():
    if "--stamp" in sys.argv:
        print(stamp_of(read_record()))
        return 0

    if not BOT_TOKEN:
        print("TELEGRAM_BOT_TOKEN is not set", file=sys.stderr)
        return 2

    record = read_record()
    version = record.get("version", "?")
    code = record.get("versionCode", "?")
    commit = record.get("commit", "")[:12]
    built_at = record.get("builtAt", "")
    apks = record.get("apks") or []
    if not apks:
        print("nightly.json names no APK", file=sys.stderr)
        return 1

    posted = 0
    for apk in apks:
        name = apk.get("name", "")
        if not name.endswith(".apk"):
            continue
        target = os.path.join(os.environ.get("RUNNER_TEMP", "/tmp"), name)
        download(name, target)
        caption = (
            f"<b>Axolotl Music — nightly {version}</b>\n"
            f"{flavour(name)}\n"
            f"version code {code} · commit <code>{commit}</code>"
        )
        post_document(target, name, caption[:CAPTION_LIMIT])
        posted += 1
        time.sleep(1)

    lines = [
        f"<b>Axolotl Music — nightly {version}</b>",
        f"Built {built_at} from commit <code>{commit}</code>",
        f"Package <code>com.piboh.axolotl</code> · version code {code}",
        "",
    ]
    for apk in apks:
        lines.append(
            f"<code>{apk.get('sha256', '')[:30]}…</code> {apk.get('name', '')} "
            f"({human_size(apk.get('size', 0))})"
        )
    lines += [
        "",
        f"Download: https://github.com/{SOURCE_REPO}/tree/{NIGHTLY_BRANCH}",
        "A nightly is a build of the branch, not a release.",
    ]
    post_message("\n".join(lines))
    print(f"posted {posted} APK(s) for nightly {version} ({stamp_of(record)})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
