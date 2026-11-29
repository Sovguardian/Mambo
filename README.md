# MAMBO

**A custom voice chat client built on the Mumble protocol.**

Mambo brings its own interface, features and a few unusual ideas to the Mumble experience. Voice chat, text messaging, custom emoji packs, additional encryption, a built-in local server and more.

**Version:** 0.5.0  
**Platform:** Windows 10/11 (primary), Linux and macOS (with limitations)  
**Languages:** English, Russian

---

## Features

- **Voice chat** — Push-to-talk, voice activation, individual volume controls and automatic reconnection.
- **Noise suppression** — Built-in RNNoise noise reduction and automatic gain control.
- **Text chat** — Messages, private messages, emoji autocomplete and notifications.
- **Custom emoji packs** — Import your own emoji collections. Packs are stored locally and do not require server synchronization.
- **Media embeds** — Share images, GIFs, videos and webpage previews directly in chat.
- **Additional encryption** — Encrypt text messages and voice communication between Mambo users.
- **Statistics** — Keep track of your voice activity, messages, calls, favourite emoji and more.
- **Achievements** — An achievement system with progress tracking and rarity levels.
- **Local server** — Host your own Mumble server directly from Mambo, with built-in administration tools.
- **Customizable interface** — Themes, accent colours, animations and other settings.

## Installation

### Requirements

- Windows 10 or Windows 11 (recommended).
- Python 3.12.0.

Download Python from the official website:

[Python 3.12.0 — Official Download](https://www.python.org/downloads/release/python-3120/)

### Getting started

1. Download the Mambo source code from this repository.
2. Extract the archive into a folder of your choice.
3. Make sure Python 3.12.0 is installed.
4. Run `run.bat`.

The launcher automatically installs the required Python dependencies and starts Mambo.

You can also launch the application directly using `main.py`, but I strongly recommend using `run.bat` instead.

## Using a local server

Mambo includes support for hosting your own Mumble server using Murmur.

To use this feature, you need to download the Mumble server software separately:

[Mumble — Official Downloads](https://www.mumble.info/downloads/)

After downloading the server software:

1. Extract the server files.
2. Open Mambo and find the local server controls.
3. Let Mambo locate the server executable automatically, or specify its location manually.
4. Configure your server settings and start it.

You can manage your local server directly from Mambo, including:

- Starting and stopping the server.
- Configuring its name, password, welcome message and user limit.
- Creating, renaming and deleting channels.
- Moving, muting, kicking and banning users.
- Managing registered users and backups.

Mambo also provides connection addresses for your local network and external connections.

**Note:** If you want friends outside your local network to connect, you may need to configure port forwarding on your router or use a VPN.

## Additional encryption

Mambo features an additional encryption layer that works between Mambo clients.

It supports both text and voice encryption:

- Text messages are encrypted before being sent to the server.
- Voice communication is encrypted frame by frame.
- Multiple encryption keys can be used.
- Users can create their own keys using a shared password.

Regular Mumble clients cannot decode Mambo-encrypted messages or voice communication.

**Important:** This is an additional layer of encryption, not a replacement for a complete security solution. Encryption keys are static, and the server can still observe connection metadata such as usernames, channels and activity times.

## Emoji packs

Mambo supports custom emoji packs that are stored locally on each client.

You can import packs from ZIP archives or folders containing image files. Multiple packs can be enabled simultaneously, with a configurable priority order.

This means you can have your own collection of emoji without requiring other users or the server to install anything.

## Statistics

Mambo keeps local statistics about your activity, including:

- Time spent in voice channels.
- Time spent speaking and listening.
- Number of calls and messages.
- Favourite servers, channels and emoji.
- Voice and text encryption activity.
- Daily activity charts.

Statistics are stored locally and can be disabled or deleted at any time.

## Localization

Mambo currently supports English and Russian.

Custom translations can also be added using the localization files.

## Troubleshooting

If Mambo fails to start or behaves unexpectedly:

1. Make sure Python 3.12.0 is installed.
2. Try launching the application through `run.bat`.
3. Check `mambo.log` for diagnostic information.
4. Use the built-in diagnostic tools if available.

If you encounter a problem, consider reporting it in the repository's Issues section.

---

**MAMBO-MAMBO!**
