// A stand-in opponent: joins the film server as an older client (ViaVersion lets it in) and does what direct.py types.
//   node bot.js <name>    then one command a line: chat <text> | look <yaw> <pitch> | walk <0|1> | jump | swing | quit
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
  if (op === 'walk') bot.setControlState('forward', rest[0] === '1');
  if (op === 'jump') { bot.setControlState('jump', true); setTimeout(() => bot.setControlState('jump', false), 300); }
  if (op === 'swing') bot.swingArm('right');
  if (op === 'quit') { bot.quit(); process.exit(0); }
});
