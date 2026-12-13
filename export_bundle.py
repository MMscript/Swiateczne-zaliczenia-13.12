"""Eksporter dla GitHub Pages (index.html) oraz paczek do wysyłki mailem (HTML + GIF + EML)."""

from __future__ import annotations

import html
import json
import re
from email.message import EmailMessage
from pathlib import Path
from typing import Any, Callable, Dict, List, Tuple

import pygame
from PIL import Image

from config import APP_DIR, EXPORTS_DIR, HEIGHT, WIDTH


def _slugify(text: str) -> str:
    slug = re.sub(r"[^a-zA-Z0-9_-]+", "_", text).strip("_").lower()
    return slug or "kontrahent"


# ---------------------------------------------------------------------------
# 1. SAMOWYSTARCZALNA INTERAKTYWNA STRONA GITHUB PAGES (index.html)
# ---------------------------------------------------------------------------

HTML_TEMPLATE = r"""<!DOCTYPE html>
<html lang="pl">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no" />
  <title>Zimowa Symfonia Partnerstwa — Interaktywna Karta Świąteczna B2B</title>
  <style>
    * { box-sizing: border-box; margin: 0; padding: 0; }
    html, body {
      width: 100%; height: 100%; overflow: hidden;
      background: #070f22; color: #f0f6ff;
      font-family: "Avenir Next", "Segoe UI", system-ui, -apple-system, sans-serif;
      user-select: none; -webkit-user-select: none;
    }
    #app {
      position: relative; width: 100vw; height: 100vh;
      display: flex; align-items: center; justify-content: center;
    }
    canvas#stage { width: 100%; height: 100%; display: block; cursor: pointer; }
    .topbar {
      position: fixed; top: 14px; left: 16px; right: 16px;
      display: flex; justify-content: space-between; align-items: center;
      pointer-events: none; z-index: 10; gap: 10px;
    }
    .topbar-left, .topbar-right { display: flex; gap: 10px; align-items: center; }
    .pill {
      pointer-events: auto;
      background: rgba(16, 30, 58, 0.80);
      border: 1px solid rgba(244, 203, 108, 0.45);
      backdrop-filter: blur(10px);
      -webkit-backdrop-filter: blur(10px);
      color: #f0f6ff; border-radius: 999px;
      padding: 8px 16px; font-size: 13px; font-weight: 600;
      cursor: pointer; transition: transform .15s, border-color .2s, background .2s;
    }
    .pill:hover { transform: translateY(-1px); border-color: #ffe8a3; }
    .pill.cyan { border-color: rgba(72, 218, 198, 0.65); color: #bdf7ee; }
    .pill.gold {
      background: linear-gradient(135deg, #f4cb6c, #ffe8a3);
      color: #1e2638; border-color: #ffe8a3;
    }
    .bottombar {
      position: fixed; bottom: 16px; left: 50%; transform: translateX(-50%);
      display: none; gap: 10px; flex-wrap: wrap; justify-content: center;
      z-index: 10; width: calc(100% - 32px);
    }
    .bottombar.visible { display: flex; }

    /* Modal personalizacji i generatora linku do wysłania mailem */
    .modal-backdrop {
      position: fixed; inset: 0; background: rgba(4, 8, 20, 0.78);
      backdrop-filter: blur(6px);
      display: none; align-items: center; justify-content: center; z-index: 30;
      padding: 16px;
    }
    .modal-backdrop.open { display: flex; }
    .modal {
      width: 100%; max-width: 560px; background: #101e3a;
      border: 2px solid #f4cb6c; border-radius: 20px; padding: 24px;
      box-shadow: 0 24px 70px rgba(0,0,0,0.65);
    }
    .modal h2 {
      font-family: Georgia, serif; color: #ffe8a3; font-size: 22px; margin-bottom: 6px;
    }
    .modal p.sub { color: #b0c1de; font-size: 13px; margin-bottom: 16px; }
    .field { margin-bottom: 12px; }
    .field label {
      display: block; font-size: 12px; font-weight: 700; color: #ffe8a3; margin-bottom: 5px;
    }
    .field input {
      width: 100%; padding: 9px 12px; border-radius: 8px;
      background: #0a142a; border: 1px solid rgba(118, 152, 214, 0.5);
      color: #f0f6ff; font-size: 14px; outline: none;
    }
    .field input:focus { border-color: #f4cb6c; }
    .link-box {
      margin-top: 10px; padding: 10px; border-radius: 8px;
      background: #081124; border: 1px dashed rgba(72, 218, 198, 0.55);
      font-size: 12px; color: #48dac6; word-break: break-all; display: none;
    }
    .link-box.show { display: block; }
    .modal-actions {
      display: flex; gap: 10px; justify-content: flex-end; margin-top: 16px; flex-wrap: wrap;
    }
    .toast {
      position: fixed; top: 64px; left: 50%; transform: translateX(-50%);
      background: rgba(18, 72, 54, 0.94); border: 1px solid #2eae80;
      color: #f0f6ff; padding: 10px 18px; border-radius: 999px;
      font-size: 13px; font-weight: 600; z-index: 40; display: none;
    }
    .toast.show { display: block; }
  </style>
</head>
<body>
<div id="app">
  <canvas id="stage"></canvas>

  <div class="topbar">
    <div class="topbar-left">
      <button id="btnPersonalize" class="pill cyan">Personalizuj i kopiuj link</button>
      <button id="btnSkip" class="pill" style="display:none">Przejdź do finału &gt;&gt;</button>
    </div>
    <div class="topbar-right">
      <button id="btnMute" class="pill">Audio: WŁ.</button>
    </div>
  </div>

  <div id="finaleControls" class="bottombar">
    <button id="btnFw" class="pill">Wystrzel fajerwerk</button>
    <button id="btnPng" class="pill gold">Pobierz pamiątkę (PNG)</button>
    <button id="btnCopyLink" class="pill cyan">Kopiuj link dla kontrahenta</button>
    <button id="btnReplay" class="pill">Zagraj ponownie</button>
  </div>

  <div id="toast" class="toast">Skopiowano spersonalizowany link do schowka!</div>

  <div id="modalBackdrop" class="modal-backdrop">
    <div class="modal">
      <h2>Personalizuj kartkę dla kontrahenta</h2>
      <p class="sub">Wpisz dane partnera — wygenerujesz gotowy link do wysłania mailem.</p>
      <div class="field">
        <label>Dla kogo (np. Panie Marku / Pani Anno)</label>
        <input id="inRec" type="text" maxlength="60" />
      </div>
      <div class="field">
        <label>Nazwa firmy kontrahenta</label>
        <input id="inComp" type="text" maxlength="80" />
      </div>
      <div class="field">
        <label>Nadawca (Twoje imię / nazwa firmy)</label>
        <input id="inSend" type="text" maxlength="80" />
      </div>
      <div class="field">
        <label>Nagłówek życzeń</label>
        <input id="inTitle" type="text" maxlength="80" />
      </div>
      <div id="linkPreview" class="link-box"></div>
      <div class="modal-actions">
        <button id="btnCloseModal" class="pill">Zamknij</button>
        <button id="btnApplyCopy" class="pill gold">Zastosuj i kopiuj link</button>
      </div>
    </div>
  </div>
</div>

<script>
const BASE_CFG = __CONFIG_JSON__;
const CFG = JSON.parse(JSON.stringify(BASE_CFG));

// Odczyt personalizacji z parametrów linku (?dla=...&firma=...&od=...&tytul=...&view=1)
const params = new URLSearchParams(window.location.search);
if (params.get("dla")) CFG.recipient_name = params.get("dla");
if (params.get("firma")) CFG.recipient_company = params.get("firma");
if (params.get("od")) CFG.sender_name = params.get("od");
if (params.get("tytul")) CFG.greeting_title = params.get("tytul");
const isGuestView = params.get("view") === "1";

const canvas = document.getElementById("stage");
const ctx = canvas.getContext("2d");
const btnPersonalize = document.getElementById("btnPersonalize");
const btnSkip = document.getElementById("btnSkip");
const btnMute = document.getElementById("btnMute");
const btnFw = document.getElementById("btnFw");
const btnPng = document.getElementById("btnPng");
const btnCopyLink = document.getElementById("btnCopyLink");
const btnReplay = document.getElementById("btnReplay");
const finaleControls = document.getElementById("finaleControls");
const modalBackdrop = document.getElementById("modalBackdrop");
const linkPreview = document.getElementById("linkPreview");
const toastEl = document.getElementById("toast");

if (isGuestView) {
  btnPersonalize.style.display = "none";
  btnCopyLink.style.display = "none";
}

let W = 1200, H = 780, DPR = 1;
function resize() {
  DPR = Math.min(window.devicePixelRatio || 1, 2);
  W = window.innerWidth; H = window.innerHeight;
  canvas.width = Math.floor(W * DPR);
  canvas.height = Math.floor(H * DPR);
  ctx.setTransform(DPR, 0, 0, DPR, 0, 0);
}
window.addEventListener("resize", resize);
resize();

function showToast(msg) {
  toastEl.textContent = msg;
  toastEl.classList.add("show");
  setTimeout(() => toastEl.classList.remove("show"), 3200);
}

function buildShareUrl() {
  const url = new URL(window.location.href.split("?")[0]);
  url.searchParams.set("dla", CFG.recipient_name);
  url.searchParams.set("firma", CFG.recipient_company);
  url.searchParams.set("od", CFG.sender_name);
  url.searchParams.set("tytul", CFG.greeting_title);
  url.searchParams.set("view", "1");
  return url.toString();
}

function copyShareLink() {
  const link = buildShareUrl();
  linkPreview.textContent = link;
  linkPreview.classList.add("show");
  if (navigator.clipboard && navigator.clipboard.writeText) {
    navigator.clipboard.writeText(link).then(() => {
      showToast("Skopiowano link dla kontrahenta! Wklej go do maila.");
    }).catch(() => {
      showToast("Gotowy link wyświetlono poniżej.");
    });
  } else {
    showToast("Gotowy link wyświetlono poniżej.");
  }
}

// Modal personalizacji
const inRec = document.getElementById("inRec");
const inComp = document.getElementById("inComp");
const inSend = document.getElementById("inSend");
const inTitle = document.getElementById("inTitle");

btnPersonalize.onclick = () => {
  inRec.value = CFG.recipient_name || "";
  inComp.value = CFG.recipient_company || "";
  inSend.value = CFG.sender_name || "";
  inTitle.value = CFG.greeting_title || "";
  linkPreview.textContent = buildShareUrl();
  linkPreview.classList.add("show");
  modalBackdrop.classList.add("open");
};
document.getElementById("btnCloseModal").onclick = () => modalBackdrop.classList.remove("open");
document.getElementById("btnApplyCopy").onclick = () => {
  CFG.recipient_name = inRec.value.trim() || "Szanowny Partnerze";
  CFG.recipient_company = inComp.value.trim() || "Firma Partnerska";
  CFG.sender_name = inSend.value.trim() || "Twój Zespół";
  CFG.greeting_title = inTitle.value.trim() || "Wesołych Świąt!";
  copyShareLink();
};
btnCopyLink.onclick = copyShareLink;

// --- Web Audio API: synteza kolędy i ambientu ---
let actx = null, muted = false, ambientStarted = false;
const NOTES = { C5:523.25, D5:587.33, E5:659.25, F5:698.46, G5:783.99, A5:880.0 };
const MELODY = ["E5","E5","E5","E5","E5","E5","E5","G5","C5","D5","E5","F5","F5","F5","F5","F5","E5","E5","E5","D5","D5","E5","D5","G5"];
let melodyIdx = 0;

function ensureAudio() {
  if (!actx) {
    const AC = window.AudioContext || window.webkitAudioContext;
    if (AC) actx = new AC();
  }
  if (actx && actx.state === "suspended") actx.resume();
  if (actx && !ambientStarted && !muted) {
    ambientStarted = true;
    [130.81, 196.0, 246.94, 329.63].forEach((f, i) => {
      const o = actx.createOscillator();
      const g = actx.createGain();
      o.type = "sine"; o.frequency.value = f;
      g.gain.value = 0.016 / (1 + i * 0.35);
      o.connect(g); g.connect(actx.destination); o.start();
    });
  }
}

function playBell(freq, dur = 0.7, vol = 0.16) {
  if (muted || !actx) return;
  const now = actx.currentTime;
  const o1 = actx.createOscillator();
  const o2 = actx.createOscillator();
  const g = actx.createGain();
  o1.type = "sine"; o1.frequency.setValueAtTime(freq, now);
  o2.type = "triangle"; o2.frequency.setValueAtTime(freq * 2, now);
  g.gain.setValueAtTime(0.001, now);
  g.gain.linearRampToValueAtTime(vol, now + 0.01);
  g.gain.exponentialRampToValueAtTime(0.0005, now + dur);
  o1.connect(g); o2.connect(g); g.connect(actx.destination);
  o1.start(now); o2.start(now); o1.stop(now + dur); o2.stop(now + dur);
}

function playNextCarol() {
  ensureAudio();
  const note = MELODY[melodyIdx % MELODY.length];
  melodyIdx++;
  playBell(NOTES[note] || 523.25, 0.75, 0.17);
}

function playFinaleChord() {
  ensureAudio();
  [261.63, 329.63, 392.0, 493.88, 587.33, 783.99].forEach((f, i) => {
    setTimeout(() => playBell(f, 1.3, 0.12), i * 65);
  });
}

btnMute.onclick = () => {
  ensureAudio();
  muted = !muted;
  btnMute.textContent = muted ? "Audio: WYŁ." : "Audio: WŁ.";
  if (actx) { muted ? actx.suspend() : actx.resume(); }
};

// --- Śnieg, gwiazdy, cząsteczki, fajerwerki ---
const stars = Array.from({length: 90}, () => ({
  x: Math.random(), y: Math.random() * 0.62, r: 1 + Math.random() * 1.6, p: Math.random() * 6.28
}));
const flakes = Array.from({length: 115}, () => {
  const layer = Math.random() < 0.45 ? 0 : (Math.random() < 0.7 ? 1 : 2);
  return {
    x: Math.random() * W, y: Math.random() * H, layer,
    vy: [25, 48, 76][layer] * (0.85 + Math.random() * 0.3),
    r: [1.5, 2.5, 3.8][layer], phase: Math.random() * 6.28
  };
});
let sparks = [], rockets = [], floatTexts = [];
let mouseX = W / 2, mouseY = H / 2;

function emitBurst(x, y, colors, count = 28, speed = 220) {
  for (let i = 0; i < count; i++) {
    const a = Math.random() * Math.PI * 2;
    const s = 50 + Math.random() * speed;
    sparks.push({ x, y, vx: Math.cos(a)*s, vy: Math.sin(a)*s, life: 0.55 + Math.random()*0.75, max: 1.3,
      col: colors[i % colors.length], r: 2 + Math.random()*2.5 });
  }
}
function launchFirework(x, targetY) {
  const cols = ["#ffe8a3", "#2eae80", "#c42c3e", "#48dac6", "#ff9ec4"];
  rockets.push({ x, y: H - 30, vx: (Math.random()-0.5)*40, vy: -520 - Math.random()*90,
    targetY, col: cols[Math.floor(Math.random()*cols.length)] });
  playBell(784, 0.2, 0.05);
}

function drawGlow(x, y, r, rgbaCenter) {
  const g = ctx.createRadialGradient(x, y, 0, x, y, r);
  g.addColorStop(0, rgbaCenter);
  g.addColorStop(1, "rgba(0,0,0,0)");
  ctx.fillStyle = g;
  ctx.beginPath(); ctx.arc(x, y, r, 0, Math.PI * 2); ctx.fill();
}

// --- Stan aplikacji (ENVELOPE -> GAME -> FINALE) ---
let scene = "ENVELOPE";
let tGlobal = 0;
let envOpening = false, envProg = 0;

const VALUES = [
  ["Zaufanie","#f4cb6c"], ["Innowacja","#48dac6"], ["Kreatywność","#ff8ab2"], ["Terminowość","#2eae80"],
  ["Jakość","#ffe8a3"], ["Synergia","#a694ff"], ["Partnerstwo","#c42c3e"], ["Wizja 2027","#f4cb6c"]
];
let sleighX = W * 0.35, targetSleighX = W * 0.35;
let falling = [], spawnT = 0.4, caught = 0, combo = 0, score = 0;
let treeProg = 0, starSpawned = false, finaleDelay = 0, winTriggered = false, valIdx = 0;
const TARGET_GIFTS = 8;

let selectedMilestone = 0, ornamentSpots = [], typeChars = 0, fwTimer = 0.8;

function resetGame() {
  falling = []; spawnT = 0.4; caught = 0; combo = 0; score = 0;
  treeProg = 0; starSpawned = false; winTriggered = false; finaleDelay = 0;
  melodyIdx = 0;
}

function enterScene(s) {
  scene = s;
  btnSkip.style.display = s === "GAME" ? "inline-block" : "none";
  if (!isGuestView) btnPersonalize.style.display = s === "ENVELOPE" ? "inline-block" : "none";
  finaleControls.classList.toggle("visible", s === "FINALE");
  if (s === "GAME") resetGame();
  if (s === "FINALE") {
    typeChars = 0; fwTimer = 0.5;
    launchFirework(W * 0.25, H * 0.22);
    launchFirework(W * 0.55, H * 0.18);
    launchFirework(W * 0.82, H * 0.24);
  }
}

btnSkip.onclick = () => { playFinaleChord(); enterScene("FINALE"); };
btnFw.onclick = () => {
  ensureAudio();
  launchFirework(W * (0.2 + Math.random()*0.6), H * (0.14 + Math.random()*0.2));
  launchFirework(W * (0.2 + Math.random()*0.6), H * (0.14 + Math.random()*0.2));
};
btnReplay.onclick = () => enterScene("GAME");
btnPng.onclick = () => {
  const prev = typeChars; typeChars = 9999;
  drawFrame(true);
  typeChars = prev;
  const a = document.createElement("a");
  a.download = "karta_swiateczna_b2b.png";
  a.href = canvas.toDataURL("image/png");
  a.click();
};

function handlePointer(x, y, isClick) {
  if (modalBackdrop.classList.contains("open")) return;
  mouseX = x; mouseY = y;
  if (scene === "GAME") {
    const playW = Math.min(W * 0.62, 760);
    targetSleighX = Math.max(85, Math.min(playW - 45, x));
  }
  if (!isClick) return;
  ensureAudio();
  if (scene === "ENVELOPE" && !envOpening) {
    envOpening = true;
    playBell(880, 0.5, 0.18);
    emitBurst(W/2, H/2 + 20, ["#ffe8a3","#c42c3e","#ffffff"], 42, 240);
  } else if (scene === "FINALE") {
    for (const o of ornamentSpots) {
      if (Math.hypot(x - o.x, y - o.y) <= o.r + 10) {
        selectedMilestone = o.idx;
        playBell(1046.5, 0.45, 0.16);
        emitBurst(o.x, o.y, [o.col, "#ffe8a3"], 22, 140);
        return;
      }
    }
    if (y < H - 80) launchFirework(x, Math.max(70, Math.min(y, H * 0.45)));
  }
}

canvas.addEventListener("mousemove", e => handlePointer(e.clientX, e.clientY, false));
canvas.addEventListener("mousedown", e => handlePointer(e.clientX, e.clientY, true));
canvas.addEventListener("touchmove", e => {
  if (e.touches[0]) handlePointer(e.touches[0].clientX, e.touches[0].clientY, false);
}, {passive:true});
canvas.addEventListener("touchstart", e => {
  if (e.touches[0]) handlePointer(e.touches[0].clientX, e.touches[0].clientY, true);
}, {passive:true});

const keys = {};
window.addEventListener("keydown", e => {
  keys[e.code] = true;
  if (modalBackdrop.classList.contains("open")) {
    if (e.code === "Escape") modalBackdrop.classList.remove("open");
    return;
  }
  if (scene === "ENVELOPE" && (e.code === "Space" || e.code === "Enter") && !envOpening) {
    handlePointer(W/2, H/2, true);
  }
});
window.addEventListener("keyup", e => { keys[e.code] = false; });

function roundBox(x, y, w, h, r, fill, stroke, lw = 1) {
  ctx.beginPath();
  if (ctx.roundRect) ctx.roundRect(x, y, w, h, r);
  else ctx.rect(x, y, w, h);
  if (fill) { ctx.fillStyle = fill; ctx.fill(); }
  if (stroke) { ctx.strokeStyle = stroke; ctx.lineWidth = lw; ctx.stroke(); }
}

function drawTree(cx, baseY, scale, progress) {
  const treeH = 380 * scale, topY = baseY - treeH;
  if (progress > 0.05) {
    drawGlow(cx, baseY - treeH * 0.45, 195 * scale, `rgba(46,174,128,${0.26*progress})`);
  }
  ctx.fillStyle = "#4e3020"; ctx.fillRect(cx - 16*scale, baseY - 30*scale, 32*scale, 36*scale);
  ctx.fillStyle = "#841626"; ctx.strokeStyle = "#b8862d"; ctx.lineWidth = 2;
  ctx.beginPath();
  ctx.moveTo(cx-34*scale, baseY+6*scale); ctx.lineTo(cx+34*scale, baseY+6*scale);
  ctx.lineTo(cx+26*scale, baseY+40*scale); ctx.lineTo(cx-26*scale, baseY+40*scale);
  ctx.closePath(); ctx.fill(); ctx.stroke();

  for (let tier = 0; tier < 5; tier++) {
    const tt = topY + (tier / 5) * (treeH * 0.72);
    const tb = topY + ((tier + 1.32) / 5) * (treeH * 0.88);
    const hw = (42 + tier * 35) * scale;
    ctx.fillStyle = `rgb(${18 + tier*4}, ${74 + Math.floor(progress*26) + tier*5}, ${54 + tier*4})`;
    ctx.beginPath(); ctx.moveTo(cx, tt); ctx.lineTo(cx - hw, tb); ctx.lineTo(cx + hw, tb); ctx.closePath(); ctx.fill();
    ctx.strokeStyle = "rgba(195,225,240,0.65)"; ctx.lineWidth = 1.6;
    ctx.beginPath(); ctx.moveTo(cx - hw, tb); ctx.lineTo(cx + hw, tb); ctx.stroke();
  }

  const lcols = ["#ffe8a3", "#c42c3e", "#48dac6", "#ffd282"];
  const lit = Math.floor(32 * progress);
  for (let i = 0; i < 32; i++) {
    const f = i / 31;
    const ly = (baseY - 48*scale) * (1 - f) + (topY + 32*scale) * f;
    const span = (1 - f) * 155 * scale + 12 * scale;
    const lx = cx + Math.sin(i * 1.45) * span * 0.82;
    if (i < lit) {
      const pulse = 0.65 + 0.35 * Math.sin(tGlobal * 4 + i);
      drawGlow(lx, ly, 14*scale, lcols[i % 4] + "55");
      ctx.fillStyle = lcols[i % 4];
      ctx.globalAlpha = pulse;
      ctx.beginPath(); ctx.arc(lx, ly, 4*scale, 0, Math.PI*2); ctx.fill();
      ctx.globalAlpha = 1;
    } else {
      ctx.fillStyle = "#2b3e4f"; ctx.beginPath(); ctx.arc(lx, ly, 2.5*scale, 0, Math.PI*2); ctx.fill();
    }
  }

  const spots = [];
  const orns = [[-48,0.72,"#c42c3e"],[52,0.60,"#f4cb6c"],[-34,0.44,"#48dac6"],[26,0.28,"#ff8ab2"]];
  orns.forEach(([ox, yf, col], idx) => {
    const px = cx + ox * scale, py = topY + yf * treeH, r = 13 * scale;
    const active = progress >= (idx + 1) * 0.22 || progress >= 0.99;
    if (active) drawGlow(px, py, 24*scale, col + "55");
    ctx.fillStyle = active ? col : "#32455c";
    ctx.beginPath(); ctx.arc(px, py, r, 0, Math.PI*2); ctx.fill();
    if (active) {
      ctx.strokeStyle = idx === selectedMilestone ? "#ffffff" : "#ffe8a3";
      ctx.lineWidth = idx === selectedMilestone ? 3 : 1.5; ctx.stroke();
      ctx.fillStyle = "rgba(255,255,255,0.65)";
      ctx.beginPath(); ctx.arc(px - 4*scale, py - 4*scale, 3.5*scale, 0, Math.PI*2); ctx.fill();
    }
    spots.push({ idx, x: px, y: py, r, col });
  });

  const sy = topY - 8 * scale, ro = 22 * scale, ri = 9.5 * scale;
  if (progress >= 0.98) drawGlow(cx, sy, 48 * scale, "rgba(255,232,163,0.45)");
  ctx.fillStyle = progress >= 0.98 ? "#ffe8a3" : "#4b5a73";
  ctx.beginPath();
  for (let k = 0; k < 10; k++) {
    const ang = -Math.PI/2 + k * Math.PI/5;
    const r = k % 2 === 0 ? ro : ri;
    if (k === 0) ctx.moveTo(cx + Math.cos(ang)*r, sy + Math.sin(ang)*r);
    else ctx.lineTo(cx + Math.cos(ang)*r, sy + Math.sin(ang)*r);
  }
  ctx.closePath(); ctx.fill();
  return spots;
}

function drawBackdrop() {
  const g = ctx.createLinearGradient(0, 0, 0, H);
  g.addColorStop(0, "#070f22"); g.addColorStop(1, "#13274c");
  ctx.fillStyle = g; ctx.fillRect(0, 0, W, H);

  for (let b = 0; b < 3; b++) {
    ctx.fillStyle = b % 2 === 0 ? "rgba(46,216,178,0.055)" : "rgba(122,108,228,0.045)";
    ctx.beginPath();
    for (let x = 0; x <= W; x += 24) {
      const y = 75 + b*42 + Math.sin(x*0.0045 + tGlobal*(0.35+b*0.1) + b)*28;
      if (x === 0) ctx.moveTo(x, y); else ctx.lineTo(x, y);
    }
    for (let x = W; x >= 0; x -= 24) {
      const y = 175 + b*42 + Math.sin(x*0.0045 + tGlobal*(0.35+b*0.1) + b)*28;
      ctx.lineTo(x, y);
    }
    ctx.closePath(); ctx.fill();
  }

  stars.forEach(s => {
    const tw = 0.55 + 0.45 * Math.sin(tGlobal * 2 + s.p);
    ctx.fillStyle = `rgba(240,246,255,${tw})`;
    ctx.beginPath(); ctx.arc(s.x * W, s.y * H, s.r, 0, Math.PI*2); ctx.fill();
  });

  ctx.fillStyle = "#172f56";
  ctx.beginPath(); ctx.moveTo(0, H);
  for (let x = 0; x <= W; x += 24) ctx.lineTo(x, H - 72 - Math.sin(x*0.007 - 1.1)*18);
  ctx.lineTo(W, H); ctx.closePath(); ctx.fill();

  flakes.forEach(f => {
    ctx.fillStyle = `rgba(240,246,255,${[0.38,0.62,0.88][f.layer]})`;
    ctx.beginPath(); ctx.arc(f.x, f.y, f.r, 0, Math.PI*2); ctx.fill();
  });
}

function drawParticles() {
  rockets.forEach(r => {
    drawGlow(r.x, r.y, 14, r.col + "88");
    ctx.fillStyle = "#ffe8a3"; ctx.beginPath(); ctx.arc(r.x, r.y, 3, 0, Math.PI*2); ctx.fill();
  });
  sparks.forEach(s => {
    ctx.save(); ctx.globalAlpha = Math.max(0, s.life / s.max);
    ctx.fillStyle = s.col; ctx.beginPath(); ctx.arc(s.x, s.y, s.r, 0, Math.PI*2); ctx.fill();
    ctx.restore();
  });
  ctx.font = "bold 14px Avenir Next, sans-serif"; ctx.textAlign = "center";
  floatTexts.forEach(ft => {
    ctx.save(); ctx.globalAlpha = Math.max(0, ft.life / ft.max);
    ctx.fillStyle = ft.col; ctx.fillText(ft.txt, ft.x, ft.y);
    ctx.restore();
  });
}

function drawFrame(hideUi = false) {
  drawBackdrop();

  if (scene === "ENVELOPE") {
    ctx.textAlign = "center";
    ctx.fillStyle = "#f4cb6c"; ctx.font = "bold 13px monospace";
    ctx.fillText(`EDYCJA SPECJALNA B2B · ${CFG.year_ending} / ${CFG.year_upcoming}`, W/2, 74);
    ctx.fillStyle = "#f0f6ff"; ctx.font = `bold ${W < 600 ? 25 : 34}px Georgia, serif`;
    ctx.fillText("Zimowa Symfonia Partnerstwa", W/2, 114);
    ctx.fillStyle = "#b0c1de"; ctx.font = "15px Avenir Next, sans-serif";
    ctx.fillText(`Interaktywne podziękowanie dla: ${CFG.recipient_company}`, W/2, 144);

    const ew = Math.min(520, W - 40), eh = 310;
    const ex = W/2 - ew/2, ey = H/2 - eh/2 + Math.sin(tGlobal*1.8)*5;

    if (envProg > 0.25) {
      const slide = Math.min(1, (envProg - 0.25) / 0.7) * 105;
      roundBox(ex + 22, ey + 18 - slide, ew - 44, eh - 60, 12, "#f6f0e4", "#f4cb6c", 2);
      ctx.fillStyle = "#1e2638"; ctx.font = "bold 19px Georgia, serif";
      ctx.fillText("Rozświetlmy Choinkę Sukcesów!", W/2, ey + 64 - slide);
    }

    roundBox(ex, ey, ew, eh, 16, "#182e56", "#b8862d", 2);
    ctx.fillStyle = "#ffe8a3"; ctx.font = "bold 20px Georgia, serif";
    ctx.fillText(`Dla: ${CFG.recipient_name}`, W/2, ey + eh - 84);
    ctx.fillStyle = "#f0f6ff"; ctx.font = "14px Avenir Next, sans-serif";
    ctx.fillText(CFG.recipient_company, W/2, ey + eh - 58);
    ctx.fillStyle = "#b0c1de"; ctx.font = "13px Avenir Next, sans-serif";
    ctx.fillText(`Od: ${CFG.sender_name}`, W/2, ey + eh - 30);

    const flapT = Math.min(1, envProg / 0.55);
    const tipY = (ey + eh/2 + 12) * (1 - flapT) + (ey - 110) * flapT;
    ctx.fillStyle = "#203c6e"; ctx.strokeStyle = "#f4cb6c"; ctx.lineWidth = 2;
    ctx.beginPath(); ctx.moveTo(ex, ey); ctx.lineTo(ex + ew, ey); ctx.lineTo(W/2, tipY); ctx.closePath();
    ctx.fill(); ctx.stroke();

    if (!envOpening) {
      const sy = ey + eh/2 + 12;
      drawGlow(W/2, sy, 62, "rgba(196,44,62,0.45)");
      ctx.fillStyle = "#c42c3e"; ctx.beginPath(); ctx.arc(W/2, sy, 36, 0, Math.PI*2); ctx.fill();
      ctx.strokeStyle = "#f4cb6c"; ctx.lineWidth = 2; ctx.beginPath(); ctx.arc(W/2, sy, 30, 0, Math.PI*2); ctx.stroke();
      ctx.fillStyle = "#ffe8a3"; ctx.font = "bold 26px Georgia, serif";
      ctx.fillText((CFG.sender_name || "L").trim()[0].toUpperCase(), W/2, sy + 9);
      ctx.font = "bold 15px Avenir Next, sans-serif";
      ctx.fillText("Kliknij pieczęć lakową, aby otworzyć kartę", W/2, ey + eh + 46);
    }
  }
  else if (scene === "GAME") {
    const playW = W > 820 ? Math.min(W * 0.62, 760) : W - 32;
    roundBox(20, 68, playW - 20, H - 92, 20, "rgba(16,30,58,0.55)", "rgba(118,152,214,0.45)", 1);
    if (W > 820) {
      const tx = playW + 14, tw = W - tx - 22;
      roundBox(tx, 68, tw, H - 92, 20, "rgba(16,30,58,0.72)", "rgba(244,203,108,0.45)", 1);
      ctx.textAlign = "center";
      ctx.fillStyle = "#ffe8a3"; ctx.font = "bold 19px Georgia, serif";
      ctx.fillText("Choinka Sukcesów", tx + tw/2, 104);
      ctx.fillStyle = "#f0f6ff"; ctx.font = "13px Avenir Next, sans-serif";
      ctx.fillText(`Energia: ${Math.round(treeProg*100)}% (${caught}/${TARGET_GIFTS}) · Wynik: ${score}`, tx + tw/2, 130);
      drawTree(tx + tw/2, H - 90, Math.min(0.84, tw / 390), treeProg);
    } else {
      ctx.textAlign = "center"; ctx.fillStyle = "#ffe8a3"; ctx.font = "bold 14px Avenir Next, sans-serif";
      ctx.fillText(`Prezenty: ${caught}/${TARGET_GIFTS} · Wynik: ${score}`, W/2, 92);
    }

    falling.forEach(it => {
      if (it.kind === "gift") {
        drawGlow(it.x, it.y, 28, it.col + "55");
        roundBox(it.x - 16, it.y - 16, 32, 32, 6, it.col, "#ffe8a3", 2);
        ctx.fillStyle = "#f0f6ff"; ctx.font = "bold 12px Avenir Next, sans-serif";
        ctx.fillText(it.label, it.x, it.y - 24);
      } else if (it.kind === "slip") {
        ctx.fillStyle = "#627391"; ctx.beginPath(); ctx.arc(it.x, it.y, 15, 0, Math.PI*2); ctx.fill();
        ctx.fillStyle = "#ff9ea8"; ctx.font = "bold 12px Avenir Next, sans-serif";
        ctx.fillText(it.label, it.x, it.y - 22);
      } else {
        drawGlow(it.x, it.y, 44, "rgba(255,232,163,0.6)");
        ctx.fillStyle = "#ffe8a3"; ctx.beginPath(); ctx.arc(it.x, it.y, 20, 0, Math.PI*2); ctx.fill();
        ctx.fillStyle = "#ffe8a3"; ctx.font = "bold 13px Avenir Next, sans-serif";
        ctx.fillText(it.label, it.x, it.y - 28);
      }
    });

    const sy = H - 78;
    drawGlow(sleighX, sy, 48, "rgba(244,203,108,0.28)");
    ctx.fillStyle = "#c42c3e"; ctx.strokeStyle = "#ffe8a3"; ctx.lineWidth = 2;
    ctx.beginPath();
    ctx.moveTo(sleighX - 58, sy - 10); ctx.lineTo(sleighX + 58, sy - 10);
    ctx.lineTo(sleighX + 46, sy + 14); ctx.lineTo(sleighX - 46, sy + 14);
    ctx.closePath(); ctx.fill(); ctx.stroke();
  }
  else if (scene === "FINALE") {
    const split = W > 920;
    const treeX = split ? W * 0.24 : W * 0.5;
    const treeY = split ? H - 140 : H * 0.43;
    ornamentSpots = drawTree(treeX, treeY, split ? Math.min(1.12, H / 700) : 0.60, 1.0);

    const cx = split ? W * 0.44 : 18, cy = split ? 72 : H * 0.49;
    const cw = split ? W - cx - 28 : W - 36, ch = split ? H - 148 : H * 0.41;
    roundBox(cx, cy, cw, ch, 22, "rgba(16,30,58,0.85)", "#f4cb6c", 2);

    ctx.textAlign = "left";
    ctx.fillStyle = "#ffe8a3"; ctx.font = "bold 13px Avenir Next, sans-serif";
    ctx.fillText(`DLA: ${CFG.recipient_name.toUpperCase()}  ·  ${CFG.recipient_company}`, cx + 28, cy + 38);

    ctx.fillStyle = "#f0f6ff";
    let tSize = 26;
    ctx.font = `bold ${tSize}px Georgia, serif`;
    while (tSize > 15 && ctx.measureText(CFG.greeting_title).width > cw - 56) {
      tSize--; ctx.font = `bold ${tSize}px Georgia, serif`;
    }
    ctx.fillText(CFG.greeting_title, cx + 28, cy + 74);

    const full = (CFG.greeting_lines || []).join("\n");
    const shown = full.slice(0, Math.floor(typeChars)).split("\n");
    ctx.font = `${split ? 16 : 14}px Avenir Next, sans-serif`; ctx.fillStyle = "#f0f6ff";
    shown.forEach((ln, i) => ctx.fillText(ln, cx + 28, cy + 114 + i * (split ? 26 : 21)));

    const ms = (CFG.milestones || [])[selectedMilestone % (CFG.milestones || [{}]).length];
    if (ms && ch > 320) {
      roundBox(cx + 26, cy + 240, cw - 52, 120, 14, "rgba(12,26,52,0.9)", "rgba(72,218,198,0.6)", 1);
      ctx.fillStyle = "#48dac6"; ctx.font = "bold 12px monospace";
      ctx.fillText(ms.badge || "", cx + 42, cy + 266);
      ctx.fillStyle = "#ffe8a3"; ctx.font = "bold 18px Georgia, serif";
      ctx.fillText(ms.title || "", cx + 42, cy + 292);
      ctx.fillStyle = "#b0c1de"; ctx.font = "14px Avenir Next, sans-serif";
      ctx.fillText((ms.description || "").slice(0, 72), cx + 42, cy + 322);
    }

    ctx.fillStyle = "#ffe8a3"; ctx.font = `bold ${split ? 18 : 15}px Georgia, serif`;
    ctx.fillText(`— ${CFG.sender_name}`, cx + 28, cy + ch - 42);
    ctx.fillStyle = "#b0c1de"; ctx.font = "12px Avenir Next, sans-serif";
    ctx.fillText(CFG.sender_tagline || "", cx + 28, cy + ch - 18);

    if (!hideUi && split) {
      ctx.textAlign = "center"; ctx.fillStyle = "#ffe8a3"; ctx.font = "12px Avenir Next, sans-serif";
      ctx.fillText("Kliknij bombki na choince lub dowolne miejsce na niebie!", treeX, treeY + 66);
    }
  }

  drawParticles();
}

let lastT = performance.now();
function loop(now) {
  const dt = Math.min((now - lastT) / 1000, 0.05);
  lastT = now; tGlobal += dt;

  const wind = ((mouseX / Math.max(W,1)) - 0.5) * 40;
  flakes.forEach(f => {
    f.y += f.vy * dt;
    f.x += (wind * [0.4,0.85,1.3][f.layer] + Math.sin(tGlobal*1.4 + f.phase)*18) * dt;
    if (f.y > H + 8) { f.y = -8; f.x = Math.random() * W; }
    if (f.x < -10) f.x = W + 10; else if (f.x > W + 10) f.x = -10;
  });

  rockets = rockets.filter(r => {
    r.x += r.vx * dt; r.y += r.vy * dt; r.vy += 210 * dt;
    if (r.y <= r.targetY || r.vy >= -30) {
      emitBurst(r.x, r.y, [r.col, "#ffe8a3", "#f0f6ff"], 42, 240);
      playBell(523.25, 0.25, 0.06);
      return false;
    }
    return true;
  });
  sparks = sparks.filter(s => {
    s.life -= dt; if (s.life <= 0) return false;
    s.vy += 150 * dt; s.x += s.vx * dt; s.y += s.vy * dt;
    return true;
  });
  floatTexts = floatTexts.filter(ft => {
    ft.life -= dt; ft.y -= 40 * dt; return ft.life > 0;
  });

  if (scene === "ENVELOPE" && envOpening) {
    envProg += dt * 0.68;
    if (envProg >= 1.2) { envOpening = false; envProg = 0; enterScene("GAME"); }
  }
  else if (scene === "GAME") {
    const playW = W > 820 ? Math.min(W * 0.62, 760) : W - 32;
    if (keys["ArrowLeft"] || keys["KeyA"]) targetSleighX -= 520 * dt;
    if (keys["ArrowRight"] || keys["KeyD"]) targetSleighX += 520 * dt;
    targetSleighX = Math.max(75, Math.min(playW - 45, targetSleighX));
    sleighX += (targetSleighX - sleighX) * Math.min(1, dt * 14);
    treeProg += ((winTriggered ? 1 : caught / TARGET_GIFTS) - treeProg) * Math.min(1, dt * 4.5);

    if (winTriggered) {
      finaleDelay += dt;
      if (finaleDelay >= 1.1) enterScene("FINALE");
    } else {
      spawnT -= dt;
      if (spawnT <= 0 && !starSpawned) {
        spawnT = 0.78 + Math.random() * 0.35;
        const sx = 65 + Math.random() * (playW - 130);
        if (caught >= TARGET_GIFTS) {
          starSpawned = true;
          falling.push({ x: playW/2, y: 50, vy: 165, kind: "star", label: "Gwiazda Finału!", col: "#ffe8a3" });
        } else if (Math.random() < 0.75) {
          const [lbl, col] = VALUES[valIdx++ % VALUES.length];
          falling.push({ x: sx, y: 50, vy: 185 + caught*7, kind: "gift", label: lbl, col });
        } else {
          falling.push({ x: sx, y: 50, vy: 215, kind: "slip", label: "Poślizg", col: "#627391" });
        }
      }
      const sy = H - 78;
      falling = falling.filter(it => {
        it.y += it.vy * dt;
        if (Math.abs(it.x - sleighX) < 62 && Math.abs(it.y - sy) < 28) {
          if (it.kind === "gift") {
            caught = Math.min(TARGET_GIFTS, caught + 1); combo++; score += 100 * combo;
            playNextCarol();
            emitBurst(it.x, it.y, [it.col, "#ffe8a3"], 24, 180);
            floatTexts.push({ x: it.x, y: it.y - 16, txt: `+${it.label}!`, col: it.col, life: 1.0, max: 1.0 });
            if (caught >= TARGET_GIFTS && !starSpawned) {
              starSpawned = true;
              falling.push({ x: playW/2, y: 50, vy: 165, kind: "star", label: "Gwiazda Finału!", col: "#ffe8a3" });
            }
          } else if (it.kind === "slip") {
            combo = 0; score = Math.max(0, score - 50);
            playBell(180, 0.2, 0.1);
            floatTexts.push({ x: it.x, y: it.y - 16, txt: "-Poślizg", col: "#ff9ea8", life: 1.0, max: 1.0 });
          } else if (it.kind === "star") {
            winTriggered = true; playFinaleChord();
            emitBurst(it.x, it.y, ["#ffe8a3","#2eae80","#c42c3e"], 55, 280);
          }
          return false;
        }
        if (it.y > H + 30) {
          if (it.kind === "star") { it.y = 50; return true; }
          return false;
        }
        return true;
      });
    }
  }
  else if (scene === "FINALE") {
    typeChars += dt * 42;
    fwTimer -= dt;
    if (fwTimer <= 0) {
      fwTimer = 2.4 + Math.random() * 1.4;
      launchFirework(W * (0.15 + Math.random() * 0.7), H * (0.14 + Math.random() * 0.18));
    }
  }

  drawFrame(false);
  requestAnimationFrame(loop);
}
requestAnimationFrame(loop);
</script>
</body>
</html>
"""


