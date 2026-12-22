// A stand-in opponent: joins the film server as an older client (ViaVersion lets it in) and does what direct.py types.
//   node bot.js <name>    then one command a line: chat <text> | look <yaw> <pitch> | go <forward|left|right> <0|1> | jump | swing | rate <n> | quit
// `rate 0.1` slows the player down with the server's own clock (tick rate 2), so a fall or a knock looks right on film.
const { performance } = require('perf_hooks');
const real = performance.now.bind(performance);
let rate = 1, base = real(), told = base;
const clock = () => told + (real() - base) * rate;
performance.now = clock;
const mineflayer = require('mineflayer');
const bot = mineflayer.createBot({ host: '127.0.0.1', port: 25565, username: process.argv[2], version: '1.21.4', auth: 'offline' });
bot.on('spawn', () => console.log('spawned'));
bot.on('kicked', (why) => console.log('kicked', JSON.stringify(why)));
bot.on('error', (e) => console.log('error', e.message));
bot.on('death', () => console.log('died'));
require('readline').createInterface({ input: process.stdin }).on('line', (line) => {
  const [op, ...rest] = line.split(' ');
  if (op === 'chat') bot.chat(rest.join(' '));
  if (op === 'look') bot.look(-(Number(rest[0]) - 180) * Math.PI / 180, -Number(rest[1]) * Math.PI / 180, true);
  if (op === 'go') bot.setControlState(rest[0], rest[1] === '1');
  if (op === 'jump') { bot.setControlState('jump', true); setTimeout(() => bot.setControlState('jump', false), 300); }
  if (op === 'swing') bot.swingArm('right');
  if (op === 'window') { if (bot.currentWindow) { console.log('window', JSON.stringify(bot.currentWindow.title), bot.currentWindow.slots.map((i, n) => i && n + ':' + i.name).filter(Boolean).join(' ')); confirm(bot.currentWindow); } }
  if (op === 'rate') { told = clock(); base = real(); rate = Number(rest[0]); }
  if (op === 'quit') { bot.quit(); process.exit(0); }
});
// The auction plugin asks before it lists: press the last green pane (the ones before it change the price and time).
function confirm(w) {
  const yes = w.slots.slice(0, 45).findLastIndex((i) => i && i.name === 'lime_stained_glass_pane');
  if (yes >= 0) bot.clickWindow(yes, 0, 0).catch(() => {});
}
bot.on('message', (m) => console.log('chat', m.toString()));
