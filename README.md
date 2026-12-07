# Axolotl Music — nightly bot

[![Post the nightly APKs](https://github.com/PiBOH/axolotlmusicnightly_bot/actions/workflows/nightly-upload.yml/badge.svg)](https://github.com/PiBOH/axolotlmusicnightly_bot/actions/workflows/nightly-upload.yml)

Posts the nightly APKs of [Axolotl Music](https://github.com/PiBOH/axolotl-music)
to Telegram, the way [axolotlmusic_bot](https://github.com/PiBOH/axolotlmusic_bot)
posts the releases.

## What it posts

- both signed APKs of the night: `AxolotlMusic-<version>-nightly-gms.apk` and
  `-foss.apk`, each as a document with a short caption;
- one summary message: version, version code, commit, size and SHA-256 of both.

## Where they come from

The `apk-nightly` branch of `PiBOH/axolotl-music`. The `Nightly APK` workflow of
that repository replaces the branch on every run with the two signed APKs of the
commit it built (signed with the release keystore, checked with `aapt2 dump
badging` and `apksigner verify`) plus `nightly.json`, the record this bot reads.

A nightly is a build of a branch, not a release: nothing is tagged here, and a
build is identified by its commit, not by its name.

## When

Every 24 hours at 05:30 UTC, after the nightly build, and on demand from the
Actions tab. `force` reposts a build that was already posted; without it the
build stamp (commit + build time) is cached, so a quiet day posts nothing twice.

## Secrets

Repository settings → Secrets and variables → Actions:

| secret | value |
|---|---|
| `TELEGRAM_BOT_TOKEN` | the token of the nightly bot from @BotFather |
| `TELEGRAM_CHAT_ID` | the channel to post to (default `@axolotlmusic`) |
| `TELEGRAM_THREAD_ID` | optional, for a forum topic |

## Local use

```bash
python3 bot.py --stamp   # the stamp of the current nightly
python3 bot.py           # post it
```
