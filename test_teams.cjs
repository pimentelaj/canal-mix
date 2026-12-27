'use strict';
// Pure routing tests. All schedule objects below are offline fixtures, not live game claims.
const fs = require('node:fs');
const assert = require('node:assert/strict');
const test = require('node:test');
const vm = require('node:vm');
const path = require('node:path');
const page = fs.readFileSync(path.join(__dirname, 'docs/index.html'), 'utf8');
const source = page.match(/<script id="league-rules">\s*([\s\S]*?)<\/script>/)?.[1];
function rules(){
  assert(source, 'Team selection rules are missing');
  return vm.runInNewContext(`${source}\nleagueRules()`, {Intl, Date, URL});
}
const now = Date.parse('2026-12-27T01:15:00Z');
const side = (homeAway,id,displayName)=>({homeAway,team:{id,displayName,abbreviation:displayName.slice(0,3)}});
const tv = (shortName,region='us',kind='TV')=>({region,type:{shortName:kind},media:{shortName}});
function board(slug='nfl',state='in',name='STATUS_IN_PROGRESS',network='NFL Net'){
  return {leagues:[{slug}],events:[{id:'121',date:'2026-12-27T01:00:00Z',competitions:[{
    id:'121',competitors:[side('home','16','Minnesota Vikings'),side('away','28','Washington Commanders')],
    status:{type:{state,name,completed:state==='post'}},geoBroadcasts:[tv(network),tv('Radio','us','Radio'),tv('International','ca')]
  }]}]};
}
const channels=[{id:'NFLChannel.us@SD',name:'NFL Channel - News & Replays',live:true},
  {id:'CBSSportsHQ.us@SD',name:'CBS Sports HQ',live:true},
  {id:'CBSSportsGolazoNetwork.us@SD',name:'CBS Sports Golazo Network',live:true}];
test('Both teams see the same ET matchup and only US video carriers; NFL Channel is never NFL Network',()=>{
  const r=rules();
  const events=r.board(board(),'football/nfl','20261226',now);
  assert.equal(events.length,1);assert.equal(r.day(now),'20261226');assert.equal(r.day(Date.parse('2026-07-02T03:59:00Z')),'20260701');
  for(const tid of ['16','28']){
    const selected=r.forTeam(events,tid,now)[0];assert.equal(selected.id,'121');assert.equal(selected.state,'in');
    assert.equal(selected.nets.join(','),'NFL Network');assert.equal(r.route(selected,tid,channels,null,now),null);
  }
  assert.equal(r.forTeam(events,'999',now).length,0);
  assert.throws(()=>r.board(board(),'basketball/nba','20261226',now));
  assert.equal(r.board(board(),'football/nfl','20261227',now).length,0);
});

test('Only an exact live US soccer broadcaster can trigger its verified channel; stale, ambiguous and non-live games never tune',()=>{
  const r=rules(), soccer='soccer/ita.1';
  const select=(raw,stamp=now)=>r.board(raw,soccer,'20261226',stamp)[0];
  const sample=()=>board('ita.1','in','STATUS_FIRST_HALF','CBS Sports Golazo Network');
  const choice=(event,team='16',clk=now,v=channels)=>r.route(event,team,v,null,clk);
  const eligible=select(sample());
  assert.equal(choice(eligible)?.id,'CBSSportsGolazoNetwork.us@SD');
  assert.equal(choice(eligible,'28')?.id,'CBSSportsGolazoNetwork.us@SD');
  assert.equal(choice(eligible,'800'),null);
  assert.equal(choice(eligible,'16',now+60000),null);
  assert.equal(choice(eligible,'16',now-1),null);
  assert.equal(choice(eligible,'16',now,channels.slice(0,2)),null);
  for(const name of ['CBS','CBS Sports Network','Paramount+','CBS Sports HQ','CBS Sports Golazo Network Extra','NFL Channel']){
    assert.equal(choice(select(board('ita.1','in','STATUS_FIRST_HALF',name))),null);
  }
  for(const [state,name] of [['pre','STATUS_SCHEDULED'],['post','STATUS_FINAL'],['in','STATUS_DELAYED'],['in','STATUS_SUSPENDED'],['in','STATUS_POSTPONED']]){
    assert.equal(choice(select(board('ita.1',state,name,'CBS Sports Golazo Network'))),null);
  }
  const hidden=sample();hidden.events[0].competitions[0].geoBroadcasts=[tv('CBS Sports Golazo Network','de'),tv('CBS Sports Golazo Network','us','Radio')];
  assert.equal(choice(select(hidden)),null);
  const alt=sample();alt.events[0].competitions[0].timeValid=false;assert.equal(choice(select(alt)),null);
  assert.equal(choice(select(sample(),now-3600000)),null);
  assert.equal(choice(select(board('ita.1','in','STATUS_FIRST_HALF','CBS Sports Golazo Network')),'16',now,[...channels,channels[2]]),null);
});

