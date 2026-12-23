const SILENCE = "data:audio/wav;base64,UklGRiQAAABXQVZFZm10IBAAAAABAAEAESsAACJWAAACABAAZGF0YQAAAAA=";
const BANDS = 12;

export function readBands(analyser, buffer, gain = 1) {
  analyser.getByteFrequencyData(buffer);
  const usable = Math.floor(buffer.length * 0.55);
  const bands = new Float32Array(BANDS);
  let total = 0;
  for (let b = 0; b < BANDS; b++) {
    const from = Math.floor(Math.pow(b / BANDS, 1.6) * usable) + 1;
    const to = Math.max(from + 1, Math.floor(Math.pow((b + 1) / BANDS, 1.6) * usable) + 1);
    let sum = 0;
    for (let i = from; i < to; i++) sum += buffer[i];
    const value = Math.min(1, (sum / (to - from) / 255) * gain);
    bands[b] = value;
    total += value;
  }
  const order = [0, 6, 3, 9, 1, 7, 4, 10, 2, 8, 5, 11];
  const spread = new Float32Array(BANDS);
  order.forEach((slot, index) => (spread[slot] = bands[index]));
  return { bands: spread, level: Math.min(1, (total / BANDS) * 1.6) };
}

export class AudioHub {
  constructor() {
    this.context = null;
    this.player = null;
    this.output = null;
    this.outBuffer = null;
    this.unlocked = false;
    this.playing = false;
    this.finish = null;
    this.synthetic = 0;
  }

  ensure() {
    if (!this.context) {
      const Context = window.AudioContext || window.webkitAudioContext;
      this.context = new Context();
      this.output = this.context.createAnalyser();
      this.output.fftSize = 256;
      this.output.smoothingTimeConstant = 0.6;
      this.output.connect(this.context.destination);
      this.outBuffer = new Uint8Array(this.output.frequencyBinCount);
    }
    if (this.context.state === "suspended") this.context.resume().catch(() => {});
    return this.context;
  }

  ensurePlayer() {
    const context = this.ensure();
    if (!this.player) {
      this.player = new Audio();
      this.player.preload = "auto";
      this.player.setAttribute("playsinline", "");
      context.createMediaElementSource(this.player).connect(this.output);
    }
    return this.player;
  }

  unlock() {
    if (this.unlocked) return;
    this.unlocked = true;
    try {
      const player = this.ensurePlayer();
      player.src = SILENCE;
      player.play().catch(() => (this.unlocked = false));
    } catch (error) {
      this.unlocked = false;
    }
  }

  play(blob) {
    this.cancel();
    const player = this.ensurePlayer();
    const url = URL.createObjectURL(blob);
    return new Promise((resolve, reject) => {
      const done = (error) => {
        if (!this.playing) return;
        this.playing = false;
        this.finish = null;
        player.onended = player.onerror = null;
        URL.revokeObjectURL(url);
        error ? reject(error) : resolve();
      };
      this.playing = true;
      this.finish = () => done(null);
      player.onended = () => done(null);
      player.onerror = () => done(new Error("audio"));
      player.src = url;
      player.play().catch(done);
    });
  }

  speakLocally(text, lang) {
    this.cancel();
    return new Promise((resolve) => {
      if (!("speechSynthesis" in window)) return resolve();
      const utterance = new SpeechSynthesisUtterance(text);
      utterance.lang = lang === "en" ? "en-GB" : "tr-TR";
      const voice = speechSynthesis.getVoices().find((v) => v.lang.startsWith(utterance.lang.slice(0, 2)));
      if (voice) utterance.voice = voice;
      utterance.rate = 1.04;
      this.playing = true;
      const done = () => {
        this.playing = false;
        this.synthetic = 0;
        this.finish = null;
        resolve();
      };
      utterance.onboundary = () => (this.synthetic = 0.7 + Math.random() * 0.3);
      utterance.onend = done;
      utterance.onerror = done;
      this.finish = () => {
        speechSynthesis.cancel();
        done();
      };
      speechSynthesis.speak(utterance);
    });
  }

  cancel() {
    if (this.player && this.playing) {
      this.player.pause();
      this.player.removeAttribute("src");
    }
    if (this.finish) this.finish();
    if ("speechSynthesis" in window) speechSynthesis.cancel();
  }

  reading() {
    if (!this.playing) return { level: 0, bands: null };
    if (this.synthetic > 0) {
      this.synthetic *= 0.94;
      const bands = new Float32Array(BANDS).map((_, i) => this.synthetic * (0.5 + 0.5 * Math.sin(performance.now() / 90 + i)));
      return { level: this.synthetic * 0.7, bands };
    }
    if (!this.output) return { level: 0, bands: null };
    return readBands(this.output, this.outBuffer, 1.5);
  }
}

export class Microphone {
  constructor(hub) {
    this.hub = hub;
    this.stream = null;
    this.analyser = null;
    this.buffer = null;
  }

