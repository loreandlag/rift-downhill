// The course as the rider sees it: puts the player on the quick line at each metre of S (s:side:seconds before the picture:speed) and takes a picture from the camera of the game.
// P=serra S=60,230:1,560 [UI=1] [STILL=1: sharp, without the blur of the ride] node tools/shot.mjs tools/tour.mjs 1280x720 "http://localhost:5240/?hold=1" -> shots/t_serra_60.jpg ...
export default async ({ eval: ev, shot, until, wait }) => {
  const E = process.env, P = E.P ?? 'serra'; if (!await until('window.G?.ready', 120000)) return;
  await ev(`(async()=>{ G.manual=true; await G.play(${{ serra: 0, canyon: 1, crista: 2 }[P]}); ${E.UI ? '' : "document.getElementById('ui').style.display='none';"} for(let i=0;i<30*4.6;i++){G.step(1/30); if(i%6===5) await new Promise(f=>setTimeout(f));} G.race.auto=true; })()`);
  for (const q of (E.S ?? '60').split(',')) { const [s, side = 0, t = .7, v = 16] = q.split(':').map(Number);
    await ev(`(async()=>{ const r=G.race,b=r.me; r.bikes.forEach((o,i)=>{ if(i) o.put(Math.max(4,${s}-9-i*4), r.lines[i&1].o[Math.max(4,${s}-9-i*4)|0], 12); }); b.put(${s}, r.lines[${side}].o[${s}], ${v}); r.brains[0].side=r.brains[0].mix=${side}; r.brains[0].told=${s}+260; for(let i=0;i<20;i++){ b.o.steer=0; r.tick(1/120); } r.events.length=0; G.eyes.cut(); for(let i=0;i<${Math.round(t * 60)};i++){ G.step(1/60); if(i%5===4) await new Promise(f=>setTimeout(f)); } })()`);
    if (E.STILL) await ev(`(async()=>{ for(let i=0;i<14;i++){ G.step(1e-6); if(i%5===4) await new Promise(f=>setTimeout(f)); } })()`); await wait(150); await shot(`t_${P}_${s}`, 90); }
  console.log('errors', (await ev('G.errors')).map(e => e.slice(0, 300)).join('\n'), 'stats', JSON.stringify(await ev('G.R.stats')));
};