def build_interactive_html(cfg: Dict[str, Any]) -> str:
    """Generuje samowystarczalną, interaktywną stronę HTML5 na podstawie config.json."""
    safe_json = json.dumps(cfg, ensure_ascii=False).replace("</", "<\\/")
    return HTML_TEMPLATE.replace("__CONFIG_JSON__", safe_json)


def sync_github_pages_index(cfg: Dict[str, Any]) -> Path:
    """Aktualizuje plik index.html w katalogu głównym pod GitHub Pages."""
    index_path = APP_DIR / "index.html"
    index_path.write_text(build_interactive_html(cfg), encoding="utf-8")
    return index_path


# ---------------------------------------------------------------------------
# 2. ANIMOWANY GIF ZAPROSZENIA + GOTOWY SZKIC E-MAILA (.EML)
# ---------------------------------------------------------------------------

def export_animated_gif(
    render_frame_fn: Callable[[float, pygame.Surface], None],
    out_path: Path,
) -> Path:
    """Renderuje płynną animację GIF (22 klatki) do wklejenia w treść maila."""
    frames: List[Image.Image] = []
    temp_surf = pygame.Surface((WIDTH, HEIGHT))
    target_size = (760, 494)

    for _ in range(22):
        render_frame_fn(0.09, temp_surf)
        raw = pygame.image.tostring(temp_surf, "RGB")
        pil_img = Image.frombytes("RGB", (WIDTH, HEIGHT), raw)
        pil_img = pil_img.resize(target_size, Image.Resampling.LANCZOS)
        frames.append(pil_img.convert("P", palette=Image.Palette.ADAPTIVE, colors=128))

    frames[0].save(
        str(out_path),
        save_all=True,
        append_images=frames[1:],
        duration=90,
        loop=0,
        optimize=True,
    )
    return out_path