  async open() {
    if (this.stream) return this.stream;
    if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
      throw new Error("insecure");
    }
    this.stream = await navigator.mediaDevices.getUserMedia({
      audio: { echoCancellation: true, noiseSuppression: true, autoGainControl: true },
    });
    const context = this.hub.ensure();
    this.analyser = context.createAnalyser();
    this.analyser.fftSize = 512;
    this.analyser.smoothingTimeConstant = 0.5;
    context.createMediaStreamSource(this.stream).connect(this.analyser);
    this.buffer = new Uint8Array(this.analyser.frequencyBinCount);
    return this.stream;
  }

  close() {
    if (this.stream) this.stream.getTracks().forEach((track) => track.stop());
    this.stream = null;
    this.analyser = null;
  }

  reading() {
    if (!this.analyser) return { level: 0, bands: null };
    return readBands(this.analyser, this.buffer, 2.2);
  }
}

export function browserRecognition() {
  return window.SpeechRecognition || window.webkitSpeechRecognition || null;
}

export class Listener {
  constructor(mic, options) {
    this.mic = mic;
    this.options = options;
    this.active = false;
    this.recognition = null;
    this.recorder = null;
    this.timer = null;
  }

  mode() {
    const wanted = this.options.engine();
    if (wanted !== "browser") return "server";
    return browserRecognition() ? "browser" : "server";
  }

  async start() {
    if (this.active) return;
    await this.mic.open();
    this.active = true;
    if (this.mode() === "browser") this.startBrowser();
    else this.startRecorder();
  }

  stop() {
    this.active = false;
    clearInterval(this.timer);
    if (this.recognition) {
      this.recognition.onend = null;
      try { this.recognition.stop(); } catch (error) {}
      this.recognition = null;
    }
    if (this.recorder && this.recorder.state !== "inactive") {
      this.discard = true;
      this.recorder.stop();
    }
    this.recorder = null;
  }

  startBrowser() {
    const Recognition = browserRecognition();
    const recognition = new Recognition();
    recognition.lang = this.options.lang() === "en" ? "en-US" : "tr-TR";
    recognition.interimResults = true;
    recognition.continuous = this.options.continuous();
    recognition.maxAlternatives = 1;
    let finalText = "";
    recognition.onresult = (event) => {
      let interim = "";
      for (let i = event.resultIndex; i < event.results.length; i++) {
        const piece = event.results[i][0].transcript;
        if (event.results[i].isFinal) {
          finalText += piece;
          this.options.onFinal(finalText.trim());
          finalText = "";
        } else {
          interim += piece;
        }
      }
      if (interim) this.options.onInterim(interim.trim());
    };
    recognition.onerror = (event) => {
      if (event.error === "not-allowed" || event.error === "service-not-allowed") {
        this.options.onError("denied");
        this.active = false;
      } else if (event.error === "network") {
        this.options.onError("network");
      }
    };
    recognition.onend = () => {
      if (this.active && this.options.continuous()) {
        setTimeout(() => this.active && this.startBrowser(), 250);
      } else {
        this.active = false;
        this.options.onEnd();
      }
    };
    this.recognition = recognition;
    try {
      recognition.start();
    } catch (error) {
      this.options.onError("start");
    }
  }

  startRecorder() {
    const types = ["audio/webm;codecs=opus", "audio/webm", "audio/mp4", "audio/ogg"];
    const type = types.find((item) => window.MediaRecorder && MediaRecorder.isTypeSupported(item)) || "";
    const recorder = new MediaRecorder(this.mic.stream, type ? { mimeType: type } : undefined);
    const chunks = [];
    let heard = false;
    let quietSince = 0;
    const started = performance.now();
    this.discard = false;
    recorder.ondataavailable = (event) => event.data.size && chunks.push(event.data);
    recorder.onstop = async () => {
      clearInterval(this.timer);
      const wasActive = this.active;
      this.active = false;
      if (this.discard || !heard || !chunks.length) {
        this.options.onEnd();
        return;
      }
      this.options.onInterim("…");
      try {
        const text = await this.options.upload(new Blob(chunks, { type: recorder.mimeType || type || "audio/webm" }));
        if (text) this.options.onFinal(text);
      } catch (error) {
        this.options.onError(error.message || "upload");
      }
      this.options.onEnd(wasActive);
    };
    recorder.start(250);
    this.recorder = recorder;
    this.timer = setInterval(() => {
      const { level } = this.mic.reading();
      const now = performance.now();
      if (level > 0.09) {
        heard = true;
        quietSince = 0;
      } else if (heard) {
        quietSince = quietSince || now;
      }
      const tooLong = now - started > 25000;
      const silentEnd = heard && quietSince && now - quietSince > 1300;
      const nothing = !heard && now - started > 8000;
      if ((tooLong || silentEnd || nothing) && recorder.state === "recording") recorder.stop();
    }, 80);
  }
}
