// Run only on a dedicated local Compose project. No existing browser profile is used.
const {chromium} = require('playwright');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const {createHash} = require('node:crypto');
const [phase, dir, scenario='starter'] = process.argv.slice(2);
assert(['starter','SMS-13'].includes(scenario));
assert(['first','restart','recreate','reindex'].includes(phase) && dir);
const app = 'http://127.0.0.1:23000';
const api = 'http://127.0.0.1:28000';
const qdrant = 'http://127.0.0.1:16333';
const file = name => path.join(dir, name);
const hash = x => createHash('sha256').update(JSON.stringify(x)).digest('hex');
async function json(url,payload) {
  const r = await fetch(url,payload ? {method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(payload)} : {});
  assert.equal(r.status,200,url);
  return r.json();
}
async function run() {
  if (phase==='first') fs.mkdirSync(dir,{mode:0o700});
  const proof = {phase,at:new Date().toISOString(),services:await json(api+'/api/v1/services')};
  assert.equal(proof.services.status,'ready');
  const points = (await json(qdrant+'/collections/sms_current/points/scroll',{limit:250,with_payload:true,with_vector:false})).result.points;
  assert.equal(points.length,239);
  proof.passages=points.length;
  proof.passages_sha256=hash(points.sort((a,b)=>a.id.localeCompare(b.id)));
  const browser=await chromium.launch();
  try {
    const page=await browser.newPage({viewport:{width:1440,height:900}});
    page.setDefaultTimeout(12000);
    const errors=[],posts=[];
    page.on('pageerror',e=>errors.push(e.message));
    page.on('request',r=>{ if (r.url()===api+'/api/v1/chat/stream' && r.method()==='POST') posts.push(r.postDataJSON()); });
    const first=phase==='first';
    if(!first) await page.addInitScript(id=>localStorage.setItem('telecom.active',JSON.stringify(id)),fs.readFileSync(file('session'),'utf8'));
    await page.goto(app,{waitUntil:'networkidle'});
    const turn=page.locator('[data-turn]');
    if(first) {
      if(scenario==='SMS-13'){
        const q=require('../data/benchmark_sms_revised_en.json').find(item=>item.id===scenario);
        await page.getByLabel('Your question').fill(q.question);
      } else {
        await page.getByText('Compare two codes',{exact:true}).click();
      }
      await page.getByRole('button',{name:'Send',exact:true}).click();
      await page.locator('[data-phase="generating"]').waitFor({timeout:90000});
      await page.screenshot({path:file('progress.png')});
    }
    await turn.waitFor({timeout:first?190000:12000});
    assert.equal(posts.length,first?1:0);
    const id=first?posts[0].session_id:fs.readFileSync(file('session'),'utf8');
    if(first) fs.writeFileSync(file('session'),id,{flag:'wx',mode:0o600});
    const rows=await json(api+'/api/v1/sessions/'+id+'/history');
    assert.equal(rows.length,1);
    proof.history_sha256=hash(rows);
    const [{request_id,prompt,result}]=rows;
    assert.equal(request_id,await turn.getAttribute('data-turn'));
    if(result.status!=='answered'){
      const {status,abstention_reason,answer,retrieved}=result;
      fs.writeFileSync(file('unanswered.json'),JSON.stringify({prompt,status,abstention_reason,answer,retrieved},null,2)+'\n',{flag:'wx'});
      await page.screenshot({path:file('unanswered.png')});
    }
    assert.equal(result.status,'answered');
    const normal=s=>s.replace(/\[(C\d+)\]/g,'$1').replace(/\s+/g,' ').trim();
    assert.equal(normal(await turn.locator('.prose-answer').innerText()), normal(result.answer));
    assert.deepEqual([...new Set(result.citations.map(c=>c.code))].sort(),['30003','30007']);
    if(first) {
      proof.question=prompt;
      proof.answer=result.answer;
      proof.timing=await page.evaluate(r=>JSON.parse(localStorage.getItem('telecom.timing.'+r)),request_id);
      assert(proof.timing.first>0 && proof.timing.total>=proof.timing.first);
      proof.citations=result.citations.map(({citation_id,code,source,content,section})=>({citation_id,code,source,content,section}));
      await page.screenshot({path:file('comparison.png')});
    } else {
      const saved=JSON.parse(fs.readFileSync(file('first.json')));
      for(const k of ['history_sha256','passages_sha256']) assert.equal(proof[k],saved[k]);
    }
    for(const c of result.citations){
      await turn.getByRole('button',{name:c.citation_id,exact:true}).first().click();
      const s=page.locator('.source-list .selected');
      assert.equal(await s.locator('blockquote').textContent(),c.content);
      assert.equal(await s.locator('a').getAttribute('href'),c.source);
      assert.equal(c.source,'https://www.twilio.com/docs/api/errors/'+c.code);
      assert.equal(points.find(p=>p.id===c.passage_id).payload.content,c.content);
    }
    await page.screenshot({path:file(phase+'.png')});
    proof.verified_citations=result.citations.length;
    proof.chat_requests=posts.length;
    assert.deepEqual(errors,[]);
    fs.writeFileSync(file(phase+'.json'),JSON.stringify(proof,null,2)+'\n',{flag:'wx'});
    console.log(phase, proof.history_sha256, proof.passages_sha256, proof.verified_citations, proof.timing);
  } finally { await browser.close(); }
}
run().catch(e=>{console.error(e);process.exitCode=1;});
