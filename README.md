# RTSP HLS Telegram Camera Pipeline

A small reference project that connects an RTSP camera to a browser through MediaMTX, HLS, and an HTTPS tunnel. The static dashboard only opens the player page; it does not receive or proxy video.

## Data flow

```text
RTSP camera → MediaMTX on your computer → HLS/player endpoint → HTTPS tunnel → browser
                                                                  ↑
                                      static dashboard (optional static host)
```

The dashboard is optional. You can serve the `dashboard/` folder locally or publish it with any static hosting provider. The camera, MediaMTX, and tunnel must run on a computer that can reach the camera. Video flows from that computer through the tunnel to the viewer.

## What is included

- `dashboard/`: static stream URL entry page. The URL is saved in that browser's local storage.
- `mediamtx.yml.example`: illustrative local MediaMTX path configuration. Replace the example source with your camera's RTSP URL and keep the real file private.
- No hosting-provider configuration is required; publish the `dashboard/` directory as static files.
- `scripts/telegram_bridge.py`: optional Telegram link delivery, `/link`, `/status`, and endpoint state-change alerts.
- `scripts/run_tunnel.py`: starts a tunnel command, watches its output for an HTTPS link, and forwards new links through the bot.
- `compose.yaml` and `Dockerfile`: run the Telegram bot as a persistent Docker Compose service.

## Prerequisites

- An RTSP camera or another RTSP source you are authorized to view.
- MediaMTX installed on the computer that can access the camera.
- An HTTPS tunnel provider that can forward a public URL to the local MediaMTX HTTP/HLS port.
- A modern browser. HTTPS is needed for a remotely hosted dashboard to open a remote stream.

## Setup overview

1. Download MediaMTX for your operating system from its official project release page.
2. Copy `mediamtx.yml.example` to `mediamtx.yml` beside the MediaMTX executable.
3. Edit the private config and replace the example RTSP source with your camera's RTSP URL. Do not commit this private config.
4. Start MediaMTX and confirm the configured path is available locally. The example uses path `camera` and HLS port `8888`.
5. Start your tunnel and forward its public HTTPS endpoint to `localhost:8888`.
6. Open `dashboard/` locally or deploy it as a static site. Paste `https://YOUR-TUNNEL-HOST/camera/index.m3u8` into the dashboard.
7. If MediaMTX authentication is enabled, sign in when the browser player prompts you.

Exact commands and tunnel syntax depend on your operating system and tunnel provider. Follow their current documentation. The dashboard accepts the HLS playlist URL and opens the corresponding MediaMTX player page.

## Optional Telegram bot

The bot sends the current tunnel link to one configured chat, answers `/link` and `/status`, and checks the HLS endpoint once per minute for reachability changes. It does not send video or camera credentials. A `401` or `403` means the endpoint answered but requires or denies authentication; it does not prove that a viewer can sign in. Alerts report a status change; they do not restart MediaMTX or the tunnel.

1. Create a bot with Telegram's BotFather and keep its token private.
2. Copy `.env.example` to `.env`, fill in `TELEGRAM_BOT_TOKEN` and `TELEGRAM_CHAT_ID`, and use a private chat.
3. Start the bot service with `docker compose up -d --build`.
4. Run your tunnel command through the helper so it forwards the printed HTTPS URL to Telegram automatically. This example uses Tunnl; replace the command after `--` with your tunnel provider's command:

   ```powershell
   python scripts/run_tunnel.py -- ssh -t -R 80:localhost:8888 stable@proxy.tunnl.gg
   ```

The helper keeps the tunnel process attached to the terminal. When it sees an HTTPS URL in the tunnel output, it sends that URL to Telegram and saves it in the Docker named volume. If your provider does not print its URL to standard output, use the manual `docker compose run --rm telegram-bot --publish-link "https://YOUR-TUNNEL-HOST"` command instead. The bot must stay running to answer commands and send status-change alerts. View its logs with `docker compose logs -f telegram-bot`; stop it with `docker compose down`. Keep `.env` private and out of Git. Without Docker, run the bot and publish-link command directly after setting the same environment variables.

## Serve the dashboard

For local preview, open `dashboard/index.html` in a browser. For a public page, publish the contents of `dashboard/` with any static hosting service. The dashboard is plain HTML, CSS, and JavaScript and has no build step.

## Security and privacy

- Never commit real camera URLs, usernames, passwords, tunnel hostnames, private certificates, or local configuration.
- A public tunnel can make a camera reachable from the internet. Require server-side authentication and share the URL only with intended viewers.
- Do not put credentials into the dashboard URL. The browser stores the stream URL locally; anyone with access to that browser profile may see it.
- HTTPS protects the browser-to-tunnel connection, but it does not make an unauthenticated stream private.
- Use only cameras and networks you own or are authorized to access.

## Limitations

- This is a small self-hosted demo, not a managed streaming service.
- Availability depends on the host computer, camera network, MediaMTX process, and tunnel session staying online.
- Tunnel URLs may change or expire. Paste the current URL into the dashboard when that happens.
- Browser compatibility and latency depend on MediaMTX, the tunnel provider, and the network.

## License

This project uses the MIT License. MIT allows reuse, modification, and distribution when the copyright and license notice are retained; it also disclaims warranty and liability. See the [Open Source Initiative's MIT license page](https://opensource.org/license/mit).
