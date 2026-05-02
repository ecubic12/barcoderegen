'use strict';

const API = '';

// ── State ──────────────────────────────────────────────────────────────────
let voices = [];
let selectedVoiceId = 'welsh_valley_default';
const history = [];

// ── DOM refs ───────────────────────────────────────────────────────────────
const voiceList    = document.getElementById('voice-list');
const voiceCount   = document.getElementById('voice-count');
const voiceSelect  = document.getElementById('synth-voice');
const accentSelect = document.getElementById('synth-accent');
const langSelect   = document.getElementById('synth-lang');
const synthText    = document.getElementById('synth-text');
const charCount    = document.getElementById('char-count');
const synthBtn     = document.getElementById('synth-btn');
const synthBtnText = document.getElementById('synth-btn-text');
const synthSpinner = document.getElementById('synth-spinner');
const synthStatus  = document.getElementById('synth-status');
const playerSec    = document.getElementById('player-section');
const audioPlayer  = document.getElementById('audio-player');
const downloadLink = document.getElementById('download-link');
const historyList  = document.getElementById('history-list');

const voiceNameInput = document.getElementById('voice-name');
const voiceFileInput = document.getElementById('voice-file');
const uploadBtn      = document.getElementById('upload-btn');
const uploadStatus   = document.getElementById('upload-status');
const uploadProgress = document.getElementById('upload-progress');
const uploadFill     = document.getElementById('upload-fill');

// ── Helpers ────────────────────────────────────────────────────────────────
function setStatus(el, msg, type = '') {
  el.textContent = msg;
  el.className = 'status-msg' + (type ? ` ${type}` : '');
}

function formatTime(isoStr) {
  try {
    return new Date(isoStr).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
  } catch { return ''; }
}

// ── Voice list ──────────────────────────────────────────────────────────────
async function loadVoices() {
  try {
    const res = await fetch(`${API}/api/voices`);
    const data = await res.json();
    voices = data.voices;
    renderVoiceList();
    renderVoiceSelect();
    voiceCount.textContent = voices.length;
  } catch (e) {
    voiceList.innerHTML = '<p class="empty-msg">Could not load voices.</p>';
  }
}

function renderVoiceList() {
  if (!voices.length) {
    voiceList.innerHTML = '<p class="empty-msg">No voices yet.</p>';
    return;
  }
  voiceList.innerHTML = voices.map(v => `
    <div class="voice-item ${v.id === selectedVoiceId ? 'selected' : ''}"
         data-id="${v.id}" role="button" tabindex="0">
      <span class="voice-dot ${v.is_preset ? 'preset' : ''}"></span>
      <span class="voice-name">${escHtml(v.name)}</span>
      <span class="voice-tag ${v.is_preset ? 'preset' : ''}">${v.is_preset ? 'built-in' : 'cloned'}</span>
      ${!v.is_preset ? `<button class="voice-delete" data-id="${v.id}" title="Delete voice">✕</button>` : ''}
    </div>
  `).join('');

  voiceList.querySelectorAll('.voice-item').forEach(el => {
    el.addEventListener('click', () => selectVoice(el.dataset.id));
    el.addEventListener('keydown', e => e.key === 'Enter' && selectVoice(el.dataset.id));
  });
  voiceList.querySelectorAll('.voice-delete').forEach(btn => {
    btn.addEventListener('click', e => { e.stopPropagation(); deleteVoice(btn.dataset.id); });
  });
}

function renderVoiceSelect() {
  voiceSelect.innerHTML = voices.map(v =>
    `<option value="${v.id}" ${v.id === selectedVoiceId ? 'selected' : ''}>${escHtml(v.name)}</option>`
  ).join('');
}

function selectVoice(id) {
  selectedVoiceId = id;
  voiceSelect.value = id;
  renderVoiceList();
}

voiceSelect.addEventListener('change', () => {
  selectedVoiceId = voiceSelect.value;
  renderVoiceList();
});

async function deleteVoice(id) {
  if (!confirm('Delete this voice clone?')) return;
  try {
    const res = await fetch(`${API}/api/voices/${id}`, { method: 'DELETE' });
    if (!res.ok) throw new Error();
    if (selectedVoiceId === id) selectedVoiceId = 'welsh_valley_default';
    await loadVoices();
  } catch {
    alert('Could not delete voice.');
  }
}

