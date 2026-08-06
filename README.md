# 🪐 ORBIT
Open Radio Broadcasting Infrastructure Technology

## Current Scope

- Server-side CLI only
- SQLite for programs and weekly schedule
- `system.json` for technical settings (bitrate, paths, DB)
- `user.json` for customizable station info (name, description)
- Streaming, API, auth, users and client are out of scope for now

## Broadcast Behavior (Current)

- The local player follows the real current time and active schedule block.
- For music blocks, tracks are chosen randomly from the block genre folder.
- A track is selected only if its estimated duration fits inside the remaining block time.
- Manual override is supported with `schedule set-next-track <file>`.
- Player page (`/`) shows real data from `/api/current`.
- Live streaming endpoint is `/stream/live` (continuous radio stream).
- `/stream/live` is transcoded to MP3 CBR using configured `audio.bitrate`.
- `ffmpeg` must be installed on the host for live streaming.
- Track durations are resolved with `ffprobe` to keep schedule transitions accurate.
- `/stream/live` returns `503` when there is no active music block at the current time.

## Quick Start

```bash
python -m server.main system init
python -m server.main system status
python -m server.main schedule add-program "Morning Show" --description "Daily opening" --category "show"
python -m server.main schedule set-slot monday 08:00 10:00 "Morning Show" --mode ao-vivo
python -m server.main schedule set-slot monday 10:00 11:00 "Morning Show" --mode gravada
python -m server.main library add-genre rock
python -m server.main library add-genre "Antigas anos 80" ./media/especiais/antigas-anos-80
python -m server.main schedule add-music-block "Rock Hour" --genre rock
python -m server.main schedule set-music-slot monday 12:00 13:00 "Rock Hour"
python -m server.main schedule day monday
python -m server.main schedule set-next-track ./media/musicas/rock/song1.mp3
python -m server.main schedule week
python -m server.main schedule skip-next
python -m server.main broadcast start --host 0.0.0.0 --port 80
```

## Simplified CLI Command

To use `orbit system status` directly:

```bash
chmod +x orbit
mkdir -p ~/.local/bin
ln -sf "$PWD/orbit" ~/.local/bin/orbit
```

Then run:

```bash
orbit system status
orbit schedule week
orbit schedule skip-next
orbit broadcast start --port 80
```

## Useful Commands

- `system init`
- `system status`
- `settings show`
- `settings set system audio.bitrate 192`
- `settings set user station.name "ORBIT FM"`
- `library paths`
- `library add-genre <nome> [pasta-opcional]`
- `library genres`
- `library remove-genre <nome>`
- `schedule add-program ...`
- `schedule list-programs`
- `schedule set-slot ...`
- `schedule day <weekday>`
- `schedule add-music-block <nome> --genre <genero>`
- `schedule list-music-blocks`
- `schedule set-music-slot ...`
- `schedule edit-music-slot <weekday> <bloco> <novo-inicio> <novo-fim> [--from-start <inicio-antigo>] [--notes ...|--clear-notes]`
- `schedule remove-slot <weekday> <HH:MM> [--kind all|program|music]`
- `schedule clear-day <weekday> [--kind all|program|music]`
- `schedule remove-music-block <nome>`
- `schedule set-next-track <arquivo>`
- `schedule set-next-track <arquivo> --now` (forca tocar imediatamente)
- `schedule week`
- `schedule skip-next`
- `broadcast start --port 80`