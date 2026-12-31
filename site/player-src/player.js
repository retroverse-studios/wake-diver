// The Wake Diver player: 6502.ts's embeddable emulator, Stellerator (MIT,
// Christian Speckner and contributors), with the console's switches as page
// buttons. Taken from Deep Six's hub/player-src. Built into ../player/player.js
// by `npm run build`.
//
//   WakeDiverPlayer.mount({ canvas, rom: 'wake-diver.bin', worker: 'player/worker.js',
//                           keys: element, onState: fn, report: { el, className } })
//   -> { start(), reset(down), select(down), lamp(on), current(on), steady(on), sound(on), resize(), stop() }
//
// Each frame of Wake Diver draws every other column of the picture, so the
// phosphor is turned well up to lay two frames together, as Stella's blend
// does. The cartridge is 3E with RAM, set here rather than guessed. The
// console's Colour/B&W switch is the diver's lamp in a dark wreck: B&W is off.
// The left difficulty switch is the Plenty's current: A runs it, B is still.
// The right one chooses the picture: B draws it steady, in scanlines, and A solid.
//
// report: where "Open my report" appears when a dive is over (../reports/button).
// It needs report-button.js on the page and report-worker.js as the worker.
import * as stelleratorModule from '6502.ts/lib/web/embedded/stellerator/Stellerator';

// The module is CommonJS and bundlers wrap its export in different ways.
function unwrap(m) {
  let v = m;
  while (v && typeof v !== 'function' && 'Stellerator' in v) v = v.Stellerator;
  while (v && typeof v !== 'function' && 'default' in v) v = v.default;
  return v;
}
const Stellerator = unwrap(stelleratorModule);

const VOLUME = 0.5;     // Stellerator's own default

function mount({ canvas, rom, worker, keys, onState, report }) {
  const s = new Stellerator(canvas, worker, {
    keyboardTarget: keys || document,
    fullscreenViaKeyboard: false,
    pauseViaKeyboard: false,
    resetViaKeyboard: false,
    enableGamepad: true,
    enableTouch: true,
    pauseViaTouch: false,
    fullscreenViaTouch: false,
    tvEmulation: 'composite',
    scalingMode: 'qis',
    phosphorLevel: 0.75,
    scanlineLevel: 0.15,
    volume: VOLUME,
  });
  const panel = () => s.getControlPanel();
  const say = (state) => onState && onState(state);
  let bytes = null, watched = false;
  return {
    async start() {
      say('loading');
      if (!bytes) {
        const r = await fetch(rom);
        if (!r.ok) throw new Error(`Could not load ${rom}: ${r.status}`);
        bytes = new Uint8Array(await r.arrayBuffer());
      }
      const state = await s.run(bytes, 'ntsc', { cartridgeType: 'bankswitch_3E' });
      if (state === 'error') throw s.lastError() || new Error('The emulator could not start the game.');
      say('running');
      s.resize();
      if (report && window.ReportButton && !watched) {
        watched = true;
        window.ReportButton.watch({ stellerator: s, rom: bytes, base: worker.replace(/[^/]*$/, ''), ...report });
      }
    },
    // The console's switches. RESET and SELECT are buttons: held while down.
    reset(down) { panel().reset().toggle(down); },
    select(down) { panel().select().toggle(down); },
    lamp(on) { panel().color().toggle(!on); },
    // 6502.ts reads a switch that is toggled on as B.
    current(on) { panel().difficultyPlayer1().toggle(!on); },
    // The right difficulty switch chooses the picture: B is scanlines, A solid, which
    // is what steady(true) asks for since version 1.3.1 turned the two round.
    steady(on) { panel().difficultyPlayer2().toggle(!on); },
    // Sound off sets the volume to nothing; the game plays on as before.
    sound(on) { s.setVolume(on ? VOLUME : 0); },
    resize() { s.resize(); },
    async stop() { await s.stop(); say('stopped'); },
  };
}

window.WakeDiverPlayer = { mount };
