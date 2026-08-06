from __future__ import annotations

import json
import random
import shutil
import subprocess
import wave
from datetime import datetime
from pathlib import Path
from typing import Any

from server.database.connection import db_session


WEEKDAY_NAMES = {
	0: "monday",
	1: "tuesday",
	2: "wednesday",
	3: "thursday",
	4: "friday",
	5: "saturday",
	6: "sunday",
}


_DURATION_CACHE: dict[str, tuple[int, int, float]] = {}


def build_current_payload(config: dict) -> dict[str, Any]:
	with db_session(config) as conn:
		now = datetime.now()
		active_entries = _find_active_entries(conn, now)
		entry = None
		track_path = None
		track_info = None

		for candidate in active_entries:
			if candidate["entry_type"] == "music_block":
				candidate_track_path, candidate_track_info = _resolve_current_music_track(conn, config, candidate, now)
				if candidate_track_path:
					entry = candidate
					track_path = candidate_track_path
					track_info = candidate_track_info
					break
				continue

			# Program blocks can be active but do not produce music tracks.
			if entry is None:
				entry = candidate

		next_entry = _find_next_entry(conn, now)

	return {
		"now": now.isoformat(timespec="seconds"),
		"current_entry": entry,
		"next_entry": next_entry,
		"current_track_path": track_path,
		"current_track": track_info,
	}


def _find_current_entry(conn, token: str | None) -> dict[str, Any] | None:
	if not token:
		return None

	if token.startswith("p"):
		row = conn.execute(
			"""
			SELECT ws.id, ws.weekday, ws.start_time, ws.end_time, p.name AS entry_name,
				'program' AS entry_type
			FROM weekly_schedule ws
			JOIN programs p ON p.id = ws.program_id
			WHERE ws.id = ?
			""",
			(int(token[1:]),),
		).fetchone()
	else:
		row = conn.execute(
			"""
			SELECT wms.id, wms.weekday, wms.start_time, wms.end_time, mb.name AS entry_name,
				'music_block' AS entry_type
			FROM weekly_music_schedule wms
			JOIN music_blocks mb ON mb.id = wms.music_block_id
			WHERE wms.id = ?
			""",
			(int(token[1:]),),
		).fetchone()

	if not row:
		return None

	result = dict(row)
	result["weekday"] = WEEKDAY_NAMES.get(result["weekday"], str(result["weekday"]))
	return result


def _find_active_entries(conn, now: datetime) -> list[dict[str, Any]]:
	entries = _load_timeline_entries(conn)
	current_minutes = now.hour * 60 + now.minute

	active = [
		entry
		for entry in entries
		if entry["weekday"] == now.weekday()
		and _hm_to_minutes(entry["start_time"]) <= current_minutes < _hm_to_minutes(entry["end_time"])
	]

	if not active:
		return []

	# Priority: later start time first. For same start, prefer music block over program.
	active.sort(
		key=lambda e: (
			_hm_to_minutes(e["start_time"]),
			1 if e["entry_type"] == "music_block" else 0,
		),
		reverse=True,
	)

	result: list[dict[str, Any]] = []
	for entry in active:
		item = dict(entry)
		item["weekday"] = WEEKDAY_NAMES.get(item["weekday"], str(item["weekday"]))
		result.append(item)

	return result


def _find_next_entry(conn, now: datetime) -> dict[str, Any] | None:
	entries = _load_timeline_entries(conn)
	if not entries:
		return None

	now_weekday = now.weekday()
	now_minutes = now.hour * 60 + now.minute

	best: dict[str, Any] | None = None
	best_distance = 10_000

	for entry in entries:
		day_delta = (entry["weekday"] - now_weekday) % 7
		entry_minutes = _hm_to_minutes(entry["start_time"])
		distance = day_delta * 24 * 60 + (entry_minutes - now_minutes)
		if distance <= 0:
			distance += 7 * 24 * 60
		if distance < best_distance:
			best = entry
			best_distance = distance

	if not best:
		return None

	result = dict(best)
	result["weekday"] = WEEKDAY_NAMES.get(result["weekday"], str(result["weekday"]))
	return result


