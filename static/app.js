const $ = (sel) => document.querySelector(sel);
const $$ = (sel) => [...document.querySelectorAll(sel)];

const store = {
  get(key, fallback) {
    try {
      return JSON.parse(localStorage.getItem(key)) ?? fallback;
    } catch {
      return fallback;
    }
  },
  set(key, value) {
    try {
      localStorage.setItem(key, JSON.stringify(value));
    } catch {
      // Ignore storage quota / private mode errors.
    }
  },
};

let ws = null;
let ready = false;
let pin = store.get('pin', '');
const mods = new Set();
let live = false;
let rightTap = false;

const send = (msg) => {
  if (ready && ws?.readyState === WebSocket.OPEN) {
    ws.send(JSON.stringify(msg));
  }
};

const buzz = () => {
  if (navigator.vibrate) {
    navigator.vibrate(12);
  }
};

function toast(text) {
  const el = $('#toast');
  el.textContent = text;
  el.style.display = 'block';
  clearTimeout(el._timer);
  el._timer = setTimeout(() => {
    el.style.display = 'none';
  }, 3200);
}

function setStatus(state, label) {
  const dot = $('#dot');
  dot.className = state;
  $('#conn-label').textContent = label;
}

function showRipple(x, y) {
  const el = document.createElement('div');
  el.className = 'touch-ripple';
  el.style.left = `${x}px`;
  el.style.top = `${y}px`;
  document.body.appendChild(el);
  el.addEventListener('animationend', () => el.remove(), { once: true });
}

function connect() {
  if (ws) {
    ws.onclose = null;
    ws.close();
  }
  setStatus('wait', 'Connecting');
  const proto = location.protocol === 'https:' ? 'wss:' : 'ws:';
  ws = new WebSocket(`${proto}//${location.host}/ws`);
  ws.binaryType = 'blob';

  ws.onopen = () => {
    ws.send(JSON.stringify({ t: 'auth', pin }));
  };

  ws.onmessage = (event) => {
    if (typeof event.data !== 'string') {
      const img = $('#screen');
      if (img.src.startsWith('blob:')) {
        URL.revokeObjectURL(img.src);
      }
      img.src = URL.createObjectURL(event.data);
      img.classList.add('active');
      $('#screen-empty').style.display = 'none';
      if (live) {
        setTimeout(requestFrame, 120);
      }
      return;
    }

    const msg = JSON.parse(event.data);
    if (msg.t === 'auth') {
      ready = msg.ok;
      $('#login').classList.toggle('hide', msg.ok);
      if (msg.ok) {
        setStatus('ok', 'Connected');
        $('#msg').textContent = '';
        store.set('pin', pin);
        if (live) {
          requestFrame();
        }
      } else {
        setStatus('', 'Auth failed');
        pin = '';
        store.set('pin', '');
        $('#msg').textContent = 'Wrong PIN. After 5 tries, wait 1 minute.';
      }
    } else if (msg.t === 'error') {
      toast(msg.msg);
    }
  };

  ws.onclose = () => {
    ready = false;
    if (pin) {
      setStatus('wait', 'Reconnecting');
      setTimeout(connect, 1500);
    } else {
      setStatus('', 'Disconnected');
    }
  };
}

// Login & header controls
function submitPin() {
  const entered = $('#pin').value.trim();
  if (!entered) {
    $('#msg').textContent = 'Please enter the 6-digit PIN.';
    return;
  }
  pin = entered;
  $('#msg').textContent = '';
  connect();
}

$('#go').onclick = submitPin;
$('#pin').addEventListener('keydown', (e) => {
  if (e.key === 'Enter') {
    submitPin();
  }
});

$('#logout').onclick = () => {
  setLive(false);
  pin = '';
  ready = false;
  store.set('pin', '');
  if (ws) {
    ws.onclose = null;
    ws.close();
  }
  setStatus('', 'Disconnected');
  $('#pin').value = '';
  $('#msg').textContent = '';
  $('#login').classList.remove('hide');
  $('#pin').focus();
};

if (pin) {
  connect();
} else {
  setStatus('', 'Locked');
}

$('#full').onclick = () => {
  if (document.fullscreenElement) {
    document.exitFullscreen();
  } else {
    document.documentElement.requestFullscreen();
  }
};

