/* Reads the coach's sentences aloud with a voice of the device. */
const VOICES = {
  Male: /guy|andrew|brian|christopher|eric|roger|steffan|ryan|google uk english male|daniel|aaron|alex\b|nathan|evan|tom\b|arthur|gordon|reed|rishi|oliver|david|mark|george|fred|\bmale/i,
  Female: /aria|jenny|ava|emma|michelle|sonia|libby|google us english|samantha|allison|susan|zoe|joelle|nicky|serena|kate|karen|moira|tessa|martha|catherine|zira|hazel|google uk english female|victoria|female/i,
};
const speakable = t => t.replace(/\b([a-h])([1-8])\b/g, (_, f, r) => f.toUpperCase() + r);

class Speaker {
  constructor(settings) {
    this.s = settings; this.turn = 0; this.queue = []; this.now = null; this.log = [];
    this.api = window.speechSynthesis;
    if (this.api) this.api.getVoices();
  }
  voices() { return this.api ? this.api.getVoices().filter(v => /^en/i.test(v.lang)) : []; }
  choose() {
    const all = this.voices(), want = VOICES[this.s.voice], other = VOICES[this.s.voice === 'Male' ? 'Female' : 'Male'];
    const score = v => (want.test(v.name) ? 8 : 0) - (other.test(v.name) && !want.test(v.name) ? 6 : 0) +
      (/natural|neural|premium|enhanced|online/i.test(v.name) ? 4 : 0) + (/^en.US/i.test(v.lang) ? 1 : 0) + (/google/i.test(v.name) ? 1 : 0);
    return all.sort((a, b) => score(b) - score(a))[0] || null;
  }
  next() {                                           // a new turn silences the old one
    this.turn++; this.queue = []; this.now = null;
    if (this.api && (this.api.speaking || this.api.pending)) this.api.cancel();
    return this.turn;
  }
  say(turn, lines) {
    if (turn !== this.turn || this.s.coach !== 'voice' || !this.api) return;
    this.queue.push(...lines);
    if (!this.now) setTimeout(() => this.play(turn), 40);     // Chrome drops speech right after cancel()
  }
  play(turn) {
    if (turn !== this.turn || this.now || !this.queue.length) return;
    const text = this.queue.shift(), u = this.now = new SpeechSynthesisUtterance(speakable(text)), v = this.choose();
    if (v) { u.voice = v; u.lang = v.lang; } else u.lang = 'en-US';
    u.volume = this.s.volume; u.rate = 1;
    u.pitch = v && VOICES[this.s.voice].test(v.name) ? 1 : this.s.voice === 'Male' ? .8 : 1.15;
    u.onend = u.onerror = () => { if (this.now === u) { this.now = null; this.play(turn); } };
    this.log.push(text);
    this.api.speak(u);
  }
}
