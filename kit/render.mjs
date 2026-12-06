import fs from 'node:fs';
import { createRequire } from 'node:module';
import path from 'node:path';
import { spawn } from 'node:child_process';

const require = createRequire(import.meta.url);
let playwrightPkg;
try {
  playwrightPkg = require('playwright');
} catch {
  const extra = (process.env.NODE_PATH || '')
    .split(path.delimiter)
    .find((p) => p && fs.existsSync(path.join(p, 'playwright')));
  if (!extra) {
    console.error('playwright not found. Run `npm install` in the puppetcomic repository root.');
    process.exit(1);
  }
  playwrightPkg = require(path.join(extra, 'playwright'));
}
const { chromium } = playwrightPkg;

const args = process.argv.slice(2);
if (args.length < 2) {
  console.error('Usage: node kit/render.mjs <workDir> <outPathOrStillsDir> [--stills=2.2,6.2,10.0]');
  process.exit(1);
}

const workDir = path.resolve(args[0]);
const outPath = path.resolve(args[1]);
const stillsArg = args.find((a) => a.startsWith('--stills='))?.slice('--stills='.length);

function findSystemChrome() {
  if (process.env.CHROME && fs.existsSync(process.env.CHROME)) {
    return process.env.CHROME;
  }
  const candidates = [
    'C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe',
    'C:\\Program Files (x86)\\Google\\Chrome\\Application\\chrome.exe',
    '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
    '/usr/bin/google-chrome',
    '/usr/bin/chromium',
    '/usr/bin/chromium-browser',
  ];
  return candidates.find((p) => fs.existsSync(p));
}

const chromeExec = findSystemChrome();
const launchOpts = {
  args: ['--allow-file-access-from-files'],
  ...(chromeExec ? { executablePath: chromeExec } : {}),
};

const browser = await chromium.launch(launchOpts);
const page = await browser.newPage({ viewport: { width: 1080, height: 1920 } });
page.on('pageerror', (e) => console.error('[pageerror]', e.message));

const htmlUrl = 'file:///' + path.join(workDir, 'index.html').replace(/\\/g, '/').replace(/^\/+/, '');
await page.goto(htmlUrl, { waitUntil: 'networkidle' });
await page.evaluate(async () => {
  await document.fonts.ready;
});

const meta = await page.evaluate(() => {
  const root = document.getElementById('root');
  return {
    duration: parseFloat(root?.dataset.duration || '4'),
    fps: parseInt(root?.dataset.fps || '30', 10),
  };
});

const totalFrames = Math.max(1, Math.round(meta.duration * meta.fps));
fs.mkdirSync(path.dirname(outPath), { recursive: true });

if (stillsArg) {
  const times = stillsArg.split(',').map(Number);
  fs.mkdirSync(outPath, { recursive: true });
  for (const t of times) {
    await page.evaluate((sec) => {
      const tl = window.__timelines && window.__timelines.main;
      if (tl) tl.seek(sec, false);
    }, t);
    const shotPath = path.join(outPath, `still_${t.toFixed(2)}s.png`);
    await page.screenshot({ path: shotPath, type: 'png' });
    console.log(`Saved ${shotPath}`);
  }
} else {
  const ff = spawn(
    'ffmpeg',
    [
      '-y',
      '-v',
      'error',
      '-f',
      'image2pipe',
      '-framerate',
      String(meta.fps),
      '-c:v',
      'mjpeg',
      '-i',
      '-',
      '-c:v',
      'libx264',
      '-preset',
      'medium',
      '-crf',
      '17',
      '-pix_fmt',
      'yuv420p',
      outPath,
    ],
    { stdio: ['pipe', 'inherit', 'inherit'] }
  );

  for (let f = 0; f < totalFrames; f++) {
    const t = f / meta.fps;
    await page.evaluate((sec) => {
      const tl = window.__timelines && window.__timelines.main;
      if (tl) tl.seek(sec, false);
    }, t);
    const buf = await page.screenshot({ type: 'jpeg', quality: 92 });
    if (!ff.stdin.write(buf)) {
      await new Promise((r) => ff.stdin.once('drain', r));
    }
    if (f % 60 === 0 || f === totalFrames - 1) {
      console.log(`Rendered ${f + 1}/${totalFrames}`);
    }
  }
  ff.stdin.end();
  const code = await new Promise((r) => ff.on('close', r));
  if (code !== 0) {
    await browser.close();
    process.exit(code);
  }
  console.log(`Wrote ${outPath}`);
}

await browser.close();