def export_email_package(
    cfg: Dict[str, Any],
    render_frame_fn: Callable[[float, pygame.Surface], None],
) -> Tuple[Path, Path, Path]:
    """
    Aktualizuje index.html dla GitHub Pages i tworzy paczkę w eksporty/:
      1. index.html                      (gotowe pod GitHub Pages)
      2. animacja_<firma>.gif            (ruchomy podgląd do wklejenia w maila)
      3. wiadomosc_<firma>.eml           (gotowy szkic maila z GIF-em i załącznikiem HTML)
    """
    EXPORTS_DIR.mkdir(parents=True, exist_ok=True)
    slug = _slugify(cfg.get("recipient_company", "kontrahent"))

    index_path = sync_github_pages_index(cfg)
    gif_path = EXPORTS_DIR / f"animacja_{slug}.gif"
    eml_path = EXPORTS_DIR / f"wiadomosc_{slug}.eml"

    export_animated_gif(render_frame_fn, gif_path)

    msg = EmailMessage()
    msg["Subject"] = (
        f"Wesołych Świąt i Szczęśliwego Nowego Roku {cfg.get('year_upcoming', '2027')} "
        f"— Interaktywna Karta dla {cfg.get('recipient_company', 'Partnera')}"
    )
    msg["X-Unsent"] = "1"

    lines_html = "<br/>".join(html.escape(line) for line in cfg.get("greeting_lines", []))
    rec_name_e = html.escape(cfg.get("recipient_name", ""))
    rec_comp_e = html.escape(cfg.get("recipient_company", ""))
    title_e = html.escape(cfg.get("greeting_title", ""))
    sender_e = html.escape(cfg.get("sender_name", ""))
    tagline_e = html.escape(cfg.get("sender_tagline", ""))

    plain_text = (
        f"Szanowny/Drogi {cfg.get('recipient_name', '')},\n\n"
        f"{cfg.get('greeting_title', '')}\n\n"
        + "\n".join(cfg.get("greeting_lines", []))
        + "\n\nOtwórz naszą interaktywną kartę świąteczną (link GitHub Pages lub załącznik index.html).\n\n"
        f"Serdecznie pozdrawiamy,\n{cfg.get('sender_name', '')}"
    )
    msg.set_content(plain_text)

    html_body = f"""\
<html>
  <body style="margin:0;padding:24px;background:#0b152c;font-family:Segoe UI,Arial,sans-serif;color:#f0f6ff;">
    <div style="max-width:640px;margin:0 auto;background:#101e3a;border:1px solid #b8862d;border-radius:16px;padding:24px;">
      <p style="color:#ffe8a3;font-size:13px;font-weight:bold;letter-spacing:1px;margin:0 0 8px 0;">
        DLA: {rec_name_e} · {rec_comp_e}
      </p>
      <h2 style="color:#ffffff;font-family:Georgia,serif;margin:0 0 14px 0;">
        {title_e}
      </h2>
      <p style="line-height:1.6;color:#dbe7ff;margin:0 0 18px 0;">
        {lines_html}
      </p>
      <div style="text-align:center;margin:18px 0;">
        <img src="cid:card_preview" alt="Interaktywna Karta Świąteczna" style="max-width:100%;border-radius:12px;border:1px solid #f4cb6c;" />
      </div>
      <p style="background:#172a4f;border-left:3px solid #f4cb6c;padding:12px 14px;border-radius:8px;font-size:14px;color:#ffe8a3;">
        <strong>Otwórz interaktywną kartkę z grą i muzyką:</strong> wklej tu swój link z GitHub Pages lub uruchom załącznik <code>karta_swiateczna.html</code>.
      </p>
      <p style="margin:18px 0 0 0;color:#ffe8a3;font-family:Georgia,serif;font-weight:bold;">
        — {sender_e}
      </p>
      <p style="margin:4px 0 0 0;color:#b0c1de;font-size:12px;">
        {tagline_e}
      </p>
    </div>
  </body>
</html>
"""
    msg.add_alternative(html_body, subtype="html")
    msg.get_payload()[1].add_related(
        gif_path.read_bytes(),
        maintype="image",
        subtype="gif",
        cid="card_preview",
        filename=gif_path.name,
    )
    msg.add_attachment(
        index_path.read_bytes(),
        maintype="text",
        subtype="html",
        filename="karta_swiateczna.html",
    )

    eml_path.write_bytes(bytes(msg))
    return index_path, gif_path, eml_path
