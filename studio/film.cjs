// Filmt eine Clip-Seite mit Chrome: node film.cjs bilder CLIPORDNER 0,1.2,3   |   node film.cjs film CLIPORDNER AUS.mp4 [von bis]   |   node film.cjs toene CLIPORDNER
const { chromium } = (() => { for (const p of [process.env.PLAYWRIGHT, 'playwright', '/opt/npm-tools/node_modules/playwright']) try { if (p) return require(p); } catch {} throw Error('Playwright fehlt'); })();
const { spawn } = require('child_process'), fs = require('fs'), path = require('path');
const FPS = 60;
(async () => {
  const [art, ordner, x, von, bis] = process.argv.slice(2), dir = path.resolve(ordner), lies = f => JSON.parse(fs.readFileSync(path.join(dir, f), 'utf8'));
  const d = lies('clip.json'); d.stimme = lies('stimme.json'); d.masse = lies('sticker/masse.json'); d.ordner = 'file://' + dir + '/';
  const b = await chromium.launch({ args: ['--allow-file-access-from-files', '--force-color-profile=srgb', '--font-render-hinting=none', '--disable-lcd-text', '--hide-scrollbars'] });
  const p = await b.newPage({ viewport: { width: 1080, height: 1920 } });
  p.on('console', m => console.log('[Seite]', m.text())); p.on('pageerror', e => { console.log('[Fehler]', e.message); process.exitCode = 1; });
  await p.goto('file://' + path.join(__dirname, d.look + '.html')); await p.evaluate(d => window.start(d), d);
  const info = await p.evaluate(() => ({ total: TOTAL, toene: EVENTS, zeiten: ZEITEN })); fs.writeFileSync(path.join(dir, 'toene.json'), JSON.stringify(info, null, 1));
  if (art === 'bilder') {
    fs.mkdirSync(path.join(dir, 'bild'), { recursive: true });
    for (const t of x.split(',').map(Number)) { await p.evaluate(t => renderAt(t), t); await p.screenshot({ path: path.join(dir, 'bild', t.toFixed(2).padStart(5, '0') + '.jpg'), type: 'jpeg', quality: 92 }); }
  } else if (art === 'film') {
    const a = von ? Math.round(+von * FPS) : 0, e = bis ? Math.round(+bis * FPS) : Math.round(info.total * FPS);
    const f = spawn('ffmpeg', ['-y', '-loglevel', 'error', '-f', 'image2pipe', '-framerate', String(FPS), '-c:v', 'mjpeg', '-i', '-', '-vf', 'scale=in_color_matrix=bt601:in_range=pc:out_color_matrix=bt709:out_range=tv,format=yuv420p',
      '-c:v', 'libx264', '-preset', 'medium', '-crf', '17', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-color_range', 'tv', '-r', String(FPS), x], { stdio: ['pipe', 'inherit', 'inherit'] });
    for (let i = a; i < e; i++) { await p.evaluate(t => renderAt(t), i / FPS); const j = await p.screenshot({ type: 'jpeg', quality: 95 }); if (!f.stdin.write(j)) await new Promise(r => f.stdin.once('drain', r)); }
    f.stdin.end(); await new Promise(r => f.on('close', r));
  }
  console.log('Laenge', info.total.toFixed(2), 's'); await b.close();
})();
