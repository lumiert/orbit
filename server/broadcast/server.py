from __future__ import annotations

import json
import mimetypes
import shutil
import subprocess
import time
from datetime import datetime
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from server.broadcast.stream import build_current_payload


def run_local_player(config: dict, host: str = "0.0.0.0", port: int = 80) -> int:
	def handler_factory(*args, **kwargs):
		return OrbitPlayerHandler(config, *args, **kwargs)

	try:
		httpd = ThreadingHTTPServer((host, port), handler_factory)
	except PermissionError:
		print(
			f"Permission denied on port {port}. Try another port (e.g. --port 8080) "
			"or run with elevated privileges."
		)
		return 1

	print(f"ORBIT local player running at http://{host}:{port}")
	print("Press Ctrl+C to stop.")

	try:
		httpd.serve_forever()
	except KeyboardInterrupt:
		print("Stopping local player...")
	finally:
		httpd.server_close()

	return 0


class OrbitPlayerHandler(BaseHTTPRequestHandler):
	protocol_version = "HTTP/1.1"

	def __init__(self, config: dict, *args, **kwargs):
		self.config = config
		super().__init__(*args, **kwargs)

	def do_GET(self):
		if self.path == "/":
			self._send_html(self._index_html())
			return

		if self.path.startswith("/api/current"):
			payload = build_current_payload(self.config)
			self._send_json(payload)
			return

		if self.path.startswith("/stream/live"):
			self._send_live_stream()
			return

		if self.path.startswith("/stream/current"):
			self._send_current_stream()
			return

		self.send_error(HTTPStatus.NOT_FOUND, "Not found")

	def _send_current_stream(self) -> None:
		payload = build_current_payload(self.config)
		track_path = payload.get("current_track_path")
		if not track_path:
			self.send_error(HTTPStatus.NOT_FOUND, "No active music track for current schedule")
			return

		file_path = Path(str(track_path))
		if not file_path.exists() or not file_path.is_file():
			self.send_error(HTTPStatus.NOT_FOUND, f"Track not found: {file_path}")
			return

		content_type, _ = mimetypes.guess_type(str(file_path))
		self.send_response(HTTPStatus.OK)
		self.send_header("Content-Type", content_type or "application/octet-stream")
		self.send_header("Content-Length", str(file_path.stat().st_size))
		self.end_headers()

		with file_path.open("rb") as fp:
			self.wfile.write(fp.read())

	def _send_live_stream(self) -> None:
		ffmpeg_bin = shutil.which("ffmpeg")
		if not ffmpeg_bin:
			self.send_error(
				HTTPStatus.SERVICE_UNAVAILABLE,
				"ffmpeg is required for /stream/live (MP3 CBR transcoding)",
			)
			return

		initial_payload = build_current_payload(self.config)
		if not initial_payload.get("current_track_path"):
			self.send_error(
				HTTPStatus.SERVICE_UNAVAILABLE,
				"No active music track for current schedule",
			)
			return

		self.send_response(HTTPStatus.OK)
		self.send_header("Content-Type", "audio/mpeg")
		self.send_header("Transfer-Encoding", "chunked")
		self.send_header("Cache-Control", "no-cache")
		self.send_header("Connection", "keep-alive")
		self.end_headers()

		audio_cfg = self.config.get("audio", {}) if isinstance(self.config, dict) else {}
		bitrate = int(audio_cfg.get("bitrate", 128))
		sample_rate_hz = int(audio_cfg.get("sample_rate_hz", 44100))
		channels = int(audio_cfg.get("channels", 2))

		try:
			while True:
				payload = build_current_payload(self.config)
				track_path = payload.get("current_track_path")
				track_info = payload.get("current_track") or {}

				if not track_path:
					time.sleep(0.5)
					continue

				file_path = Path(str(track_path))
				if not file_path.exists() or not file_path.is_file():
					time.sleep(0.5)
					continue

				started_at_raw = track_info.get("started_at")
				if not started_at_raw:
					time.sleep(0.5)
					continue

				try:
					started_at = datetime.fromisoformat(str(started_at_raw))
				except ValueError:
					time.sleep(0.5)
					continue

				elapsed = max(0.0, (datetime.now() - started_at).total_seconds())
				track_token = self._track_token(payload)
				self._stream_track_transcoded(
					ffmpeg_bin=ffmpeg_bin,
					file_path=file_path,
					start_offset_seconds=elapsed,
					bitrate=bitrate,
					sample_rate_hz=sample_rate_hz,
					channels=channels,
					track_token=track_token,
				)
		except (BrokenPipeError, ConnectionResetError):
			return

	def _stream_track_transcoded(
		self,
		ffmpeg_bin: str,
		file_path: Path,
		start_offset_seconds: float,
		bitrate: int,
		sample_rate_hz: int,
		channels: int,
		track_token: str,
	) -> None:
		cmd = [
			ffmpeg_bin,
			"-hide_banner",
			"-loglevel",
			"error",
			"-nostdin",
			"-re",
			"-ss",
			f"{max(0.0, start_offset_seconds):.3f}",
			"-i",
			str(file_path),
			"-vn",
			"-ac",
			str(max(1, channels)),
			"-ar",
			str(max(8000, sample_rate_hz)),
			"-c:a",
			"libmp3lame",
			"-b:a",
			f"{max(8, bitrate)}k",
			"-f",
			"mp3",
			"pipe:1",
		]

		proc = subprocess.Popen(
			cmd,
			stdout=subprocess.PIPE,
			stderr=subprocess.DEVNULL,
		)

		try:
			if proc.stdout is None:
				return

			while True:
				chunk = proc.stdout.read(16 * 1024)
				if not chunk:
					break
				self._write_chunk(chunk)

				latest = build_current_payload(self.config)
				if self._track_token(latest) != track_token:
					proc.terminate()
					break
		finally:
			if proc.poll() is None:
				proc.kill()
			try:
				proc.wait(timeout=2)
			except subprocess.TimeoutExpired:
				pass

	def _track_token(self, payload: dict) -> str:
		path = str(payload.get("current_track_path") or "")
		info = payload.get("current_track") or {}
		started_at = str(info.get("started_at") or "")
		return f"{path}|{started_at}"

	def _write_chunk(self, data: bytes) -> None:
		header = f"{len(data):X}\r\n".encode("ascii")
		self.wfile.write(header)
		self.wfile.write(data)
		self.wfile.write(b"\r\n")
		self.wfile.flush()

	def _send_json(self, payload: dict) -> None:
		raw = json.dumps(payload, ensure_ascii=True).encode("utf-8")
		self.send_response(HTTPStatus.OK)
		self.send_header("Content-Type", "application/json; charset=utf-8")
		self.send_header("Content-Length", str(len(raw)))
		self.end_headers()
		self.wfile.write(raw)

	def _send_html(self, html: str) -> None:
		raw = html.encode("utf-8")
		self.send_response(HTTPStatus.OK)
		self.send_header("Content-Type", "text/html; charset=utf-8")
		self.send_header("Content-Length", str(len(raw)))
		self.end_headers()
		self.wfile.write(raw)

	def _index_html(self) -> str:
		return """<!doctype html>
<html lang=\"en\">
<head>
  <meta charset=\"utf-8\" />
  <meta name=\"viewport\" content=\"width=device-width, initial-scale=1\" />
  <title>ORBIT Local Player</title>
</head>
<body>
	<h1>ORBIT Local Player</h1>
	<pre id=\"status\">Loading...</pre>
	<audio id=\"player\" controls autoplay>
		<source id=\"source\" src=\"/stream/live\" />
		Your browser does not support audio playback.
	</audio>
  <script>
		const statusEl = document.getElementById('status');
    const player = document.getElementById('player');
    const source = document.getElementById('source');
		let currentTrackPath = null;

    async function refresh() {
      const res = await fetch('/api/current');
      const data = await res.json();

			statusEl.textContent = JSON.stringify(data, null, 2);

			if (data.current_track_path && data.current_track_path !== currentTrackPath) {
				currentTrackPath = data.current_track_path;
				source.src = `/stream/live?ts=${Date.now()}`;
				player.load();
				player.play().catch(() => {});
      }
    }

    refresh();
		setInterval(refresh, 3000);
  </script>
</body>
</html>
"""