def _resolve_current_music_track(conn, config: dict, entry: dict[str, Any], now: datetime):
	remaining_seconds = _remaining_seconds_in_entry(now, entry["end_time"])
	if remaining_seconds <= 0:
		return None, None

	state = _get_runtime_state(conn, "current_track_state")
	if state:
		try:
			parsed = json.loads(state)
		except json.JSONDecodeError:
			parsed = None

		if parsed and _is_track_state_valid(parsed, entry["entry_token"], now, remaining_seconds):
			return parsed["path"], {
				"started_at": parsed["started_at"],
				"duration_sec": parsed["duration_sec"],
			}

	manual_override = _get_runtime_state(conn, "manual_next_track_path")
	if manual_override:
		override_file = Path(manual_override)
		if override_file.exists() and override_file.is_file():
			duration = _estimate_duration_seconds(override_file, config)
			if duration <= remaining_seconds:
				track_state = _build_track_state(entry["entry_token"], str(override_file.resolve()), now, duration)
				_set_runtime_state(conn, "current_track_state", json.dumps(track_state, ensure_ascii=True))
				_set_runtime_state(conn, "manual_next_track_path", "")
				return track_state["path"], {
					"started_at": track_state["started_at"],
					"duration_sec": track_state["duration_sec"],
				}

	files = _list_audio_files(entry.get("genre_folder"))
	if not files:
		return None, None

	random.shuffle(files)
	candidates: list[tuple[Path, float]] = []
	for candidate in files:
		duration = _estimate_duration_seconds(candidate, config)
		if duration <= remaining_seconds:
			candidates.append((candidate, duration))

	if not candidates:
		return None, None

	chosen_file, duration = random.choice(candidates)
	track_state = _build_track_state(entry["entry_token"], str(chosen_file.resolve()), now, duration)
	_set_runtime_state(conn, "current_track_state", json.dumps(track_state, ensure_ascii=True))

	return track_state["path"], {
		"started_at": track_state["started_at"],
		"duration_sec": track_state["duration_sec"],
	}


def _load_timeline_entries(conn) -> list[dict[str, Any]]:
	program_rows = conn.execute(
		"""
		SELECT ws.id, ws.weekday, ws.start_time, ws.end_time, ws.notes,
			'p' || ws.id AS entry_token,
			'program' AS entry_type,
			p.name AS entry_name,
			NULL AS genre_name,
			NULL AS genre_folder
		FROM weekly_schedule ws
		JOIN programs p ON p.id = ws.program_id
		"""
	).fetchall()

	music_rows = conn.execute(
		"""
		SELECT wms.id, wms.weekday, wms.start_time, wms.end_time, wms.notes,
			'm' || wms.id AS entry_token,
			'music_block' AS entry_type,
			mb.name AS entry_name,
			mg.name AS genre_name,
			mg.folder_path AS genre_folder
		FROM weekly_music_schedule wms
		JOIN music_blocks mb ON mb.id = wms.music_block_id
		JOIN music_genres mg ON mg.id = mb.genre_id
		"""
	).fetchall()

	entries = [dict(row) for row in program_rows] + [dict(row) for row in music_rows]
	entries.sort(key=lambda item: (item["weekday"], item["start_time"], item["entry_type"]))
	return entries


def _hm_to_minutes(value: str) -> int:
	hour_str, minute_str = value.split(":", 1)
	return int(hour_str) * 60 + int(minute_str)


def _remaining_seconds_in_entry(now: datetime, end_hm: str) -> float:
	end_hour, end_minute = end_hm.split(":", 1)
	entry_end = now.replace(hour=int(end_hour), minute=int(end_minute), second=0, microsecond=0)
	return max(0.0, (entry_end - now).total_seconds())