document.addEventListener('fullscreenchange', () => {
  $('#full').textContent = document.fullscreenElement ? 'Exit full' : 'Full screen';
});

// Navigation tabs
const PAGES = [
  ['mouse', 'Mouse', '<rect x="6" y="3" width="12" height="18" rx="6"/><line x1="12" y1="7" x2="12" y2="11"/>'],
  ['keys', 'Keyboard', '<rect x="2" y="5" width="20" height="14" rx="2"/><line x1="6" y1="10" x2="6.01" y2="10"/><line x1="10" y1="10" x2="10.01" y2="10"/><line x1="14" y1="10" x2="14.01" y2="10"/><line x1="18" y1="10" x2="18.01" y2="10"/><line x1="7" y1="15" x2="17" y2="15"/>'],
  ['media', 'Sound & slides', '<polygon points="11 5 6 9 2 9 2 15 6 15 11 19 11 5"/><path d="M15.54 8.46a5 5 0 0 1 0 7.07"/>'],
  ['tabs', 'Tabs', '<rect x="3" y="4" width="18" height="16" rx="2"/><line x1="3" y1="9" x2="21" y2="9"/><line x1="9" y1="4" x2="9" y2="9"/>'],
  ['open', 'Open', '<path d="M18 13v6a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h6"/><polyline points="15 3 21 3 21 9"/><line x1="10" y1="14" x2="21" y2="3"/>'],
  ['game', 'Game', '<rect x="2" y="6" width="20" height="12" rx="4"/><line x1="6" y1="12" x2="10" y2="12"/><line x1="8" y1="10" x2="8" y2="14"/><circle cx="15" cy="13" r="1"/><circle cx="17" cy="11" r="1"/>'],
  ['view', 'Screen', '<rect x="2" y="3" width="20" height="14" rx="2"/><line x1="8" y1="21" x2="16" y2="21"/><line x1="12" y1="17" x2="12" y2="21"/>'],
  ['more', 'More', '<circle cx="12" cy="12" r="1"/><circle cx="19" cy="12" r="1"/><circle cx="5" cy="12" r="1"/>'],
];

for (const [id, name, iconPath] of PAGES) {
  const btn = document.createElement('button');
  btn.dataset.page = id;
  btn.innerHTML = `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${iconPath}</svg><span>${name}</span>`;
  btn.onclick = () => {
    $$('.page').forEach((p) => p.classList.toggle('show', p.id === id));
    $$('#nav button').forEach((b) => b.classList.toggle('on', b === btn));
    if (id !== 'view') {
      setLive(false);
    }
  };
  $('#nav').append(btn);
}
$('#nav button').classList.add('on');

// Generated keyboard & tab buttons
function addKeyButton(container, label, keys) {
  const btn = document.createElement('button');
  btn.textContent = label;
  btn.dataset.k = keys;
  $(container).append(btn);
}

[
  ['Esc', 'esc'], ['Tab', 'tab'], ['⌫', 'backspace'], ['Del', 'delete'],
  ['Home', 'home'], ['▲', 'up'], ['End', 'end'], ['Enter', 'enter'],
  ['PgUp', 'pageup'], ['◀', 'left'], ['▼', 'down'], ['▶', 'right'],
  ['PgDn', 'pagedown'], ['Space', 'space'], ['PrtSc', 'printscreen'], ['Caps', 'caps_lock'],
].forEach(([label, key]) => addKeyButton('#special', label, key));

[
  ['Copy', 'ctrl+c'], ['Paste', 'ctrl+v'], ['Cut', 'ctrl+x'],
  ['Undo', 'ctrl+z'], ['Redo', 'ctrl+y'], ['Select all', 'ctrl+a'],
  ['Save', 'ctrl+s'], ['Find', 'ctrl+f'], ['Task Mgr', 'ctrl+shift+esc'],
].forEach(([label, key]) => addKeyButton('#shortcuts', label, key));

for (let i = 1; i <= 12; i += 1) {
  addKeyButton('#fkeys', `F${i}`, `f${i}`);
}
for (let i = 1; i <= 8; i += 1) {
  addKeyButton('#tabnums', String(i), `ctrl+${i}`);
}

