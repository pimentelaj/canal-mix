// Exercise the same catalog used in the packaged browser, without network access.
const assert=require('node:assert/strict'), {test}=require('node:test'), fs=require('node:fs'), path=require('node:path'), vm=require('node:vm');
const text=name=>fs.readFileSync(path.join(__dirname,name),'utf8');
const html=text('docs/index.html'), input=text('tv.m3u');
function model(){
 const code=html.match(/<script id="model">([\s\S]*?)<\/script>/)[1];
 return vm.runInNewContext(`${code}\nwepaModel(input)`,{input});
}
test('Every country can be explored by topic without losing a channel or manufacturing duplicates',()=>{
 const m=model(),items=m.list().items;let total=0;
 for(const c of m.countries(items)){
   const topics=m.topics(c.items);assert(topics.length);const subset=topics.flatMap(t=>t.items);
   assert.equal(subset.length,c.items.length);assert.deepEqual(new Set(subset),new Set(c.items));
   assert(subset.every(r=>r.live&&r.country===c.code&&r.genre));total+=subset.length;
   if(c.code==='US'){
    assert(topics.some(t=>t.label==='Local news'));assert(topics.some(t=>t.label==='National news'));
    assert(topics.some(t=>t.label==='Sports'));assert(topics.some(t=>t.label==='Weather'));
   }
 }
 assert.equal(total,items.filter(r=>r.live).length);
 const phone=text('phone.m3u');const mobile=m.load(phone);assert.equal(mobile.items.length,items.length);
 assert.deepEqual(Array.from(mobile.items,r=>r.id),Array.from(items,r=>r.id));
 assert.throws(()=>m.load(phone.replace(/Local news · /,'News · ')));
 assert.throws(()=>m.load(input.replace(/tvg-genre="[^"]+"/,'tvg-genre="Unknown"')));
});
test('Each film has a genre; shows are grouped by series and use actual season numbers or program dates',()=>{
 const m=model(),all=m.list().items;
 const films=all.filter(r=>r.part==='06'),tv=all.filter(r=>['07','08'].includes(r.part));
 assert(films.length>=14&&tv.length>=60);assert(films.every(r=>r.genre&&Number(r.year)>=2000&&r.tag==='Movies · '+(r.format==='short'?'Shorts · ':'')+r.genre));
 assert(films.some(r=>r.format==='feature'&&r.seconds>=2400));assert(films.some(r=>r.format==='short'));
 assert(m.topics(films).length>=2);assert(m.topics(tv).length>=3);assert(tv.every(r=>r.show&&r.stamp));
 const series=m.series(tv);assert.equal(series.reduce((n,s)=>n+s.items.length,0),tv.length);
 for(const s of series)assert(s.items.every(r=>r.show===s.label&&!r.live));
 const holmes=series.find(s=>s.label==='Sherlock Holmes (1954)');assert(holmes);assert.equal(holmes.items[0].season,1);assert.equal(holmes.items[0].episode,1);
 assert(holmes.items.every(r=>r.name.includes(`S01E${String(r.episode).padStart(2,'0')}`)));
 const latest=m.recent(tv);assert(latest[0].stamp>=latest.at(-1).stamp);assert(latest.every((r,i)=>!i||latest[i-1].stamp>=r.stamp));
 const tech=tv.filter(r=>r.genre==='Technology');assert(tech.every(r=>!r.season));
 assert(m.search(films,'Animation').some(r=>r.genre==='Animation'));
});
test('Release discovery never introduces player sources; unsafe or future links are not offered',()=>{
 const m=model();const data=JSON.parse(text('releases.json'));
 const result=m.guides(data);assert.equal(result.movies.length,data.movies.length);assert.equal(result.shows.length,data.shows.length);
 for(const key of ['movies','shows']){
   const r=result[key];assert(r.length>=10);assert(r.every(x=>x.page.startsWith('https://')&&!x.url&&x.day<=result.asof));
   for(const page of ['javascript:alert(1)','https://www.tvmaze.com.invalid/episodes/1/demo','https://***@localhost/us/movie/demo/id123','https://example.com/a.m3u8']){
    const bad=JSON.parse(JSON.stringify(data));bad[key][0].page=page;assert.equal(m.guides(bad)[key].length,r.length-1);
   }
   const bad=JSON.parse(JSON.stringify(data));bad[key][0].day='2999-01-01';assert.equal(m.guides(bad)[key].length,r.length-1);
 }
 const us=JSON.parse(JSON.stringify(data));us.shows[0].official='https://127.0.0.1:8765/';assert(!m.guides(us).shows[0].official);
 assert.throws(()=>m.guides({movies:[],shows:{}}));
});

test('US local news can be narrowed by market, independent of the general news search',()=>{
 const m=model(),all=m.list().items,us=m.countries(all).find(c=>c.code==='US');
 const local=us.items.filter(r=>r.genre==='Local news');
 const dc=local.filter(r=>r.region==='District of Columbia');
 assert(dc.some(r=>r.id==='ABC.us@WJLATV')&&dc.some(r=>r.id==='CBS.us@WUSA'));
 assert(local.every(r=>r.region));assert(new Set(local.map(r=>r.region)).size>12);
 assert.equal(m.search(local,'Virginia Richmond').some(r=>r.id==='CBS.us@WTVRTV'),true);
 assert(us.items.some(r=>r.id==='FairfaxCountyGovernmentChannel16.us@SD'&&r.genre==='Government'));
 assert(m.search(all,'Virginia').every(r=>r.region==='Virginia'||/virginia/i.test([r.name,r.label,r.region].join(' '))));
 const one=m.topics(local).flatMap(t=>t.items);assert.equal(one.length,new Set(one.map(r=>r.url)).size);
 const text=m.regional(us);const lines=text.trimEnd().split('\n');assert.equal(lines.shift(),'#EXTM3U');
 const subset=lines.filter(x=>x.startsWith('https://'));assert.equal(subset.length,us.items.length);
 assert.deepEqual(new Set(subset),new Set(us.items.map(r=>r.url)));
 assert.equal(lines.filter(s=>s.includes('group-title="Local news"')).length,local.length);
 assert.equal(lines.filter(s=>s.includes('group-title="Sports"')).length,us.items.filter(r=>r.genre==='Sports').length);
 assert(!text.includes('tvg-type='));assert(text.includes('group-title="National news"'));
});