def _is_track_state_valid(state: dict[str, Any], entry_token: str, now: datetime, remaining_seconds: float) -> bool:
	if state.get("entry_token") != entry_token:
		return False

	path = state.get("path")
	if not path or not Path(path).is_file():
		return False

	started_at_raw = state.get("started_at")
	duration = float(state.get("duration_sec", 0))
	if not started_at_raw or duration <= 0:
		return False

	try:
		started_at = datetime.fromisoformat(started_at_raw)
	except ValueError:
		return False

	elapsed = (now - started_at).total_seconds()
	if elapsed >= duration:
		return False

	if duration - elapsed > remaining_seconds:
		return False

	return True


def _build_track_state(entry_token: str, path: str, now: datetime, duration: float) -> dict[str, Any]:
	return {
		"entry_token": entry_token,
		"path": path,
		"started_at": now.isoformat(timespec="seconds"),
		"duration_sec": round(duration, 3),
	}


def _list_audio_files(folder_path: str | None) -> list[Path]:
	if not folder_path:
		return []

	folder = Path(folder_path)
	if not folder.exists() or not folder.is_dir():
		return []

	audio_ext = {".mp3", ".wav", ".ogg", ".flac", ".aac", ".m4a"}
	return [
		candidate
		for candidate in folder.iterdir()
		if candidate.is_file() and candidate.suffix.lower() in audio_ext
	]


def _estimate_duration_seconds(file_path: Path, config: dict) -> float:
	probed = _probe_duration_seconds(file_path)
	if probed is not None and probed > 0:
		return probed

	if file_path.suffix.lower() == ".wav":
		try:
			with wave.open(str(file_path), "rb") as wav_file:
				frames = wav_file.getnframes()
				rate = wav_file.getframerate() or 1
				return frames / float(rate)
		except wave.Error:
			pass

	# Fallback heuristic uses a safe default bitrate, not the configured output bitrate.
	# Output bitrate can be very low (e.g. 8 kbps) and must not distort source duration estimates.
	bitrate_bps = 128_000.0
	return (file_path.stat().st_size * 8.0) / bitrate_bps


def _probe_duration_seconds(file_path: Path) -> float | None:
	cache_key = str(file_path.resolve())
	try:
		stat = file_path.stat()
	except OSError:
		return None

	cached = _DURATION_CACHE.get(cache_key)
	if cached and cached[0] == stat.st_size and cached[1] == int(stat.st_mtime):
		return cached[2]

	ffprobe_bin = shutil.which("ffprobe")
	if not ffprobe_bin:
		return None

	cmd = [
		ffprobe_bin,
		"-v",
		"error",
		"-show_entries",
		"format=duration",
		"-of",
		"default=noprint_wrappers=1:nokey=1",
		str(file_path),
	]

	try:
		result = subprocess.run(
			cmd,
			capture_output=True,
			text=True,
			check=False,
			timeout=5,
		)
	except (OSError, subprocess.TimeoutExpired):
		return None

	if result.returncode != 0:
		return None

	raw = result.stdout.strip()
	if not raw:
		return None

	try:
		duration = float(raw)
	except ValueError:
		return None

	if duration <= 0:
		return None

	_DURATION_CACHE[cache_key] = (stat.st_size, int(stat.st_mtime), duration)
	return duration


def _set_runtime_state(conn, key: str, value: str) -> None:
	conn.execute(
		"""
		INSERT INTO runtime_state (key, value, updated_at)
		VALUES (?, ?, CURRENT_TIMESTAMP)
		ON CONFLICT(key) DO UPDATE SET
			value = excluded.value,
			updated_at = CURRENT_TIMESTAMP
		""",
		(key, value),
	)


def _get_runtime_state(conn, key: str) -> str | None:
	row = conn.execute("SELECT value FROM runtime_state WHERE key = ?", (key,)).fetchone()
	if not row:
		return None
	return str(row["value"])

