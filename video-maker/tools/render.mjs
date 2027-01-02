// render.mjs — frame-exact render of a story with headless Chromium (Playwright) + ffmpeg.
//   node tools/render.mjs <story-dir> video  [--workers=3 --fps=30 --res=1080]     -> <story-dir>/out/picture.mp4
//   node tools/render.mjs <story-dir> stills [t1,t2,...]  [--res=540]              -> <story-dir>/out/stills/*.jpg (default: middle of every shot)
//   node tools/render.mjs <story-dir> sheet  [--res=270]                           -> <story-dir>/out/sheet.jpg (one frame per shot, tiled)
//   node tools/render.mjs <story-dir> plan                                         -> prints the shot list (times, camera, who)
import { chromium } from 'playwright';
import { spawnSync } from 'node:child_process';
import { resolve, join, relative, dirname, isAbsolute } from 'node:path';
import { createHash } from 'node:crypto';
import { mkdirSync, rmSync, writeFileSync, existsSync, readFileSync, renameSync, readdirSync } from 'node:fs';
import { fileURLToPath } from 'node:url';

const SKILL = resolve(dirname(fileURLToPath(import.meta.url)), '..');
const [, , dirArg, mode = 'stills', ...rest] = process.argv;
if (!dirArg) { console.log('node tools/render.mjs <story-dir> video|stills|sheet|plan'); process.exit(1); }
const opt = Object.fromEntries(rest.filter((a) => a.startsWith('--')).map((a) => { const s = a.slice(2), i = s.indexOf('='); return i < 0 ? [s, '1'] : [s.slice(0, i), s.slice(i + 1)]; }));
const pos = rest.filter((a) => !a.startsWith('--'));
const DIR = resolve(dirArg), OUT = join(DIR, 'out'); mkdirSync(OUT, { recursive: true });
const RES = +(opt.res || (mode === 'video' ? 1080 : mode === 'sheet' ? 270 : 540)), W = RES, H = Math.round(RES * 16 / 9);
const page = join(SKILL, 'engine', 'index.html');
const url = 'http://storyline.local/engine/index.html' + `?w=${W}&h=${H}&dir=/story`;
const CAST=resolve(SKILL,'../game-ui/src/cast-glb');
const SHARED=resolve(SKILL,'../game-ui/src/factory-world.glb');
const USE_HQ=Object.values(JSON.parse(readFileSync(join(DIR,'story.json'),'utf8')).places||{}).some(p=>p.kind==='studio_hq');
const ARGS = ['--mute-audio','--enable-gpu-rasterization',...(process.platform==='win32'&&process.env.STORYLINE_SOFTWARE_RENDER!=='1'?[]:['--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist'])];
const t0 = Date.now();

