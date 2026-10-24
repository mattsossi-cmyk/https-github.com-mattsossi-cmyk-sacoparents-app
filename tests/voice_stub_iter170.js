(() => {
  window.__gum = 0;
  const fakeStream = { getTracks: () => [{ stop() {} }] };
  if (!navigator.mediaDevices) Object.defineProperty(navigator, 'mediaDevices', { value: {}, configurable: true });
  navigator.mediaDevices.getUserMedia = async () => { window.__gum++; return fakeStream; };
  class FakeRecorder {
    constructor(stream, opts) { this.stream = stream; this.mimeType = (opts && opts.mimeType) || 'audio/webm'; this.state = 'inactive'; }
    static isTypeSupported(t) { return t.startsWith('audio/webm'); }
    start() { this.state = 'recording'; }
    stop() {
      if (this.state === 'inactive') return;
      this.state = 'inactive';
      setTimeout(() => {
        this.ondataavailable && this.ondataavailable({ data: new Blob([new Uint8Array(1500)], { type: this.mimeType }) });
        this.onstop && this.onstop();
      }, 50);
    }
  }
  window.MediaRecorder = FakeRecorder;
})();
