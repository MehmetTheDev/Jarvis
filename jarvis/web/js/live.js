import { readBands } from "./voice.js";

const ENDPOINT = "wss://generativelanguage.googleapis.com/ws/google.ai.generativelanguage.v1beta.GenerativeService.BidiGenerateContent";
const INPUT_RATE = 16000;
const OUTPUT_RATE = 24000;

function toBase64(bytes) {
  let binary = "";
  for (let i = 0; i < bytes.length; i += 0x8000) {
    binary += String.fromCharCode.apply(null, bytes.subarray(i, i + 0x8000));
  }
  return btoa(binary);
}

function fromBase64(text) {
  const binary = atob(text);
  const bytes = new Uint8Array(binary.length);
  for (let i = 0; i < binary.length; i++) bytes[i] = binary.charCodeAt(i);
  return bytes;
}

function downsample(input, fromRate) {
  const ratio = fromRate / INPUT_RATE;
  const length = Math.floor(input.length / ratio);
  const out = new Int16Array(length);
  for (let i = 0; i < length; i++) {
    const start = Math.floor(i * ratio);
    const end = Math.min(input.length, Math.floor((i + 1) * ratio));
    let sum = 0;
    for (let j = start; j < end; j++) sum += input[j];
    const value = Math.max(-1, Math.min(1, sum / Math.max(1, end - start)));
    out[i] = value < 0 ? value * 0x8000 : value * 0x7fff;
  }
  return out;
}

function rateOf(mime) {
  const match = /rate=(\d+)/.exec(mime || "");
  return match ? Number(match[1]) : OUTPUT_RATE;
}

function decode(data) {
  if (typeof data === "string") return JSON.parse(data);
  return JSON.parse(new TextDecoder().decode(data));
}

export class LiveSession {
  constructor(hub, mic, handlers) {
    this.hub = hub;
    this.mic = mic;
    this.on = handlers;
    this.socket = null;
    this.ready = false;
    this.active = false;
    this.resume = "";
    this.model = "";
    this.sources = new Set();
    this.cursor = 0;
    this.userText = "";
    this.replyText = "";
    this.state = "idle";
    this.retries = 0;
  }

  setState(next) {
    if (this.state === next) return;
    this.state = next;
    this.on.state(next);
  }

  async start(config) {
    if (this.active) return;
    this.config = config;
    this.active = true;
    this.setState("connecting");
    await this.mic.open();
    if (!this.active) return;
    this.startMic();
    let last = null;
    for (const model of config.models) {
      if (!this.active) return;
      try {
        await this.open(model);
        this.model = model;
        this.setState("listening");
        return;
      } catch (error) {
        last = error;
      }
    }
    this.stop();
    throw last || new Error("live");
  }

  declarations(model) {
    const sync = (this.config.sync || []).some((tag) => model.includes(tag));
    return this.config.tools.map((tool) => (sync ? tool : { ...tool, behavior: "BLOCKING" }));
  }

  open(model) {
    return new Promise((resolve, reject) => {
      const socket = new WebSocket(`${ENDPOINT}?key=${encodeURIComponent(this.config.key)}`);
      socket.binaryType = "arraybuffer";
      let settled = false;
      socket.onopen = () => {
        const setup = {
          model: `models/${model}`,
          generationConfig: {
            responseModalities: ["AUDIO"],
            speechConfig: { voiceConfig: { prebuiltVoiceConfig: { voiceName: this.config.voice } } },
          },
          systemInstruction: { parts: [{ text: this.config.system }] },
          inputAudioTranscription: {},
          outputAudioTranscription: {},
          contextWindowCompression: { slidingWindow: {} },
          sessionResumption: this.resume ? { handle: this.resume } : {},
        };
        if (this.config.tools.length) setup.tools = [{ functionDeclarations: this.declarations(model) }];
        socket.send(JSON.stringify({ setup }));
      };
      socket.onmessage = (event) => {
        let message;
        try {
          message = decode(event.data);
        } catch (error) {
          return;
        }
        if (message.setupComplete && !settled) {
          settled = true;
          if (!this.active) {
            socket.onclose = null;
            socket.close(1000);
            reject(new Error("stopped"));
            return;
          }
          if (this.socket && this.socket !== socket) {
            const old = this.socket;
            old.onclose = null;
            try { old.close(1000); } catch (error) {}
          }
          this.socket = socket;
          this.ready = true;
          this.retries = 0;
          resolve();
          return;
        }
        if (settled) this.handle(message);
      };
      socket.onerror = () => {};
      socket.onclose = (event) => {
        if (!settled) {
          settled = true;
          reject(new Error(event.reason || `Gemini Live bağlantısı kapandı (${event.code})`));
          return;
        }
        if (this.socket !== socket) return;
        this.ready = false;
        this.socket = null;
        if (this.active) this.reconnect(event.reason || String(event.code));
      };
    });
  }

  async reconnect(reason) {
    if (this.retries >= 3) {
      this.on.error(`Gemini Live: ${reason}`);
      this.stop();
      return;
    }
    this.retries += 1;
    this.setState("connecting");
    try {
      await this.open(this.model);
      this.setState(this.sources.size ? "speaking" : "listening");
    } catch (error) {
      this.resume = "";
      setTimeout(() => this.active && this.reconnect(error.message), 800);
    }
  }

  send(payload) {
    if (this.socket && this.ready && this.socket.readyState === WebSocket.OPEN) {
      this.socket.send(JSON.stringify(payload));
      return true;
    }
    return false;
  }

