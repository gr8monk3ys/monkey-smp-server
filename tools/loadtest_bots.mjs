// Bots for tools/loadtest.py --bots: real clients that join the server, stand or walk, and stay until stopped.
//
//   node loadtest_bots.mjs --port 25565 --scenario still|walk|explore NAME...
//
// Paper has no Carpet, so the load test's players log in over the network like anyone else, with mineflayer
// (installed beside this file by loadtest.py). They speak 26.1; ViaBackwards lets them onto the 26.2 server. The
// server must be in offline mode for the run (loadtest.py sets that on the copy). loadtest.py moves them over RCON;
// here they only join, keep their connection, and for "walk" sprint and jump forward. One line per event, to stdout.
import mineflayer from "mineflayer";

const args = process.argv.slice(2);
const option = (name, fallback) => {
  const i = args.indexOf(name);
  if (i < 0) return fallback;
  const [value] = args.splice(i, 2).slice(1);
  return value;
};
const port = Number(option("--port", "25565"));
const scenario = option("--scenario", "still");
const names = args;
const JOIN_GAP_MS = 1000;
const VERSION = "26.1";

const log = (name, what) => console.log(`${new Date().toISOString()} ${name} ${what}`);
const bots = [];

const RETRIES = 5;
const RETRY_GAP_MS = 5000;
let stopping = false;

// A bot that is turned away before it is in the world tries again a few times, as a player would.
function join(name, attempt = 1) {
  const bot = mineflayer.createBot({ host: "127.0.0.1", port, username: name, auth: "offline", version: VERSION,
    hideErrors: true });
  bots.push(bot);
  let spawned = false;
  bot.once("spawn", () => {
    spawned = true;
    log(name, attempt > 1 ? `joined on try ${attempt}` : "joined");
    if (scenario === "walk") {
      for (const control of ["forward", "sprint", "jump"]) bot.setControlState(control, true);
    }
  });
  bot.on("kicked", (reason) => log(name, `kicked: ${JSON.stringify(reason).slice(0, 200)}`));
  bot.on("error", (err) => log(name, `error: ${err.message}`));
  bot.on("end", (reason) => {
    log(name, `left: ${reason}`);
    if (!spawned && !stopping && attempt < RETRIES) setTimeout(() => join(name, attempt + 1), RETRY_GAP_MS);
  });
}

names.forEach((name, i) => setTimeout(() => join(name), i * JOIN_GAP_MS));

const stop = () => {
  stopping = true;
  for (const bot of bots) bot.quit();
  setTimeout(() => process.exit(0), 2000);
};
process.on("SIGTERM", stop);
process.on("SIGINT", stop);