async function open() {
  const b = await chromium.launch({...(process.env.STORYLINE_CHROMIUM ? {executablePath:process.env.STORYLINE_CHROMIUM} : {}), args:[...ARGS,'--no-sandbox','--disable-dev-shm-usage']});
  const p = await b.newPage({ viewport: { width: W, height: H }, deviceScaleFactor: 1 });
  p.on('pageerror', (e) => console.error('[page error]', e.message));
  p.on('console', (m) => { if (['error', 'warning'].includes(m.type())) console.error('[page]', m.text()); });
  await p.route('**/*', async route => {
    if(new URL(route.request().url()).hostname!=='storyline.local'){await route.abort();return;}
    const pathname=decodeURIComponent(new URL(route.request().url()).pathname);
    if(pathname==='/assets/world/factory-world.glb'){
      if(!USE_HQ||!existsSync(SHARED)){await route.fulfill({status:404,body:'shared set missing'});return}
      await route.fulfill({path:SHARED,contentType:'model/gltf-binary'});return
    }
    const [base,name]=pathname.startsWith('/story/')?[DIR,pathname.slice(7)]:pathname.startsWith('/assets/cast/')?[CAST,pathname.slice(13)]:[SKILL,pathname.slice(1)];
    const f=resolve(base,name);
    const rel=relative(base,f);if(!rel||rel==='..'||rel.startsWith('..'+(process.platform==='win32'?'\\':'/'))||isAbsolute(rel)||!existsSync(f)){await route.fulfill({status:404,body:'missing'});return;}
    const ext=f.split('.').pop(),ct={js:'application/javascript',json:'application/json',html:'text/html',glb:'model/gltf-binary',ttf:'font/ttf',wasm:'application/wasm'}[ext]||'application/octet-stream';
    await route.fulfill({path:f,contentType:ct});
  }); await p.goto(url); await p.waitForFunction(() => window.READY || window.FAILED, null, { timeout: 180000 });
  const failed = await p.evaluate(() => window.FAILED); if (failed) { console.error('FAILED:', failed); process.exit(1); }
  return { b, p };
}
const grab = async (p,t,path,q=90) => {const data=await p.evaluate(({t,q})=>{window.seek(t);const cs=document.querySelectorAll('#stage canvas');let c=window.__export;if(!c){c=document.createElement('canvas');c.width=cs[0].width;c.height=cs[0].height;window.__export=c;}const g=c.getContext('2d');g.drawImage(cs[0],0,0);g.drawImage(cs[1],0,0);return c.toDataURL('image/jpeg',q/100).split(',')[1];},{t,q});writeFileSync(path+'.part',Buffer.from(data,'base64')); if(existsSync(path))rmSync(path);renameSync(path+'.part',path);};

const probe = await open(); const DUR = await probe.p.evaluate(() => window.DURATION); const PLAN = await probe.p.evaluate(() => window.PLAN); const CUES = await probe.p.evaluate(() => window.CUES);
writeFileSync(join(OUT, 'plan.json'), JSON.stringify({ duration: DUR, shots: PLAN, cues: CUES }, null, 1));

if (mode === 'plan') { for (const s of PLAN) console.log(`${String(s.i).padStart(3)} L${String(s.line).padEnd(3)} ${s.start.toFixed(2).padStart(6)}-${s.end.toFixed(2).padEnd(6)} ${s.cam.padEnd(7)} ${s.place.padEnd(10)} ${[].concat(s.who).join(',').padEnd(18)} ${s.do || ''} ${s.thing || ''} ${s.sign || ''}`); console.log(`${PLAN.length} shots, ${DUR.toFixed(1)} s, avg ${(DUR / PLAN.length).toFixed(2)} s/shot`); await probe.b.close(); process.exit(0); }

if (mode === 'qa') { // sample every 0.1 s: faces in frame, people in frame, heads not cut, labels on screen
  const res = []; for (let t = 0.05; t < DUR; t += 0.1) { const r = await probe.p.evaluate((t) => window.QA(t), t); if (r.length) res.push({ t: +t.toFixed(2), r }); }
  const groups = new Map(); for (const { t, r } of res) for (const x of r) { const sh = PLAN.find((s) => t >= s.start && t < s.end); const k = `${sh ? sh.i : '?'}|${x.who}|${x.kind.replace(/\(.*\)|\d+%/g, '')}`; const g = groups.get(k) || { shot: sh?.i, line: sh?.line, cam: sh?.cam, who: x.who, kind: x.kind, t0: t, t1: t, n: 0 }; g.t1 = t; g.n++; groups.set(k, g); }
  const list = [...groups.values()].filter((g) => g.n >= 2); writeFileSync(join(OUT, 'qa.json'), JSON.stringify(list, null, 1));
  for (const g of list) console.log(`QA  shot ${String(g.shot).padStart(2)} (L${g.line} ${g.cam}) ${g.t0.toFixed(1)}-${g.t1.toFixed(1)}s  ${g.who}: ${g.kind}`);
  console.log(list.length ? `${list.length} QA problems -> fix story.json (at/pos/frame/cam) and re-run` : 'QA clean'); await probe.b.close(); process.exit(list.length ? 2 : 0); }