  sendText(text) {
    if (!text) return false;
    this.userText = text;
    return this.send({ realtimeInput: { text } });
  }

  startMic() {
    const context = this.hub.ensure();
    this.source = context.createMediaStreamSource(this.mic.stream);
    this.processor = context.createScriptProcessor(4096, 1, 1);
    this.sink = context.createGain();
    this.sink.gain.value = 0;
    this.processor.onaudioprocess = (event) => {
      if (!this.ready) return;
      const input = event.inputBuffer.getChannelData(0);
      if (this.sources.size) {
        let peak = 0;
        for (let i = 0; i < input.length; i += 4) peak = Math.max(peak, Math.abs(input[i]));
        if (peak < 0.2) input.fill(0);
      }
      const pcm = downsample(input, context.sampleRate);
      this.send({ realtimeInput: { audio: { data: toBase64(new Uint8Array(pcm.buffer)), mimeType: `audio/pcm;rate=${INPUT_RATE}` } } });
    };
    this.source.connect(this.processor);
    this.processor.connect(this.sink);
    this.sink.connect(context.destination);
  }

  handle(message) {
    const update = message.sessionResumptionUpdate;
    if (update && update.resumable && update.newHandle) this.resume = update.newHandle;
    if (message.goAway && this.socket) {
      const old = this.socket;
      this.socket = null;
      this.ready = false;
      old.onclose = null;
      old.close();
      this.reconnect("goAway");
      return;
    }
    if (message.toolCall) this.runTools(message.toolCall.functionCalls || []);
    const content = message.serverContent;
    if (!content) return;
    if (content.interrupted) this.flush();
    for (const part of (content.modelTurn && content.modelTurn.parts) || []) {
      if (part.inlineData && part.inlineData.data && (part.inlineData.mimeType || "").startsWith("audio")) {
        this.play(part.inlineData.data, rateOf(part.inlineData.mimeType));
      }
    }
    if (content.inputTranscription && content.inputTranscription.text) {
      this.userText += content.inputTranscription.text;
      this.on.user(this.userText.trim());
    }
    if (content.outputTranscription && content.outputTranscription.text) {
      this.replyText += content.outputTranscription.text;
      this.on.reply(this.replyText.trim());
    }
    if (content.turnComplete) {
      const turn = { user: this.userText.trim(), assistant: this.replyText.trim() };
      this.userText = "";
      this.replyText = "";
      if (turn.user || turn.assistant) this.on.turn(turn);
      if (!this.sources.size) this.setState("listening");
    }
  }

  async runTools(calls) {
    if (!calls.length) return;
    this.setState("thinking");
    const responses = await Promise.all(calls.map(async (call) => {
      let response;
      try {
        response = await this.on.tool({ id: call.id, name: call.name, args: call.args || {} });
      } catch (error) {
        response = { error: error.message || "tool" };
      }
      return { id: call.id, name: call.name, response };
    }));
    this.send({ toolResponse: { functionResponses: responses } });
    this.setState(this.sources.size ? "speaking" : "listening");
  }

  play(data, rate) {
    if (this.on.muted && this.on.muted()) return;
    const context = this.hub.ensure();
    const bytes = fromBase64(data);
    const samples = new Int16Array(bytes.buffer, 0, bytes.length >> 1);
    if (!samples.length) return;
    const buffer = context.createBuffer(1, samples.length, rate);
    const channel = buffer.getChannelData(0);
    for (let i = 0; i < samples.length; i++) channel[i] = samples[i] / 0x8000;
    const source = context.createBufferSource();
    source.buffer = buffer;
    source.connect(this.hub.output);
    const at = Math.max(context.currentTime + 0.04, this.cursor);
    source.start(at);
    this.cursor = at + buffer.duration;
    this.sources.add(source);
    source.onended = () => {
      this.sources.delete(source);
      if (!this.sources.size && this.state === "speaking") this.setState("listening");
    };
    this.setState("speaking");
  }

  flush() {
    for (const source of this.sources) {
      source.onended = null;
      try { source.stop(); } catch (error) {}
    }
    this.sources.clear();
    this.cursor = 0;
    if (this.replyText) {
      const turn = { user: this.userText.trim(), assistant: `${this.replyText.trim()} …` };
      this.userText = "";
      this.replyText = "";
      this.on.turn(turn);
    }
    if (this.active) this.setState("listening");
  }

  reading() {
    if (this.sources.size && this.hub.output) {
      if (!this.outBuffer) this.outBuffer = new Uint8Array(this.hub.output.frequencyBinCount);
      return readBands(this.hub.output, this.outBuffer, 1.5);
    }
    return this.mic.reading();
  }

  stop() {
    const wasActive = this.active;
    this.active = false;
    this.ready = false;
    if (this.processor) {
      this.processor.onaudioprocess = null;
      try { this.source.disconnect(); this.processor.disconnect(); this.sink.disconnect(); } catch (error) {}
      this.processor = null;
    }
    if (this.socket) {
      const socket = this.socket;
      this.socket = null;
      socket.onclose = null;
      try { socket.close(1000); } catch (error) {}
    }
    for (const source of this.sources) {
      source.onended = null;
      try { source.stop(); } catch (error) {}
    }
    this.sources.clear();
    this.cursor = 0;
    if (this.userText.trim() || this.replyText.trim()) {
      this.on.turn({ user: this.userText.trim(), assistant: this.replyText.trim() });
      this.userText = "";
      this.replyText = "";
    }
    this.state = "idle";
    if (wasActive) this.on.closed();
  }
}
