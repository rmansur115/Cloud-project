// Usage:
//   node render.js preview <html> <outDir> t1 t2 ...   -> PNG frames at given times
//   node render.js video <html> <out.mp4> <cover.jpg>    -> full 30fps MP4 + cover image
const { chromium } = require('playwright');
const { spawn } = require('child_process');
const path = require('path');

(async () => {
  const [mode, html, out, ...rest] = process.argv.slice(2);
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1080, height: 1920 }, deviceScaleFactor: 1 });
  const errors = [];
  page.on('pageerror', e => errors.push(e.message));
  await page.goto('file://' + path.resolve(html));
  await page.evaluate(() => document.fonts.ready);

  if (mode === 'preview') {
    for (const ts of rest) {
      await page.evaluate(t => window.renderAt(t), parseFloat(ts));
      await page.screenshot({ path: path.join(out, `f_${ts}.png`) });
    }
  } else {
    const [cover] = rest;
    const FPS = 30;
    const total = await page.evaluate(() => window.TOTAL);
    const N = Math.round(total * FPS);
    const ff = spawn('ffmpeg', ['-y', '-loglevel', 'error',
      '-f', 'image2pipe', '-vcodec', 'mjpeg', '-framerate', String(FPS), '-i', '-',
      '-f', 'lavfi', '-i', 'anullsrc=channel_layout=stereo:sample_rate=44100',
      '-shortest', '-map', '0:v', '-map', '1:a',
      '-c:v', 'libx264', '-preset', 'medium', '-crf', '18', '-pix_fmt', 'yuv420p', '-r', String(FPS),
      '-c:a', 'aac', '-b:a', '128k', '-movflags', '+faststart', out], { stdio: ['pipe', 'inherit', 'inherit'] });
    for (let i = 0; i < N; i++) {
      await page.evaluate(t => window.renderAt(t), i / FPS);
      const buf = await page.screenshot({ type: 'jpeg', quality: 93 });
      if (!ff.stdin.write(buf)) await new Promise(r => ff.stdin.once('drain', r));
    }
    ff.stdin.end();
    const code = await new Promise(r => ff.on('close', r));
    console.log('ffmpeg exit', code, 'frames', N);
    await page.evaluate(t => window.renderAt(t), parseFloat(process.env.COVER_T || '2.4'));
    await page.screenshot({ path: cover, type: 'jpeg', quality: 93 });
  }
  console.log('page errors:', errors.length ? errors : 'none');
  await browser.close();
})();
