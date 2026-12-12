// Torrent sidecar: a tiny Node process the Flutter app talks to over stdin/stdout (one JSON object per line).
//   in : {"id":1,"cmd":"resolve","target":"magnet:?..."}   {"cmd":"quit"}
//   out: {"status":{...}}   {"id":1,"ok":true,"name":"..","videos":[..],"subs":[..]}   {"id":1,"ok":false,"error":".."}
import { createInterface } from 'readline';
import * as eng from './torrent.bundle.mjs';

const send = o => { try { process.stdout.write(JSON.stringify(o) + '\n'); } catch {} };
eng.setStatusHandler(s => send({ status: s }));

const quit = async () => { try { await eng.shutdownEngine(); } catch {} process.exit(0); };
const rl = createInterface({ input: process.stdin });
rl.on('line', async line => {
  let m; try { m = JSON.parse(line); } catch { return; }
  if (m.cmd === 'resolve') {
    try { const r = await eng.resolveTorrent(String(m.target)); send({ id: m.id, ok: true, name: r.name, videos: r.videos, subs: r.subs }); }
    catch (e) { send({ id: m.id, ok: false, error: String((e && e.message) || e) }); }
  } else if (m.cmd === 'quit') quit();
});
process.stdin.on('end', quit);
process.on('uncaughtException', e => send({ status: { error: String((e && e.message) || e) } }));
