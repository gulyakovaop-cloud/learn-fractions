#!/usr/bin/env python3
"""Web UI for recording Russian letter audio with the microphone (Task 7 Phase 1).

Run:
    python scripts/letter_audio_ui.py [--port 8765]

Then open http://127.0.0.1:8765 in a browser.

Per letter you can:
  - play the existing clip (letter_<id>_1.wav)
  - record with your microphone and overwrite/create the file
  - edit the prompt text stored per letter in prompts.json

Recordings are captured in the browser and converted to 16-bit PCM WAV
(24 kHz mono) client-side, matching the exercise audio format.

Stdlib only; no extra dependencies.
"""

from __future__ import annotations

import argparse
import base64
import json
import os
import shutil
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, PROJECT_ROOT)

from exercises.russian_alphabet_data import RUSSIAN_ALPHABET  # noqa: E402

AUDIO_DIR = os.path.join(PROJECT_ROOT, "data", "exercises", "russian_listening", "audio")
PROMPTS_FILE = os.path.join(AUDIO_DIR, "prompts.json")

# Default prompt template: "Буква Б (бэ)"
PROMPT_TEMPLATE = "Буква {upper} ({name})"

# Ъ/Ь have no standalone pronunciation; use descriptive names.
SPECIAL_NAMES = {"hard": "твёрдый знак", "soft": "мягкий знак"}


def clip_path(letter_id: str) -> str:
    return os.path.join(AUDIO_DIR, f"letter_{letter_id}_1.wav")


def load_prompts() -> dict:
    if os.path.isfile(PROMPTS_FILE):
        with open(PROMPTS_FILE, encoding="utf-8") as f:
            return json.load(f)
    return {}


def save_prompts(prompts: dict) -> None:
    with open(PROMPTS_FILE, "w", encoding="utf-8") as f:
        json.dump(prompts, f, ensure_ascii=False, indent=2)


def default_prompt(letter) -> str:
    name = SPECIAL_NAMES.get(letter.letter_id, letter.name.lower())
    return PROMPT_TEMPLATE.format(upper=letter.uppercase, name=name)


def letters_payload() -> list:
    prompts = load_prompts()
    out = []
    for letter in RUSSIAN_ALPHABET:
        path = clip_path(letter.letter_id)
        out.append({
            "id": letter.letter_id,
            "upper": letter.uppercase,
            "lower": letter.lowercase,
            "name": SPECIAL_NAMES.get(letter.letter_id, letter.name),
            "prompt": prompts.get(letter.letter_id, default_prompt(letter)),
            "exists": os.path.isfile(path),
            "size": os.path.getsize(path) if os.path.isfile(path) else 0,
        })
    return out


class Handler(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):  # quieter logs
        sys.stderr.write("[ui] " + fmt % args + "\n")

    def _send(self, code: int, body: bytes, ctype: str) -> None:
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _json(self, code: int, obj) -> None:
        self._send(code, json.dumps(obj, ensure_ascii=False).encode("utf-8"),
                   "application/json; charset=utf-8")

    def _read_body(self) -> bytes:
        length = int(self.headers.get("Content-Length", 0))
        return self.rfile.read(length)

    # --- routing -----------------------------------------------------------
    def do_GET(self):
        if self.path == "/":
            self._send(200, PAGE_HTML.encode("utf-8"), "text/html; charset=utf-8")
        elif self.path == "/api/letters":
            self._json(200, {"letters": letters_payload()})
        elif self.path.startswith("/audio/"):
            self._serve_audio(self.path[len("/audio/"):])
        else:
            self._send(404, b"not found", "text/plain")

    def do_POST(self):
        if self.path == "/api/save":
            self._handle_save()
        else:
            self._send(404, b"not found", "text/plain")

    # --- endpoints ---------------------------------------------------------
    def _serve_audio(self, name: str) -> None:
        # only allow the exact letter clip names
        allowed = {f"letter_{l.letter_id}_1.wav" for l in RUSSIAN_ALPHABET}
        if name not in allowed:
            self._send(404, b"not found", "text/plain")
            return
        path = os.path.join(AUDIO_DIR, name)
        if not os.path.isfile(path):
            self._send(404, b"missing", "text/plain")
            return
        with open(path, "rb") as f:
            self._send(200, f.read(), "audio/wav")

    def _handle_save(self):
        body = json.loads(self._read_body().decode("utf-8"))
        letter_id = body.get("id", "")
        valid = {l.letter_id for l in RUSSIAN_ALPHABET}
        if letter_id not in valid:
            self._json(400, {"error": f"unknown letter id: {letter_id}"})
            return
        audio_b64 = body.get("audio", "")
        if not audio_b64:
            self._json(400, {"error": "no audio data"})
            return
        raw = base64.b64decode(audio_b64)
        if not raw.startswith(b"RIFF"):
            self._json(400, {"error": "not a WAV file"})
            return
        dest = clip_path(letter_id)
        tmp = dest + ".tmp"
        with open(tmp, "wb") as f:
            f.write(raw)
        shutil.move(tmp, dest)

        prompt = body.get("prompt")
        if isinstance(prompt, str) and prompt.strip():
            prompts = load_prompts()
            prompts[letter_id] = prompt.strip()
            save_prompts(prompts)
        self._json(200, {"ok": True, "path": dest})


