'use strict';
const el = id => document.getElementById(id);
const fileInput = el('photo');
const preview = el('preview');
const upload = el('upload');
const launcher = el('launcher');
const saver = el('screensaver');
let state;
let image = '';
let galleryName = '';
let generation = 0;
let sending = false;

function enable() {
  const ready = state?.tv?.connected && state.role === 'mac' && !sending;
  fileInput.disabled = launcher.disabled = saver.disabled = !ready;
  upload.disabled = !ready || !image;
}

async function loadState() {
  const response = await fetch('/api/state', {cache:'no-store'});
  if (!response.ok) throw new Error('The Mac bridge is unavailable.');
  state = await response.json();
  el('connection').textContent = state.role !== 'mac' ? 'Open this page on the Mac running the Control Room.' :
    state.tv?.connected ? '' : 'Return to Remote and connect your TV first.';
  enable();
}

fileInput.addEventListener('change', async () => {
  const current = ++generation;
  const file = fileInput.files[0];
  image = '';
  preview.hidden = true;
  el('wall-message').textContent = '';
  enable();
  if (!file) return;
  let bitmap;
  try {
    bitmap = await createImageBitmap(file);
    if (generation !== current) return;
    const scale = Math.min(1, 3840 / bitmap.width, 2160 / bitmap.height);
    preview.width = Math.max(1, Math.round(bitmap.width * scale));
    preview.height = Math.max(1, Math.round(bitmap.height * scale));
    const context = preview.getContext('2d', {alpha:false});
    context.fillStyle = '#000';
    context.fillRect(0, 0, preview.width, preview.height);
    context.drawImage(bitmap, 0, 0, preview.width, preview.height);
    image = preview.toDataURL('image/jpeg', 0.86).split(',')[1];
    if (!image || image.length > 4 * Math.ceil(8 * 1024 * 1024 / 3)) {
      throw new Error('Choose a smaller picture.');
    }
    preview.hidden = false;
  } catch {
    image = '';
    el('wall-message').textContent = 'Choose a JPEG, PNG or WebP that your browser can display, or try a smaller image.';
  } finally {
    bitmap?.close();
    enable();
  }
});

async function act(action, status, payload = {}) {
  sending = true;
  enable();
  status.textContent = action === 'wallpaper' ? 'Sending picture to the TV…' : 'Opening settings on TV…';
  try {
    const response = await fetch('/api/appearance', {
      method:'POST', headers:{'Content-Type':'application/json', 'X-CSRF-Token':state.csrf},
      body:JSON.stringify({action,...payload})
    });
    const result = await response.json();
    if (!response.ok || !result.ok) throw new Error(result.error || 'The TV could not finish the request.');
    if (result.filename) galleryName = result.filename;
    status.textContent = action === 'launcher-settings' && galleryName
      ? result.message + ' Choose ' + galleryName + '.' : result.message;
  } catch (error) {
    status.textContent = error.message || 'Connection lost. Reconnect the TV from Remote.';
  } finally {
    sending = false;
    enable();
  }
}

upload.addEventListener('click', () => act('wallpaper', el('wall-message'), {image}));
launcher.addEventListener('click', () => act('launcher-settings', el('wall-message')));
saver.addEventListener('click', () => act('screensaver', el('saver-message')));
loadState().catch(() => {el('connection').textContent = 'Open the Control Room on your Mac, then reconnect the TV.';});