'789/456*123-0.=+'.split('').forEach((ch) => {
  const btn = document.createElement('button');
  btn.textContent = ch;
  if ('/*-+='.includes(ch)) {
    btn.className = 'num-op';
  }
  btn.onclick = () => {
    send({ t: 'text', s: ch });
    buzz();
  };
  $('#numpad').append(btn);
});

// Key & mouse button handlers
function clearMods() {
  mods.clear();
  $$('[data-mod]').forEach((b) => b.classList.remove('on'));
}

function pressKeySpec(spec) {
  const keys = [...mods, ...spec.split('+')];
  send({ t: 'key', keys });
  clearMods();
  buzz();
}

$$('[data-mod]').forEach((btn) => {
  btn.onclick = () => {
    const mod = btn.dataset.mod;
    if (mods.has(mod)) {
      mods.delete(mod);
    } else {
      mods.add(mod);
    }
    btn.classList.toggle('on');
  };
});

$$('[data-k]').forEach((btn) => {
  if (!('repeat' in btn.dataset)) {
    btn.onclick = () => pressKeySpec(btn.dataset.k);
    return;
  }
  let holdTimer;
  let repeatTimer;
  const stop = () => {
    clearTimeout(holdTimer);
    clearInterval(repeatTimer);
  };
  btn.onpointerdown = () => {
    stop();
    pressKeySpec(btn.dataset.k);
    holdTimer = setTimeout(() => {
      repeatTimer = setInterval(() => pressKeySpec(btn.dataset.k), 120);
    }, 400);
  };
  btn.onpointerup = stop;
  btn.onpointercancel = stop;
  btn.onpointerleave = stop;
  btn.oncontextmenu = (e) => e.preventDefault();
});

$$('[data-click]').forEach((btn) => {
  btn.onclick = () => {
    send({ t: 'click', b: btn.dataset.click });
    buzz();
  };
});

$$('[data-hold]').forEach((btn) => {
  const setHeld = (down) => (e) => {
    e.preventDefault();
    btn.classList.toggle('on', down);
    send({ t: 'hold', key: btn.dataset.hold, down });
    if (down) {
      buzz();
    }
  };
  btn.addEventListener('touchstart', setHeld(true), { passive: false });
  btn.addEventListener('touchend', setHeld(false));
  btn.addEventListener('touchcancel', setHeld(false));
  btn.oncontextmenu = (e) => e.preventDefault();
});

// Live typing: send only the diff so mobile autocorrect works naturally
const typeBox = $('#type');
let lastTyped = '';

typeBox.addEventListener('input', () => {
  const now = Array.from(typeBox.value);
  const old = Array.from(lastTyped);
  let i = 0;
  while (i < now.length && i < old.length && now[i] === old[i]) {
    i += 1;
  }
  const added = now.slice(i).join('');
  if (mods.size && added.length === 1 && i === old.length) {
    pressKeySpec(added.toLowerCase());
    typeBox.value = lastTyped;
    return;
  }
  for (let n = i; n < old.length; n += 1) {
    send({ t: 'key', keys: ['backspace'] });
  }
  if (added) {
    send({ t: 'text', s: added });
  }
  lastTyped = typeBox.value;
  if (lastTyped.endsWith('\n') || lastTyped.length > 500) {
    typeBox.value = '';
    lastTyped = '';
  }
});

typeBox.addEventListener('keydown', (e) => {
  if (e.key === 'Backspace' && !typeBox.value) {
    send({ t: 'key', keys: ['backspace'] });
  }
});

// Cursor speed readout
$('#speed').addEventListener('input', (e) => {
  $('#speed-val').textContent = `${Number(e.target.value).toFixed(1)}×`;
});

// Touchpad gestures
const pad = $('#pad');
let gesture = null;
let lastTap = 0;

const touchCentre = (touches) => {
  let x = 0;
  let y = 0;
  for (const t of touches) {
    x += t.clientX;
    y += t.clientY;
  }
  return { x: x / touches.length, y: y / touches.length };
};

const touchSpread = (touches) => (
  touches.length < 2
    ? 0
    : Math.hypot(touches[0].clientX - touches[1].clientX, touches[0].clientY - touches[1].clientY)
);

