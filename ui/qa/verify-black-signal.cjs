/* New native mode art, bilingual labels, selector and historical projections. */
const assert=require('assert'),fs=require('fs'),path=require('path');
module.exports=async function verifyBlackSignal(env){
 const {context,gamefaceHtml,nativeBootstrap,installQaArt,checks,errors,example,chooseFilter}=env;
 const p=JSON.parse(JSON.stringify(example)),icon='coui://fort_rush/gui/maps/icons/battleTypes/64x64/fort_rush_battle.extend.png';
 const row=JSON.parse(JSON.stringify(p.history[0]));
 row.battle_id='mode111-qa';row.battle_mode={bonus_type:111,gui_type:103,label:'Señal negra',icon};
 row.gross_credits=20000;row.net_credits=20000;row.expenses={repair:0,ammo:0,consumables:0,other:0};
 row.reserves={personal:0,clan:0};row.rewards=[];
 const summary=Object.assign({},p.summary,{battle_count:1,pending_battles:0,gross_credits:20000,net_credits:20000,
  expenses:row.expenses,total_expenses:0,average_net_credits:20000,reserves:{personal:0,clan:0,known_battles:1,total_battles:1}});
 const platoon=JSON.parse(JSON.stringify(row));platoon.battle_id='mode30-qa';platoon.battle_mode={bonus_type:30,label:'Cazador de acero · Pelotón',icon:'coui://gui/maps/icons/battleTypes/64x64/battle_royale.png'};
 p.account_context='NA:mode111-qa';p.view_mode='details';p.language='es';p.history=[row,platoon];p.summary=summary;
 p.mode_groups=[{key:'mode:111',label:row.battle_mode.label,icon,summary,history:[row],history_total:1,vehicle_groups:[]},
  {key:'mode:30',label:platoon.battle_mode.label,icon:platoon.battle_mode.icon,summary,history:[platoon],history_total:1,vehicle_groups:[]}];
 p.history_archive={ready:true,days:[{key:'2026-11-20T10:00:00Z',label:'20/11/2026',battle_count:1,net_credits:20000,history_total:1,summary,external_credits:0}],selection:null};
 const page=await context.newPage();page.on('pageerror',e=>errors.push(String(e)));
 await page.setViewportSize({width:1100,height:1050});await page.evaluate(installQaArt);await page.evaluate(nativeBootstrap,p);
 await page.evaluate(()=>{window.isDomBuilt=true;window.__nativeReady=true;window.__archiveCalls=[];
  window.model.onSelectHistoryDay=v=>window.__archiveCalls.push(v);
  window.model.onSetLanguage=v=>{const p=JSON.parse(window.model.payload);p.language=v.language;
    p.language_selection={request_id:v.request_id,requested_language:v.language,language:v.language,available:true};
    window.model.payload=JSON.stringify(p);window.__handlers['viewEnv.onDataChanged']();};});
 await page.setContent(gamefaceHtml);await page.addScriptTag({content:fs.readFileSync(path.join(__dirname,'..','ledger.js'),'utf8')});
 await page.waitForFunction(()=>window.__nativeSize.width===1040);
 await chooseFilter(page,'mode:111');
 assert.strictEqual(await page.locator('#lc-mode-label').textContent(),'Señal negra');
 assert.strictEqual(await page.locator('#lc-mode-icon img').getAttribute('data-native-src'),icon);
 await page.locator('#lc-history-toggle').click();await page.locator('#lc-history-list .lc-history-battle').first().click();
 assert.strictEqual(await page.locator('#lc-detail-mode').textContent(),'Modo de juego: Señal negra');
 assert.strictEqual(await page.locator('#lc-gross').textContent(),'+20.000');
 assert.strictEqual(await page.locator('#lc-ammo').textContent(),'0');
 assert.strictEqual(await page.locator('#lc-detail-net').textContent(),'+20.000');
 const original=await page.evaluate(()=>JSON.parse(window.model.payload));
 await page.locator('#lc-language-en').click();
 assert.strictEqual(await page.locator('#lc-mode-label').textContent(),'Black Signal');
 assert.strictEqual(await page.locator('#lc-detail-mode').textContent(),'Game mode: Black Signal');
 assert.strictEqual(await page.locator('#lc-detail-net').textContent(),'+20,000');
 await chooseFilter(page,'mode:30');assert.strictEqual(await page.locator('#lc-mode-label').textContent(),'Steel Hunter · Platoon');
 await page.locator('#lc-language-es').click();assert.strictEqual(await page.locator('#lc-mode-label').textContent(),'Cazador de acero · Pelotón');
 await chooseFilter(page,'mode:111');
 await page.locator('#lc-archive-toggle').click();
 const request=await page.evaluate(()=>window.__archiveCalls.slice(-1)[0]);
 await page.evaluate(v=>{const p=JSON.parse(window.model.payload);p.history_archive.selection=v;window.model.payload=JSON.stringify(p);window.__handlers['viewEnv.onDataChanged']();},
  {day_key:request.day_key,label:'20/11/2026',mode_key:'all',vehicle_key:'all',request_id:String(request.request_id),
   account_context:request.account_context,available:true,summary,history:[row],history_total:1,mode_groups:p.mode_groups,vehicle_groups:[],external_credits:0});
 await page.locator('#lc-archive-battle-list .lc-history-battle').first().click();
 assert((await page.locator('#lc-archive-detail-title').textContent()).includes('Señal negra'));
 assert.strictEqual(await page.locator('#lc-archive-gross').textContent(),'+20.000');
 assert.strictEqual(await page.locator('#lc-archive-net').textContent(),'+20.000');
 await page.locator('#lc-archive-mode-toggle').click();
 assert.strictEqual(await page.locator('[data-archive-mode="mode:111"] img').getAttribute('data-native-src'),icon);
 await page.locator('#lc-archive-mode-toggle').click();
 await page.locator('#lc-language-en').click();
 assert((await page.locator('#lc-archive-detail-title').textContent()).includes('Black Signal'));
 const after=await page.evaluate(()=>JSON.parse(window.model.payload));
 assert.deepStrictEqual(after.summary,original.summary);assert.deepStrictEqual(after.history,original.history);
 assert.deepStrictEqual(after.goal,original.goal);assert.deepStrictEqual(after.balance,original.balance);
 await page.locator('#lc-archive-panel').scrollIntoViewIfNeeded();await page.locator('#lc-window').screenshot({path:path.join(__dirname,'black-signal-history-preview.png')});
 checks.push('Native bonus111/gui103 renders Señal negra/Black Signal and its mounted icon in current filters, battle detail and daily history; bonus30 labels Steel Hunter Platoon; zero native ammo and all totals/goals stay unchanged.');
 await page.close();
};