if (mode === 'stills' || mode === 'sheet') {
  const times = pos.length ? pos[0].split(',').map(Number) : PLAN.map((s) => +(s.start + Math.min(0.6, (s.end - s.start) * 0.6)).toFixed(2));
  const dir = join(OUT, mode === 'sheet' ? 'sheet-frames' : 'stills'); rmSync(dir, { recursive: true, force: true }); mkdirSync(dir, { recursive: true });
  let i = 0; for (const t of times) await grab(probe.p, t, join(dir, mode==='sheet'?`s_${String(i++).padStart(3,'0')}.jpg`:`s_${String(i++).padStart(3, '0')}_${t.toFixed(2)}.jpg`));
  await probe.b.close();
  if (mode === 'sheet') { const cols = Math.min(8,times.length); const tile=spawnSync('ffmpeg', ['-y', '-loglevel', 'error', '-start_number','0','-framerate','1','-i',join(dir,'s_%03d.jpg'), '-vf', `tile=${cols}x${Math.ceil(times.length / cols)}:padding=4:color=black`, '-frames:v', '1', join(OUT, 'sheet.jpg')], { stdio: 'inherit' }); if(tile.status!==0)process.exit(1);console.log('sheet ->', join(OUT, 'sheet.jpg')); }
  else console.log(`${times.length} stills -> ${dir}`);
  process.exit(0);
}
await probe.b.close();

// video: frames split across workers, one ffmpeg encode
const fps = +(opt.fps || 30), workers = +(opt.workers || 3), N = Math.ceil(DUR * fps), tmp = join(OUT, '.frames');
// A safe resume key covers the adjusted story, provider timing, renderer and cast bytes.
const h=createHash('sha256');h.update(JSON.stringify({W,H,fps,N,PLAN,CUES}));
for(const f of [join(DIR,'story.json'),join(DIR,'voice/words.json'),...readdirSync(join(SKILL,'engine')).filter(x=>x.endsWith('.js')||x.endsWith('.html')).sort().map(x=>join(SKILL,'engine',x)),...readdirSync(CAST).filter(x=>x.endsWith('.glb')).sort().map(x=>join(CAST,x))])h.update(readFileSync(f));
if(USE_HQ)h.update(readFileSync(SHARED));
const key=h.digest('hex'), manifest=join(tmp,'checkpoint.json');
let valid=false;try{valid=JSON.parse(readFileSync(manifest,'utf8')).key===key}catch{}
if(!valid)rmSync(tmp,{recursive:true,force:true});
mkdirSync(tmp,{recursive:true});writeFileSync(manifest,JSON.stringify({key,W,H,fps,N}));
const frame=i=>join(tmp,`f_${String(i).padStart(5,'0')}.jpg`);
function complete(f){try{const b=readFileSync(f);return b.length>128&&b[0]===255&&b[1]===216&&b[b.length-2]===255&&b[b.length-1]===217}catch{return false}}
const kept=new Set();for(let i=0;i<N;i++)if(complete(frame(i)))kept.add(i);
let done=kept.size;console.log(`RESUME ${done} ${N}`);
await Promise.all(Array.from({length:workers},async(_,w)=>{
  if(done===N)return;
  const {b,p}=await open();
  try{for(let i=w;i<N;i+=workers){if(kept.has(i))continue;await grab(p,i/fps,frame(i),93);if(++done%fps===0||done===N)console.log(`FRAME ${done} ${N}`);}}finally{await b.close();}
}));
if(done!==N)throw Error('Incomplete picture frames');
const pic = join(OUT, 'picture.mp4');
const r = spawnSync('ffmpeg', ['-y', '-loglevel', 'error', '-framerate', String(fps), '-i', join(tmp, 'f_%05d.jpg'), '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '17', '-preset', 'medium', '-movflags', '+faststart', pic], { stdio: 'inherit' });
if (r.status !== 0) process.exit(1);
console.log(`\rpicture -> ${pic}: ${N} frames in ${((Date.now() - t0) / 1000).toFixed(0)} s`);