function rebaseGesture(touches) {
  gesture.p = touchCentre(touches);
  gesture.start = gesture.p;
  gesture.d = touchSpread(touches);
  gesture.d0 = gesture.d;
}

pad.addEventListener('touchstart', (e) => {
  e.preventDefault();
  const touches = e.targetTouches;
  if (!gesture) {
    gesture = {
      t0: Date.now(),
      max: 0,
      moved: false,
      mode: null,
      ax: 0,
      ay: 0,
      sx: 0,
      sy: 0,
      z: 0,
      drag: false,
      alt: false,
      done: false,
      canDrag: Date.now() - lastTap < 300,
    };
  }
  gesture.max = Math.max(gesture.max, touches.length);
  rebaseGesture(touches);
}, { passive: false });

pad.addEventListener('touchmove', (e) => {
  e.preventDefault();
  if (!gesture) return;
  const touches = e.targetTouches;
  const p = touchCentre(touches);
  const dx = p.x - gesture.p.x;
  const dy = p.y - gesture.p.y;
  const d = touchSpread(touches);
  const tx = p.x - gesture.start.x;
  const ty = p.y - gesture.start.y;

  if (Math.hypot(tx, ty) > 8 || Math.abs(d - gesture.d0) > 12) {
    gesture.moved = true;
  }

  if (touches.length === gesture.max && gesture.moved) {
    if (gesture.max === 1) {
      if (gesture.canDrag && !gesture.drag) {
        gesture.drag = true;
        send({ t: 'button', b: 'left', down: true });
      }
      const speed = Number($('#speed').value) * (1 + Math.min(Math.hypot(dx, dy) / 25, 1));
      gesture.ax += dx * speed;
      gesture.ay += dy * speed;
      const x = Math.trunc(gesture.ax);
      const y = Math.trunc(gesture.ay);
      if (x || y) {
        send({ t: 'move', x, y });
        gesture.ax -= x;
        gesture.ay -= y;
      }
    } else if (gesture.max === 2) {
      if (!gesture.mode) {
        gesture.mode = Math.abs(d - gesture.d0) > Math.hypot(tx, ty) * 1.5 ? 'zoom' : 'scroll';
      }
      if (gesture.mode === 'zoom') {
        gesture.z += (d - gesture.d) / 40;
        const y = Math.trunc(gesture.z);
        if (y) {
          send({ t: 'zoom', y });
          gesture.z -= y;
        }
      } else {
        gesture.sx -= dx / 22;
        gesture.sy += dy / 22;
        const x = Math.trunc(gesture.sx);
        const y = Math.trunc(gesture.sy);
        if (x || y) {
          send({ t: 'scroll', x, y });
          gesture.sx -= x;
          gesture.sy -= y;
        }
      }
    } else if (gesture.max === 3) {
      if (!gesture.mode && Math.hypot(tx, ty) > 40) {
        gesture.mode = Math.abs(tx) > Math.abs(ty) ? 'switch' : 'vert';
      }
      if (gesture.mode === 'vert' && !gesture.done && Math.abs(ty) > 60) {
        gesture.done = true;
        send({ t: 'key', keys: ['win', ty < 0 ? 'tab' : 'd'] });
        buzz();
      }
      if (gesture.mode === 'switch') {
        if (!gesture.alt) {
          gesture.alt = true;
          gesture.ref = gesture.start.x;
          send({ t: 'hold', key: 'alt', down: true });
        }
        while (Math.abs(p.x - gesture.ref) >= 45) {
          const back = p.x < gesture.ref;
          send({ t: 'key', keys: back ? ['shift', 'tab'] : ['tab'] });
          gesture.ref += back ? -45 : 45;
          buzz();
        }
      }
    }
  }

  gesture.p = p;
  gesture.d = d;
}, { passive: false });

function endGesture(e) {
  e.preventDefault();
  if (!gesture) return;
  if (e.targetTouches.length) {
    rebaseGesture(e.targetTouches);
    return;
  }
  if (gesture.drag) {
    send({ t: 'button', b: 'left', down: false });
  }
  if (gesture.alt) {
    send({ t: 'hold', key: 'alt', down: false });
  }
  if (!gesture.moved && Date.now() - gesture.t0 < 350 && e.type === 'touchend') {
    const btn = ['left', 'right', 'middle'][Math.min(gesture.max, 3) - 1];
    send({ t: 'click', b: btn });
    showRipple(gesture.p.x, gesture.p.y);
    buzz();
    lastTap = gesture.max === 1 ? Date.now() : 0;
  }
  gesture = null;
}