PAGE_HTML = """<!DOCTYPE html>
<html lang="ru">
<head>
<meta charset="utf-8">
<title>Русские буквы — запись с микрофона</title>
<style>
  body { font-family: system-ui, sans-serif; margin: 20px; background: #fafafa; }
  h1 { font-size: 1.3em; }
  .hint { color: #555; margin-bottom: 12px; }
  table { border-collapse: collapse; width: 100%; background: #fff; }
  th, td { border: 1px solid #ddd; padding: 6px 8px; text-align: left; }
  th { background: #eef; }
  tr.selected { background: #e8f0fe; }
  td.letters { font-size: 1.2em; white-space: nowrap; }
  .file { font-size: 0.85em; color: #555; }
  .missing { color: #a00; }
  button { margin: 1px; padding: 4px 8px; cursor: pointer; }
  input.prompt { width: 240px; }
  #panel { margin-top: 16px; padding: 12px; background: #fff; border: 1px solid #ccc; }
  #panel h2 { font-size: 1.1em; margin-top: 0; }
  .rec { background: #c00; color: #fff; }
  .msg { margin-left: 8px; color: #060; }
  .err { color: #a00; }
</style>
</head>
<body>
<h1>Русские буквы — запись со своего микрофона</h1>
<div class="hint">Выберите букву, запишите голосом, прослушайте и сохраните (файл перезапишется).</div>
<table id="table">
  <thead><tr>
    <th>№</th><th>Буквы</th><th>Название</th><th>ID</th>
    <th>Файл</th><th>Prompt</th><th>Действия</th>
  </tr></thead>
  <tbody></tbody>
</table>

<div id="panel" hidden>
  <h2 id="panel-title"></h2>
  <div>
    Существующий клип: <audio id="player-existing" controls></audio>
  </div>
  <div style="margin-top:8px">
    Prompt: <input class="prompt" id="prompt-input">
    <button id="btn-record">🎤 Записать</button>
    <button id="btn-play-rec" disabled>▶ Прослушать запись</button>
    <button id="btn-save" disabled>💾 Сохранить (перезапись файла)</button>
    <span class="msg" id="msg"></span>
  </div>
  <div class="file" id="panel-file"></div>
  <audio id="player-rec"></audio>
</div>

<script>
let letters = [];
let selected = null;
let recorder = null, chunks = [], recordedBlob = null;

const $ = id => document.getElementById(id);

async function refresh() {
  const r = await fetch('/api/letters');
  letters = (await r.json()).letters;
  render();
}

function escapeHtml(s) {
  return s.replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/"/g,'&quot;');
}

function render() {
  const tb = document.querySelector('#table tbody');
  tb.innerHTML = '';
  letters.forEach((l, i) => {
    const tr = document.createElement('tr');
    if (selected === l.id) tr.className = 'selected';
    const fileCls = l.exists ? 'file' : 'file missing';
    const fileTxt = l.exists ? `letter_${l.id}_1.wav (${(l.size/1024).toFixed(0)} KB)` : 'нет файла';
    tr.innerHTML = `
      <td>${i+1}</td>
      <td class="letters">${l.upper}/${l.lower}</td>
      <td>${l.name}</td>
      <td class="file">${l.id}</td>
      <td class="${fileCls}">${fileTxt}</td>
      <td><input class="prompt" data-id="${l.id}" value="${escapeHtml(l.prompt)}"></td>
      <td>
        <button data-act="play" data-id="${l.id}" ${l.exists?'':'disabled'}>▶ Существующий</button>
        <button data-act="select" data-id="${l.id}">Выбрать</button>
      </td>`;
    tb.appendChild(tr);
  });
}

document.querySelector('#table tbody').addEventListener('click', ev => {
  const btn = ev.target.closest('button');
  if (!btn) return;
  const id = btn.dataset.id;
  const letter = letters.find(l => l.id === id);
  if (btn.dataset.act === 'play') {
    $('player-existing').src = '/audio/letter_' + id + '_1.wav?ts=' + Date.now();
    $('player-existing').play();
  } else if (btn.dataset.act === 'select') {
    selected = id;
    resetRecording();
    $('panel').hidden = false;
    $('panel-title').textContent = `${letter.upper}/${letter.lower} — ${letter.name} (id: ${id})`;
    const inp = document.querySelector(`input.prompt[data-id="${id}"]`);
    $('prompt-input').value = inp ? inp.value : letter.prompt;
    $('player-existing').src = letter.exists
      ? '/audio/letter_' + id + '_1.wav?ts=' + Date.now() : '';
    $('player-existing').hidden = !letter.exists;
    $('panel-file').textContent = letter.exists
      ? `Файл letter_${id}_1.wav существует — сохранение его перезапишет`
      : `Файл letter_${id}_1.wav отсутствует — сохранение создаст его`;
    render();
  }
});

function setMsg(text, err) {
  const m = $('msg');
  m.textContent = text;
  m.className = err ? 'msg err' : 'msg';
}

function currentPrompt() {
  const inp = document.querySelector(`input.prompt[data-id="${selected}"]`);
  return inp ? inp.value : '';
}

function resetRecording() {
  recordedBlob = null;
  $('btn-play-rec').disabled = true;
  $('btn-save').disabled = true;
  $('btn-record').textContent = '🎤 Записать';
  $('btn-record').classList.remove('rec');
  setMsg('');
}

$('btn-record').onclick = async () => {
  if (recorder && recorder.state === 'recording') {
    recorder.stop();
    return;
  }
  recordedBlob = null;
  let stream;
  try {
    stream = await navigator.mediaDevices.getUserMedia({audio: true});
  } catch (e) {
    setMsg('Микрофон недоступен: ' + e.message, true);
    return;
  }
  recorder = new MediaRecorder(stream);
  chunks = [];
  recorder.ondataavailable = e => chunks.push(e.data);
  recorder.onstop = () => {
    stream.getTracks().forEach(t => t.stop());
    recordedBlob = new Blob(chunks, {type: recorder.mimeType || 'audio/webm'});
    $('player-rec').src = URL.createObjectURL(recordedBlob);
    $('btn-record').textContent = '🎤 Записать';
    $('btn-record').classList.remove('rec');
    $('btn-play-rec').disabled = false;
    $('btn-save').disabled = false;
    setMsg('Записано — прослушайте и сохраните');
  };
  recorder.start();
  $('btn-record').textContent = '⏹ Стоп';
  $('btn-record').classList.add('rec');
  setMsg('Идёт запись…');
};

$('btn-play-rec').onclick = () => $('player-rec').play();

$('btn-save').onclick = async () => {
  if (!recordedBlob) { setMsg('Сначала запишите', true); return; }
  setMsg('Конвертация в WAV и сохранение…');
  try {
    const wav = await toWav(recordedBlob);
    const b64 = await blobToBase64(wav);
    const r = await fetch('/api/save', {method:'POST', headers:{'Content-Type':'application/json'},
      body: JSON.stringify({id: selected, audio: b64, prompt: currentPrompt()})});
    const data = await r.json();
    if (!r.ok) throw new Error(data.error || 'failed');
    setMsg('Сохранено: letter_' + selected + '_1.wav');
    recordedBlob = null;
    await refresh();
  } catch (e) { setMsg('Сохранение: ' + e.message, true); }
};

function blobToBase64(blob) {
  return new Promise((res, rej) => {
    const fr = new FileReader();
    fr.onload = () => res(fr.result.split(',')[1]);
    fr.onerror = rej;
    fr.readAsDataURL(blob);
  });
}

// any browser audio (webm/ogg) -> 16-bit PCM WAV, 24 kHz mono
async function toWav(blob) {
  const buf = await blob.arrayBuffer();
  const ctx = new (window.AudioContext || window.webkitAudioContext)();
  const decoded = await ctx.decodeAudioData(buf);
  const rate = 24000;
  const off = new OfflineAudioContext(1, Math.max(1, Math.ceil(decoded.duration * rate)), rate);
  const src = off.createBufferSource();
  src.buffer = decoded;
  src.connect(off.destination);
  src.start();
  const rendered = await off.startRendering();
  const data = rendered.getChannelData(0);
  const pcm = new Int16Array(data.length);
  for (let i = 0; i < data.length; i++)
    pcm[i] = Math.max(-32768, Math.min(32767, data[i] * 32767));
  const wav = new Blob([encodeWav(pcm, rate)], {type: 'audio/wav'});
  ctx.close();
  return wav;
}

function encodeWav(samples, rate) {
  const buf = new ArrayBuffer(44 + samples.length * 2);
  const v = new DataView(buf);
  const ws = (off, s) => { for (let i=0;i<s.length;i++) v.setUint8(off+i, s.charCodeAt(i)); };
  ws(0,'RIFF'); v.setUint32(4, 36 + samples.length*2, true); ws(8,'WAVE');
  ws(12,'fmt '); v.setUint32(16,16,true); v.setUint16(20,1,true); v.setUint16(22,1,true);
  v.setUint32(24,rate,true); v.setUint32(28,rate*2,true); v.setUint16(32,2,true); v.setUint16(34,16,true);
  ws(36,'data'); v.setUint32(40, samples.length*2, true);
  for (let i=0;i<samples.length;i++) v.setInt16(44+i*2, samples[i], true);
  return buf;
}

refresh();
</script>
</body>
</html>
"""


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8765)
    args = parser.parse_args()

    os.makedirs(AUDIO_DIR, exist_ok=True)
    server = ThreadingHTTPServer(("127.0.0.1", args.port), Handler)
    print(f"Letter audio UI: http://127.0.0.1:{args.port}")
    print(f"Audio dir: {AUDIO_DIR}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()