test('A team schedule supplies future fixtures, never live playback; reject mismatched team IDs',()=>{
  const r=rules();assert.equal(typeof r.upcoming,'function','missing fixtures');
  const schedule={team:{id:'28',abbreviation:'WSH'},events:[]};
  const today=board().events[0],later=board('nfl','pre','STATUS_SCHEDULED').events[0];
  later.date='2026-12-31T01:20Z';later.id=later.competitions[0].id='122';later.competitions[0].broadcasts=[tv('NFL Net')];
  delete later.competitions[0].geoBroadcasts;schedule.events=[later,today];
  const results=r.upcoming(schedule,'football/nfl',{id:'28',abbr:'WSH'},now);
  assert.equal(results.length,1);assert.equal(results[0].id,'122');assert.equal(results[0].nets[0],'NFL Network');
  assert.equal(r.route(results[0],'28',channels,null,now),null);
  assert.throws(()=>r.upcoming(schedule,'football/nfl',{id:'15',abbr:'MIA'},now));
  assert.throws(()=>r.upcoming({events:[]},'football/nfl',{id:'28',abbr:'WSH'},now));
});

test('An authorized local broadcast can only be paired to this exact event and a listed network, never a lookalike',()=>{
  const r=rules();assert.equal(typeof r.options,'function','no personal broadcast matching');
  const e=r.board(board(),'football/nfl','20261226',now)[0];
  const item=(net,u)=>`#EXTM3U\n#EXTINF:-1 tvg-name="${net}",${net}\n${u}\n`;
  const url='https://media.example.org/nfl/feed.m3u8';
  const choices=r.options(item('NFL Network',url),e,channels);assert.equal(choices.length,1);
  const saved=choices[0];assert.equal(r.route(e,'16',channels,saved,now).url,url);
  assert.equal(r.route(e,'28',channels,saved,now).url,url);
  for(const fields of [{sport:'basketball/nba'},{id:'9'},{state:'pre'},{start:e.start-1000},{nets:['NBC']},{checked:null},{away:{id:'9'}}]){
    assert.equal(r.route({...e,...fields},'16',channels,saved,now),null);
  }
  for(const bad of ['NFL Channel','NFL RedZone','ABC','NFL Network Extra','Team news'])assert.equal(r.options(item(bad,url),e,channels).length,0);
  for(const bad of ['not-a-video','http://media.example.org/feed.m3u8','https://127.0.0.1/feed.m3u8','https://demo.local/feed.m3u8',url+'?extra=1','https://local.example.org/../file.m3u8','https://example.org/a.mp4'])assert.equal(r.options(item('NFL Network',bad),e,channels).length,0);
  assert.equal(r.options(item('NFL Network',url),e,[{url,live:true,name:'News'}]).length,0);
  assert.equal(r.options(item('NFL Network',url).replace(',NFL Network',',NFL Channel'),e,channels).length,0);
  assert.equal(r.options(item('NFL Network',url)+'#EXTINF:-1,NFL Network\nhttps://media.example.org/two.m3u8\n',e,channels).length,0);
});

