const {test}=require('node:test'),assert=require('node:assert/strict'), fs=require('node:fs'),vm=require('node:vm');
const text=f=>fs.readFileSync(require('node:path').join(__dirname,f),'utf8');
const html=text('docs/index.html'),script=id=>html.match(new RegExp('<script id="'+id+'">([\\s\\S]*?)</script>'))?.[1];
const full=text('tv.m3u'),phone=text('phone.m3u');
function build(input=full){return vm.runInNewContext(`${script('model')}\nwepaModel(input)`,{input})}
test('Country topics and separate sports shortcuts navigate the same exact media',()=>{
 const m=build(),all=m.list().items,events=all.filter(r=>r.live&&r.genre==='Sports');
 assert(events.length>=31);assert.equal(new Set(all.map(r=>r.url)).size,all.length);
 assert.equal(m.complete(),full);assert.equal(m.phone(),phone);assert.equal(m.load(full).items.length,all.length);
 assert.equal(full.split(' x-wepa-ref=').length-1,events.length);assert(!phone.includes('x-wepa-ref'));
 assert(full.includes('group-title="United States · Sports"'));assert(full.includes('group-title="Dominican Republic · News"'));
 const us=m.countries(all).find(r=>r.code==='US');assert.equal(m.topics(us.items).find(r=>r.label==='Sports').items.length,events.filter(r=>r.country==='US').length);
 assert(events.every(r=>r.part==='03'&&r.tag==='Sports · '+r.label));assert(m.search(events,'NFL').length);
 assert.throws(()=>build(full.replace('United States · Sports','Chile · Sports')));
 assert.throws(()=>build(full.replace('x-wepa-ref="','x-wepa-ref="wrong.')));
 assert.throws(()=>build(full.replace('Dominican Republic · News','India · News')));
 assert.throws(()=>m.load(full.replace(events[0].url,'https://example.org/channel.m3u8')));
});
test('Load order rejects reclassifying a station from GOLF to NBA',()=>{
 const m=build(),changed=full.replace('group-title="Sports · GOLF"','group-title="Sports · NBA"');
 assert.throws(()=>m.load(changed),/WEPA/);
});
test('Load order keeps whole-group and within-group rearrangements',()=>{
 const m=build(),sports=data=>data.sections.find(s=>s.part==='03');
 const {groups,items}=sports(m.list()),block=rows=>rows.map(r=>r.header+'\n'+r.url).join('\n');
 const byGroup=[...groups].reverse().flatMap(g=>g.items);
 const withinGroup=groups.flatMap(g=>[...g.items].reverse());
 for(const order of [byGroup,withinGroup]){
   const reordered=full.replace(block(items),()=>block(order));
   assert.equal(block(sports(m.load(reordered)).items),block(order));
 }
});
test('Only dated movies from 2000 on; no imported order can restore old titles',()=>{
 const m=build(),movies=m.list().items.filter(r=>r.part==='06');
 assert(movies.some(r=>r.format==='feature'&&Number(r.year)>=2020));assert(movies.every(r=>Number(r.year)>=2000));
 assert.throws(()=>build(full.replace(/x-year="[0-9]{4}"/,'x-year="1999"')));
 assert.throws(()=>build(full.replace(/x-year="[0-9]{4}"/,'x-year=""')));
 assert(m.list().items.some(r=>r.part==='07'&&r.stamp<'2000'));assert(!m.list().items.some(r=>r.name.includes('His Girl Friday')));
});
test('Sports directory covers all channels, named teams, real schedules and major sports',()=>{
 const a=JSON.parse(html.match(/id="clubs">(.*?)<\/script>/)[1]);const model=build();
 const hub=vm.runInNewContext(`${script('playbook')}\nsportsBook(a,items)`,{a,items:model.list().items});
 for(const sport of ['Football','Baseball','Basketball','Hockey','Soccer','Golf','Tennis','Motorsports','Combat sports','Cricket','Rugby','Volleyball'])assert(hub.sports.some(r=>r.name===sport),sport);
 const lg=hub.sports.flatMap(s=>s.leagues);assert.deepEqual([...lg].sort(),Object.keys(a).sort());assert(Object.keys(a).length>=20);
 for(const league of ['NFL','MLB','NBA','WNBA','NHL','Chile','Ecuador','NWSL','Colombia'])assert(lg.includes(league));
 const counts=hub.sports.flatMap(s=>s.feeds.map(r=>r.id));assert.equal(new Set(counts).size,counts.length);assert.equal(counts.length,model.list().items.filter(r=>r.live&&r.genre==='Sports').length);
 assert.equal(hub.regional('US').feeds.length,model.list().items.filter(r=>r.genre==='Sports'&&r.country==='US').length);
 assert(hub.regional('DO').links.length>0);assert(hub.regional('CO').leagues.includes('Colombia'));
 for(const sport of hub.sports)for(const l of sport.links){assert.match(l.url,/^https:\/\//);assert(!counts.includes(l.url))}
 assert(hub.find('Commanders').some(t=>t.name==='Washington Commanders'));assert.equal(hub.find('Colo Colo')[0].lg,'Chile');assert.equal(hub.find('Colo Colo')[0].name,'Colo Colo');assert(hub.find('Ecuador').some(t=>t.lg==='Ecuador'));
});
test('Cutoff, runtime and navigation aliases survive validation of the complete catalog',()=>{
 const old=full.replace(/x-year="(20[0-9]{2})"/,(m,y)=>`x-year="${y==='2012'?'2001':'2012'}"`);
 assert.throws(()=>build(old),/WEPA/);
 const short=full.replace(/^#EXTINF:\d+ (.*x-format="feature".*)$/m,'#EXTINF:95 $1');assert.throws(()=>build(short));
 const exported=full.replace(/^#EXTINF:.* x-wepa-ref=.*\n[^\n]+\n/gm,'');assert.throws(()=>build(exported));
 const m=build();assert.equal(m.load(phone).items.length,m.list().items.length);
});
test('Local league sites stay out of all streams; the new high-school station is not a professional feed',()=>{
 const a=JSON.parse(html.match(/id="clubs">(.*?)<\/script>/)[1]);const items=build().list().items;
 const hub=vm.runInNewContext(`${script('playbook')}\nsportsBook(a,items)`,{a,items});
 for(const [cc,url] of [['DO','ligadominicanadefutbol.com'],['CO','dimayor.com.co'],['EC','ligapro.ec'],['CL','laroja.cl'],['US','nba.com/games']]){
   const reg=hub.regional(cc);assert(reg.links.some(t=>t.url.includes(url)),cc);
   for(const item of reg.links){assert(!full.includes(item.url));assert(!phone.includes(item.url))}
 }
 const local=hub.regional('US').feeds.filter(r=>r.id==='AHSAATVNetwork.us@SD');assert.equal(local.length,1);assert.equal(local[0].label,'Mixed events');
});
test('Modern features retain language, release year and in-player credit details',()=>{
 const items=build().list().items,movies=items.filter(t=>t.format==='feature');
 assert(movies.length>=46);assert(movies.some(t=>t.year==='2000'));
 assert.equal(movies.filter(t=>t.lang==='Spanish').length,3);
 for(const m of movies){assert(m.credit);assert(m.origin.startsWith('https://'));assert(m.terms.startsWith('https://'))}
 assert.equal(movies.find(t=>t.id==='film.the-tunnel').terms,'https://creativecommons.org/licenses/by-nc-nd/3.0/');
});
test('A stale store guide cannot reintroduce a known classic or old title year',()=>{
 const m=build(),chart=JSON.parse(text('releases.json')),stub=chart.movies[0];
 const restored={...stub,page:'https://itunes.apple.com/us/movie/ken-russells-the-devils/id6836892243?uo=2'};
 const classic={...stub,name:'Classic (1999)',page:'https://itunes.apple.com/us/movie/classic/id12345'};
 const modern={...stub,name:'Current film (2000)',page:'https://itunes.apple.com/us/movie/current/id12346'};
 const filtered=m.guides({...chart,movies:[restored,classic,modern]});
 assert.deepEqual(Array.from(filtered.movies,x=>x.page),[modern.page]);
 assert(!chart.movies.some(x=>x.page===restored.page));
});
test('A publisher edition that stalled in Chrome stays a link, not a movie or a playlist stream',()=>{
 for(const data of [full,phone])assert(!data.includes('europe_stars_full'));
 assert(!build().list().items.some(r=>r.id==='film.europe-to-the-stars'));
 const help=html.match(/<dialog id="help"[\s\S]*?<\/dialog>/)[0];
 assert(help.includes('href="https://www.eso.org/public/videos/europe_stars_full/"'));
 assert(help.includes('Europe to the Stars (2012)'));
});