// ── Upload ──────────────────────────────────────────────────────────────────
uploadBtn.addEventListener('click', async () => {
  const name = voiceNameInput.value.trim();
  const file = voiceFileInput.files[0];
  if (!name) { setStatus(uploadStatus, 'Please enter a speaker name.', 'error'); return; }
  if (!file)  { setStatus(uploadStatus, 'Please select an audio file.', 'error'); return; }

  uploadBtn.disabled = true;
  setStatus(uploadStatus, 'Uploading…');
  uploadProgress.hidden = false;
  uploadFill.style.width = '30%';

  const fd = new FormData();
  fd.append('name', name);
  fd.append('file', file);

  try {
    uploadFill.style.width = '60%';
    const res = await fetch(`${API}/api/upload-voice`, { method: 'POST', body: fd });
    uploadFill.style.width = '100%';
    if (!res.ok) {
      const err = await res.json();
      throw new Error(err.detail || 'Upload failed');
    }
    const data = await res.json();
    setStatus(uploadStatus, `✓ ${data.name} uploaded!`, 'success');
    voiceNameInput.value = '';
    voiceFileInput.value = '';
    await loadVoices();
    selectVoice(data.voice_id);
  } catch (e) {
    setStatus(uploadStatus, e.message, 'error');
  } finally {
    uploadBtn.disabled = false;
    setTimeout(() => {
      uploadProgress.hidden = true;
      uploadFill.style.width = '0%';
    }, 800);
  }
});

// ── Text / char count ───────────────────────────────────────────────────────
synthText.addEventListener('input', () => {
  const n = synthText.value.length;
  charCount.textContent = `${n} / 1000`;
  charCount.style.color = n > 900 ? '#C8102E' : '';
});

// ── Phrase chips ────────────────────────────────────────────────────────────
document.querySelectorAll('.chip').forEach(chip => {
  chip.addEventListener('click', () => {
    synthText.value = chip.dataset.phrase;
    synthText.dispatchEvent(new Event('input'));
  });
});

// ── Synthesize ──────────────────────────────────────────────────────────────
synthBtn.addEventListener('click', synthesize);

async function synthesize() {
  const text = synthText.value.trim();
  if (!text) { setStatus(synthStatus, 'Enter some text first.', 'error'); return; }

  synthBtn.disabled = true;
  synthBtnText.textContent = 'Generating…';
  synthSpinner.hidden = false;
  setStatus(synthStatus, '');
  playerSec.hidden = true;

  try {
    const res = await fetch(`${API}/api/synthesize`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        text,
        voice_id: selectedVoiceId,
        language: langSelect.value,
        speed: 1.0,
        accent_region: accentSelect.value,
      }),
    });

    if (!res.ok) {
      const err = await res.json();
      throw new Error(err.detail || 'Synthesis failed');
    }

    const data = await res.json();
    const audioUrl = `${API}${data.audio_url}`;

    audioPlayer.src = audioUrl;
    downloadLink.href = audioUrl;
    downloadLink.download = data.filename;
    playerSec.hidden = false;
    audioPlayer.play().catch(() => {});

    setStatus(synthStatus, '✓ Speech generated!', 'success');
    addHistory(text, audioUrl, data.filename);
  } catch (e) {
    setStatus(synthStatus, e.message, 'error');
  } finally {
    synthBtn.disabled = false;
    synthBtnText.textContent = 'Generate Speech';
    synthSpinner.hidden = true;
  }
}

// ── History ──────────────────────────────────────────────────────────────────
function addHistory(text, audioUrl, filename) {
  history.unshift({ text, audioUrl, filename, time: new Date().toISOString() });
  if (history.length > 20) history.pop();
  renderHistory();
}

function renderHistory() {
  if (!history.length) {
    historyList.innerHTML = '<p class="empty-msg">No audio generated yet.</p>';
    return;
  }
  historyList.innerHTML = history.map((item, i) => `
    <div class="history-item">
      <div>
        <div class="history-text">${escHtml(item.text)}</div>
        <div class="history-meta">${formatTime(item.time)}</div>
      </div>
      <div class="history-actions">
        <button class="history-play" data-i="${i}" title="Play">▶</button>
        <a class="history-dl" href="${item.audioUrl}" download="${item.filename}" title="Download">↓</a>
      </div>
    </div>
  `).join('');

  historyList.querySelectorAll('.history-play').forEach(btn => {
    btn.addEventListener('click', () => {
      const item = history[+btn.dataset.i];
      audioPlayer.src = item.audioUrl;
      playerSec.hidden = false;
      audioPlayer.play().catch(() => {});
      window.scrollTo({ top: 0, behavior: 'smooth' });
    });
  });
}

// ── Utility ──────────────────────────────────────────────────────────────────
function escHtml(str) {
  return str.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;')
            .replace(/"/g, '&quot;').replace(/'/g, '&#39;');
}

// ── Accent profiles (load dynamic descriptions) ───────────────────────────────
async function loadAccentProfiles() {
  try {
    const res = await fetch(`${API}/api/accent-profiles`);
    const data = await res.json();
    accentSelect.innerHTML = data.profiles.map(p =>
      `<option value="${p.id}">${escHtml(p.name)} — ${escHtml(p.region)}</option>`
    ).join('');
  } catch { /* keep static fallback */ }
}

// ── Init ──────────────────────────────────────────────────────────────────────
loadVoices();
loadAccentProfiles();