test('Full league roster and clean M3U menu are readable without creating fake games',()=>{
  const rosters=JSON.parse(page.match(/<script type="application\/json" id="clubs">(.*?)<\/script>/)[1]);
  assert.equal(rosters.NFL.teams.length,32);assert.equal(rosters.MLB.teams.length,30);assert.equal(rosters.NBA.teams.length,30);
  for(const {teams,sport} of Object.values(rosters)){
    assert.match(sport,/^(?:football|basketball|baseball|hockey|soccer)\/[a-z0-9.]+$/);
    assert.equal(new Set(teams.map(t=>t.id)).size,teams.length);
    for(const t of teams){
      assert.match(t.id,/^\d+$/);assert.match(t.schedule,/^https:\/\/www\.espn\.com\//);
      if(t.watch)assert.match(t.watch,/^https:\/\/www\.(nfl|nba)\.com\//);
    }
  }
  const input=fs.readFileSync(path.join(__dirname,'tv.m3u'),'utf8');
  const prog=page.match(/<script id="model">([\s\S]*?)<\/script>/)[1];
  const model=vm.runInNewContext(`${prog}\nwepaModel(input)`,{input});
  const catalog=model.list();assert.equal(catalog.items.length,input.split('\n').filter(s=>s.startsWith('#EXTINF:')&&!s.includes(' x-wepa-ref=')).length);
  const group=catalog.sections.find(s=>s.part==='03');assert.equal(group.name,'Sports');
  assert(group.groups.some(g=>g.tag==='Sports · GOLF'&&g.label==='GOLF'));
  assert(group.groups.every(g=>g.tag==='Sports · '+g.label));
  assert.equal(model.load(input).items.length,catalog.items.length);
  assert.throws(()=>model.load(input.replace(catalog.items[0].url, 'https://media.example.org/other.m3u8')));
});

test('Dated schedule is useful offline but cannot be mislabeled or used for automatic playback',()=>{
  const r=rules();assert.equal(typeof r.calendar,'function','No offline schedule available');
  const teams=[{name:'Washington Commanders',abbr:'WSH',id:'28'},{name:'Minnesota Vikings',abbr:'MIN',id:'16'}];
  const data={first:'20261226',last:'20261228',games:{'football/nfl':[{id:'121',away:'28',home:'16',start:'2026-12-27T01:00Z',timed:true,nets:['NFL Net']}]}};
  const games=r.calendar(data,'football/nfl',teams,now);assert.equal(games.length,1);assert.equal(games[0].state,'listing');
  assert.equal(games[0].checked,null);assert.equal(games[0].nets[0],'NFL Network');
  assert.equal(r.route(games[0],'28',channels,null,now),null);
  assert.throws(()=>r.calendar(data,'football/nfl',teams,Date.parse('2026-12-31T01:00Z')));
});

// Country navigation lives in the player; Lit receives real flat groups.
test('Live TV lists home countries, all of their stations, and no movies on demand',()=>{
  const input=fs.readFileSync(path.join(__dirname,'tv.m3u'),'utf8');
  const src=page.match(/<script id="model">([\s\S]*?)<\/script>/)[1];
  const model=vm.runInNewContext(`${src}\nwepaModel(input)`,{input});
  assert.equal(typeof model.countries,'function','No country browser');
  const entries=model.list().items,live=entries.filter(x=>x.live);
  const regions=Array.from(model.countries(entries));
  assert.deepEqual(regions.slice(0,5).map(c=>c.code),['DO','CO','US','CL','EC']);
  assert.equal(regions.length,new Set(live.map(r=>r.country)).size);
  assert.equal(regions.reduce((n,c)=>n+c.items.length,0),live.length);
  const hand=regions.flatMap(c=>Array.from(c.items,v=>v.id));
  assert.equal(new Set(hand).size,live.length);
  for(const country of regions){
    assert(country.items.every(r=>r.live&&r.country===country.code));
    assert(country.items.length);assert(country.name);assert(!/World TV|^\d/.test(country.name));
  }
  assert(regions[0].items.length>=100);assert(regions[1].items.length>=30);
  assert(regions[0].items.some(r=>r.id==='Canal4RD.do@SD'));
  assert(regions[2].items.some(r=>r.id==='30AGolfKingdom.us@SD'));
  for(const q of ['RD','DR','República Dominicana','republica dominicana','Dominican Republic'])assert.equal(model.findCountries(regions,q)[0].code,'DO');
  assert.equal(model.findCountries(regions,'Estados Unidos')[0].code,'US');
  assert.equal(model.findCountries(regions,'no-such-country').length,0);
  assert(model.search(regions[0].items,'antena').some(r=>r.name==='Antena 7'));
  const other=regions.find(t=>t.code==='FR');assert(other);assert(other.items.every(r=>r.country==='FR'));
  assert(model.search(entries,'Dominican Republic').every(r=>r.country==='DO'));
  assert.throws(()=>model.load(input.replace('tvg-country="DO"','tvg-country="CO"')));
});

test('Live TV filters exact codes and keeps station websites out of the player',()=>{
 const input=fs.readFileSync(path.join(__dirname,'tv.m3u'),'utf8');
 const src=page.match(/<script id="model">([\s\S]*?)<\/script>/)[1];
 const model=vm.runInNewContext(`${src}\nwepaModel(input)`,{input});
 const view=model.list(),regions=Array.from(model.countries(view.items,{DO:[['News','https://news.example.org/'],['Not a station','javascript:bad()'],['File','https://news.example.org/app.exe'],['Private','https://server.local/news'],['Stream','https://example.org/watch.m3u8']]}));
 assert.equal(regions[0].sites.length,1);assert.equal(regions[0].sites[0].name,'News');
 assert.equal(model.findCountries(regions,'CO').length,1,'Country code resolves directly, not every name containing those letters');
 assert.equal(model.findCountries(regions,'DR').length,1);
 assert.equal(model.findCountries(regions,'RD').length,1);
 assert.equal(model.findCountries(regions,'domin').at(0).code,'DO');
 assert.equal(model.findCountries(regions,'Colombia').at(0).code,'CO');
 assert(model.findCountries(regions,'spain').some(r=>r.code==='ES'));
 const every=model.countries(view.items,JSON.parse(fs.readFileSync(path.join(__dirname,'websites.json'),'utf8')));
 for(const country of every){
   const hits=model.findCountries(every,country.code.toLowerCase());
   assert.deepEqual(Array.from(hits,hit=>hit.code),[country.code],`Exact country code ${country.code} must win over aliases`);
 }
 assert.equal(model.findCountries(every,'EE UU').at(0).code,'US');
});
