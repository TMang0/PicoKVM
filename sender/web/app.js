const statusLabel = document.querySelector("#status");
const host = document.querySelector("#host");
const control = document.querySelector("#control");
const connectButton = document.querySelector("#connect");
const message = document.querySelector("#message");
let connected = false;
let active = false;
let queue = [];
let flushing = false;
let buttons = 0;

async function api(path, body = {}) {
  const response = await fetch(path, {
    method: "POST",
    headers: {"Content-Type": "application/json"},
    body: JSON.stringify(body),
  });
  const result = await response.json();
  if (!response.ok || result.error) throw new Error(result.error || "Request failed");
  return result;
}

function notify(text, error = false) {
  message.textContent = text;
  message.style.color = error ? "#f85149" : "#79c0ff";
}

function setConnected(value) {
  connected = value;
  statusLabel.textContent = value ? `Conectado a ${host.value}` : "Desconectado";
  connectButton.textContent = value ? "Desconectar" : "Conectar";
}

async function refresh() {
  const result = await (await fetch("/api/status")).json();
  host.value = result.host || host.value;
  setConnected(result.connected);
}

document.querySelector("#setup-form").addEventListener("submit", async event => {
  event.preventDefault();
  const button = event.submitter;
  button.disabled = true;
  try {
    await api("/api/provision", {
      ssid: document.querySelector("#ssid").value,
      password: document.querySelector("#password").value,
    });
    notify("Configuración enviada por USB. La Pico se reiniciará y ocultará CIRCUITPY.");
  } catch (error) {
    notify(error.message, true);
  } finally {
    button.disabled = false;
  }
});

document.querySelector("#discover").addEventListener("click", async event => {
  event.currentTarget.disabled = true;
  notify("Buscando Picos...");
  try {
    const result = await api("/api/discover");
    const devices = document.querySelector("#devices");
    devices.replaceChildren();
    if (!result.devices.length) notify("No se encontró ninguna Pico en la red local.", true);
    for (const device of result.devices) {
      const button = document.createElement("button");
      button.className = "secondary";
      button.textContent = `${device.host} — ${device.info.mode || "station"}`;
      button.onclick = () => { host.value = device.host; notify(`Seleccionada ${device.host}`); };
      devices.append(button);
    }
    if (result.devices.length) notify(`Encontradas ${result.devices.length} Pico(s).`);
  } catch (error) {
    notify(error.message, true);
  } finally {
    event.currentTarget.disabled = false;
  }
});

connectButton.addEventListener("click", async () => {
  connectButton.disabled = true;
  try {
    if (connected) {
      await api("/api/disconnect");
      deactivate();
      setConnected(false);
    } else {
      await api("/api/connect", {host: host.value});
      setConnected(true);
      notify("Conectado. Haz clic en el área de control.");
    }
  } catch (error) {
    notify(error.message, true);
  } finally {
    connectButton.disabled = false;
  }
});

function activate() {
  if (!connected) {
    notify("Configura y conecta la Pico antes de controlar.", true);
    return;
  }
  active = true;
  control.classList.add("active");
  control.focus();
  if (control.requestPointerLock) control.requestPointerLock();
  control.querySelector("strong").textContent = "Control activo";
  notify("Escape libera teclado y ratón.");
}

function deactivate() {
  if (!active && !connected) return;
  active = false;
  buttons = 0;
  queue.push({type: "release"});
  flush();
  control.classList.remove("active");
  control.querySelector("strong").textContent = connected ? "Haz clic para controlar" : "Configura y conecta la Pico";
}

control.addEventListener("click", activate);
control.addEventListener("mousemove", event => {
  if (active) queue.push({type: "move", x: event.movementX, y: event.movementY});
});
control.addEventListener("mousedown", event => {
  if (!active) return;
  buttons |= 1 << ({0: 0, 1: 2, 2: 1}[event.button] ?? -1);
  queue.push({type: "buttons", buttons});
});
window.addEventListener("mouseup", event => {
  if (!active) return;
  const bit = {0: 0, 1: 2, 2: 1}[event.button];
  if (bit !== undefined) buttons &= ~(1 << bit);
  queue.push({type: "buttons", buttons});
});
control.addEventListener("wheel", event => {
  if (!active) return;
  event.preventDefault();
  queue.push({type: "wheel", delta: Math.sign(event.deltaY) * -1});
}, {passive: false});
control.addEventListener("keydown", event => {
  if (!active) return;
  if (event.code === "Escape") {
    document.exitPointerLock?.();
    deactivate();
    return;
  }
  event.preventDefault();
  queue.push({type: "key", code: event.code, pressed: true});
});
control.addEventListener("keyup", event => {
  if (!active) return;
  event.preventDefault();
  queue.push({type: "key", code: event.code, pressed: false});
});
document.addEventListener("pointerlockchange", () => {
  if (active && document.pointerLockElement !== control) deactivate();
});
window.addEventListener("blur", deactivate);
setInterval(() => {
  if (connected) queue.push({type: "ping"});
}, 4000);
setInterval(flush, 16);

async function flush() {
  if (flushing || !connected || !queue.length) return;
  flushing = true;
  const batch = queue.splice(0, 100);
  try {
    await api("/api/events", {events: batch});
  } catch (error) {
    queue = [];
    connected = false;
    active = false;
    setConnected(false);
    notify(error.message, true);
  } finally {
    flushing = false;
  }
}

refresh().catch(error => notify(error.message, true));