pad.addEventListener('touchend', endGesture, { passive: false });
pad.addEventListener('touchcancel', endGesture, { passive: false });

// Open websites, apps & saved shortcuts
const openTarget = (target, kind) => {
  if (target) {
    send({ t: 'open', target, kind });
    buzz();
  }
};

$('#openurl').onclick = () => openTarget($('#url').value.trim() || 'google.com', 'url');
$('#url').onkeydown = (e) => {
  if (e.key === 'Enter') {
    $('#openurl').click();
  }
};

function addAppButton(container, label, target) {
  const btn = document.createElement('button');
  btn.textContent = label;
  btn.onclick = () => openTarget(target, 'app');
  $(container).append(btn);
}

[
  ['Chrome', 'chrome'], ['Edge', 'msedge'], ['Explorer', 'explorer'],
  ['Notepad', 'notepad'], ['Calculator', 'calc'], ['Settings', 'ms-settings:'],
  ['Word', 'winword'], ['Excel', 'excel'], ['PowerPoint', 'powerpnt'],
].forEach(([label, target]) => addAppButton('#apps', label, target));

function drawSavedApps() {
  const saved = store.get('apps', []);
  $('#saved').textContent = '';
  saved.forEach((target) => addAppButton('#saved', target.split(/[\\/]/).pop() || target, target));
  $('#clear').style.display = saved.length ? 'block' : 'none';
}

drawSavedApps();

$('#opentarget').onclick = () => openTarget($('#target').value.trim(), 'app');
$('#save').onclick = () => {
  const val = $('#target').value.trim();
  if (val) {
    store.set('apps', [...new Set([...store.get('apps', []), val])]);
    drawSavedApps();
  }
};
$('#clear').onclick = () => {
  store.set('apps', []);
  drawSavedApps();
};

// Live screen view
function requestFrame() {
  if (live) {
    send({ t: 'frame', w: Math.round(innerWidth * devicePixelRatio * 1.3) });
  }
}

function setLive(enabled) {
  if (live === enabled) return;
  live = enabled;
  $('#live').textContent = enabled ? 'Stop screen view' : 'Start screen view';
  $('#live').classList.toggle('on', enabled);
  if (enabled) {
    requestFrame();
  }
}

$('#live').onclick = () => setLive(!live);
$('#rclick').onclick = () => {
  rightTap = !rightTap;
  $('#rclick').textContent = rightTap ? 'Tap = right click' : 'Tap = left click';
  $('#rclick').classList.toggle('on', rightTap);
};

$('#screen').onclick = (e) => {
  const rect = e.target.getBoundingClientRect();
  if (!e.target.naturalWidth) return;
  send({
    t: 'tapat',
    x: (e.clientX - rect.left) / rect.width,
    y: (e.clientY - rect.top) / rect.height,
    b: rightTap ? 'right' : 'left',
  });
  showRipple(e.clientX, e.clientY);
  buzz();
};

document.addEventListener('visibilitychange', () => {
  if (document.hidden) {
    setLive(false);
  }
});

// File upload & power controls
$('#files').onchange = async (e) => {
  for (const file of e.target.files) {
    const form = new FormData();
    form.append('file', file);
    $('#up').textContent = `Sending ${file.name}…`;
    try {
      const res = await fetch('/upload', {
        method: 'POST',
        headers: { 'X-Pin': pin },
        body: form,
      });
      if (!res.ok) {
        throw new Error(String(res.status));
      }
      $('#up').textContent = `Saved "${file.name}" to Downloads/PhoneRemote`;
    } catch {
      $('#up').textContent = `Could not send ${file.name}`;
      break;
    }
  }
  e.target.value = '';
};

$$('[data-power]').forEach((btn) => {
  btn.onclick = () => {
    const action = btn.dataset.power;
    if (action === 'cancel' || confirm(`${btn.textContent}?`)) {
      send({ t: 'power', action });
    }
  };
});
