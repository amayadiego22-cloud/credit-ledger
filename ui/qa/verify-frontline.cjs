/* Native final Frontline attribution QA. This module is never a game asset. */
const fs=require('fs'),path=require('path'),assert=require('assert');
module.exports=async function qaFrontline(env){
    const {context,gamefaceHtml,nativeBootstrap,installQaArt,checks,errors,example,
        chooseVehicle,vehicleResponse,assertSignColor}=env;
    const source=fs.readFileSync(path.join(__dirname,'..','ledger.js'),'utf8');
    const clone=value=>JSON.parse(JSON.stringify(value));
    const mode={bonus_type:27,label:'Línea del frente',icon:'coui://gui/maps/icons/battleTypes/40x40/epicBattle.png'};
    const data=[['321','XM57',245000,22000,30000,20000,60000,40000],
        ['654','Type 5 Ka-Ri',230000,18500,18000,10000,55000,30000],
        ['987','BZ-176',90000,22500,64500,20000,20000,15900],
        ['123','Rheinmetall Skorpion',158651,10000,23000,10000,41501,20000]];
    const parts=data.map(([id,name,gross,repair,ammo,consumables,personal,clan])=>({
        vehicle_type_id:id,vehicle:{vehicle_type_id:id,name,tier:8,
            icon:'coui://gui/maps/icons/vehicle/usa-A01_T1_Cunningham.png'},gross_credits:gross,
        expenses:{repair,ammo,consumables,other:0},reserves:{personal,clan},
        net_credits:gross-repair-ammo-consumables}));
    function summary(selected){
        const sum={battle_count:1,pending_battles:0,gross_credits:0,net_credits:0,total_expenses:0,
            expenses:{repair:0,ammo:0,consumables:0,other:0},
            reserves:{personal:0,clan:0,known_battles:1,total_battles:1},resources:{}};
        for(const row of selected){sum.gross_credits+=row.gross_credits;sum.net_credits+=row.net_credits;
            for(const field of Object.keys(sum.expenses))sum.expenses[field]+=row.expenses[field];
            for(const field of ['personal','clan'])sum.reserves[field]+=row.reserves[field];}
        sum.total_expenses=sum.gross_credits-sum.net_credits;sum.average_net_credits=sum.net_credits;return sum;
    }
    function battle(selected){const totals=summary(selected);return {battle_id:'frontline-1',
        occurred_at:'2026-11-03T22:16:00Z',time_label:'03/11 17:16',battle_mode:mode,
        vehicles:selected.map(row=>row.vehicle),vehicle_breakdown_available:true,
        vehicle_breakdown:clone(selected),gross_credits:totals.gross_credits,expenses:totals.expenses,
        reserves:{personal:totals.reserves.personal,clan:totals.reserves.clan},net_credits:totals.net_credits,rewards:[]};}
    const groups=parts.map(part=>({key:'vehicle:'+part.vehicle_type_id,label:part.vehicle.name,
        vehicle:part.vehicle,rankable:true,summary:summary([part]),history_total:1}));
    const payload=clone(example);payload.account_context='NA:qa-frontline';payload.language='es';payload.view_mode='details';
    payload.summary=summary(parts);payload.history=[battle(parts)];payload.vehicle_groups=groups;
    payload.vehicle_selection=null;payload.mode_groups=[{key:'mode:27',label:mode.label,icon:mode.icon,
        summary:payload.summary,history:payload.history,history_total:1,vehicle_groups:groups}];
    payload.history_archive={ready:true,selection:null,days:[{key:'2026-11-02T10:00:00Z',label:'02/11/2026',
        battle_count:1,net_credits:payload.summary.net_credits,history_total:1,summary:payload.summary,external_credits:0}]};
    const surface=await context.newPage();surface.on('pageerror',error=>errors.push(String(error)));
    await surface.setViewportSize({width:1100,height:1050});await surface.evaluate(installQaArt);
    await surface.evaluate(nativeBootstrap,clone(payload));
    await surface.evaluate(()=>{window.isDomBuilt=true;window.__nativeReady=true;window.__archiveCalls=[];window.__mutations=[];
        window.model.onSelectHistoryDay=args=>window.__archiveCalls.push(args);
        for(const name of ['onSaveGoal','onResetGoal','onResetHistory','onSaveHistory','onRefresh'])
            window.model[name]=args=>window.__mutations.push([name,args]);
        window.model.onSetLanguage=args=>{const p=JSON.parse(window.model.payload);p.language=args.language;
            p.language_selection={request_id:String(args.request_id),requested_language:args.language,language:args.language,available:true,error:null};
            window.model.payload=JSON.stringify(p);setTimeout(()=>window.__handlers['viewEnv.onDataChanged'](),0);};
    });
    await surface.setContent(gamefaceHtml);await surface.addScriptTag({content:source});
    await surface.waitForFunction(()=>window.__nativeSize.width===1040&&window.__nativeSize.height===976);
    async function update(value){await surface.evaluate(value=>{window.model.payload=JSON.stringify(value);
        window.__handlers['viewEnv.onDataChanged']();},clone(value));}
    async function selectBattle(){await surface.locator('#lc-history-toggle').click();
        await surface.locator('#lc-history-list .lc-history-battle').first().click();}
    async function mainAmounts(){return surface.evaluate(()=>Object.fromEntries(
        ['lc-net-total','lc-gross','lc-detail-net','lc-reserve-personal','lc-reserve-clan','lc-balance','lc-wallet-total']
            .map(id=>[id,document.getElementById(id).textContent])));}
    async function checkCards(container,expected){
        const cards=surface.locator(container+' .lc-tank-finance-card');assert.strictEqual(await cards.count(),expected.length);
        for(const row of expected){const card=surface.locator(container+' [data-vehicle-id="'+row.vehicle_type_id+'"]');
            assert.strictEqual(await card.locator('.lc-tank-name').textContent(),row.vehicle.name);
            assert((await card.locator('.lc-tank-tier').textContent()).includes('VIII'));
            assert.strictEqual(await card.locator('img').getAttribute('data-native-src'),row.vehicle.icon);
            const text=(row.net_credits>0?'+':'')+row.net_credits.toLocaleString('es-CO');
            assert.strictEqual(await card.locator('.lc-tank-result').textContent(),text);
            await assertSignColor(card.locator('.lc-tank-result'),row.net_credits>0?'positive':row.net_credits<0?'negative':'zero');
        }
    }
    await selectBattle();await checkCards('#lc-detail-vehicles',parts);
    assert.strictEqual(await surface.locator('#lc-gross').textContent(),'+723.651');
    assert.strictEqual(await surface.locator('#lc-detail-net').textContent(),'+455.151');
    const before=await mainAmounts(),financeBefore=await surface.evaluate(()=>{const p=JSON.parse(window.model.payload);
        return {summary:p.summary,balance:p.balance,goal:p.goal,wallet:p.wallet,history:p.history};});
    const xm=surface.locator('#lc-detail-vehicles [data-vehicle-id="321"]');
    assert.strictEqual(await xm.locator('.lc-tank-expand').getAttribute('aria-expanded'),'false');
    await xm.locator('.lc-tank-expand').click();
    assert.strictEqual(await xm.locator('.lc-tank-expand').getAttribute('aria-expanded'),'true');
    assert.deepStrictEqual(await xm.locator('.lc-cost-value').allTextContents(),['+245.000','+60.000','+40.000','-22.000','-30.000','-20.000']);
    assert((await xm.locator('.lc-reserve-note').textContent()).includes('ya están incluidas'));
    assert.deepStrictEqual(await mainAmounts(),before);
    await surface.locator('#lc-detail-vehicles').scrollIntoViewIfNeeded();
    await surface.locator('#lc-window').screenshot({path:path.join(__dirname,'frontline-tank-breakdown-preview.png')});
    checks.push('Frontline shows four native vehicle images/tierVIII with exact signed shares including a red BZ-176 loss; expanding XM57 reveals only its own income, included reserves and red expenses while the single battle gross723651/net455151 remain unchanged');

    await surface.locator('#lc-language-en').click();
    assert.strictEqual(await xm.locator('.lc-tank-result').textContent(),'+173,000');
    assert.strictEqual(await xm.locator('.lc-tank-expand').getAttribute('aria-expanded'),'true');
    assert.strictEqual(await xm.locator('.lc-tank-expand').getAttribute('aria-label'),'Hide vehicle breakdown');
    assert.deepStrictEqual(await xm.locator('.lc-cost-name').allTextContents(),['Gross earnings','Personal reserve bonus','Clan reserve bonus','Repairs','Ammunition','Consumables and directives']);
    assert((await xm.locator('.lc-reserve-note').textContent()).includes('already included'));
    assert.strictEqual(await surface.locator('#lc-detail-net').textContent(),'+455,151');
    assert.deepStrictEqual(await surface.evaluate(()=>{const p=JSON.parse(window.model.payload);
        return {summary:p.summary,balance:p.balance,goal:p.goal,wallet:p.wallet,history:p.history};}),financeBefore);
    await surface.locator('#lc-language-es').click();
    checks.push('Spanish/English changes Frontline card labels, accessibility and number separators live, retaining expanded costs and all original financial payloads');

    const three=clone(payload);three.summary=summary(parts.slice(0,3));three.history=[battle(parts.slice(0,3))];
    three.vehicle_groups=groups.slice(0,3);three.mode_groups[0].summary=three.summary;
    three.mode_groups[0].history=three.history;three.mode_groups[0].vehicle_groups=three.vehicle_groups;
    await update(three);await checkCards('#lc-detail-vehicles',parts.slice(0,3));
    assert.strictEqual(await surface.locator('#lc-detail-net').textContent(),'+339.500');
    await update(payload);
    const legacy=clone(payload);delete legacy.history[0].vehicle_breakdown;legacy.history[0].vehicle_breakdown_available=false;
    legacy.mode_groups[0].history=legacy.history;await update(legacy);
    assert.strictEqual(await surface.locator('#lc-detail-vehicles .lc-tank-result').count(),4);
    assert.deepStrictEqual(await surface.locator('#lc-detail-vehicles .lc-tank-result').allTextContents(),Array(4).fill('Sin detalle del juego'));
    assert.strictEqual(await surface.locator('#lc-detail-vehicles .lc-tank-expand').count(),0);
    assert.strictEqual(await surface.locator('#lc-detail-net').textContent(),'+455.151');
    assert((await surface.locator('.lc-vehicle-breakdown-missing').textContent()).includes('no disponible'));
    checks.push('Three-vehicle results render exactly three cards; historical aggregate-only Frontline results show four explicitly unavailable shares with no copied battle total or invented per-tank expense controls');

    await update(payload);await chooseVehicle(surface,'vehicle:987');
    const request=await surface.evaluate(()=>window.__vehicleFilterCalls.slice(-1)[0]);
    const projected=battle([parts[2]]);projected.projection_context='vehicle';
    await vehicleResponse(surface,request,groups[2],[projected]);await selectBattle();
    await checkCards('#lc-detail-vehicles',[parts[2]]);
    assert.strictEqual(await surface.locator('#lc-gross').textContent(),'+90.000');
    assert.strictEqual(await surface.locator('#lc-detail-net').textContent(),'-17.000');
    assert.strictEqual(await surface.locator('#lc-net-total').textContent(),'-17.000');
    assert.strictEqual(await surface.locator('#lc-balance').textContent(),before['lc-balance']);
    assert.strictEqual(await surface.locator('#lc-wallet-total').textContent(),before['lc-wallet-total']);
    await chooseVehicle(surface,'all');
    checks.push('Native Frontline vehicle filter requests the exact selected typeID and displays only BZ-176 share gross90000/net-17000 while real account balance and whole-account wallet stay unchanged');

    await surface.locator('#lc-archive-toggle').click();
    const archiveRequest=await surface.evaluate(()=>window.__archiveCalls.slice(-1)[0]);
    const archiveSelection={day_key:archiveRequest.day_key,label:'02/11/2026',mode_key:'all',vehicle_key:'all',
        request_id:String(archiveRequest.request_id),account_context:archiveRequest.account_context,available:true,
        summary:summary(parts),history:[battle(parts)],history_total:1,mode_groups:payload.mode_groups,
        vehicle_groups:groups,external_credits:0};
    await surface.evaluate(selection=>{const p=JSON.parse(window.model.payload);p.history_archive.selection=selection;
        window.model.payload=JSON.stringify(p);window.__handlers['viewEnv.onDataChanged']();},archiveSelection);
    await surface.locator('#lc-archive-battle-list .lc-history-battle').first().click();
    await checkCards('#lc-archive-vehicles',parts);
    const archiveXm=surface.locator('#lc-archive-vehicles [data-vehicle-id="321"]');
    await archiveXm.locator('.lc-tank-expand').click();
    assert.strictEqual(await archiveXm.locator('.lc-cost-value').first().textContent(),'+245.000');
    assert.strictEqual(await surface.locator('#lc-archive-gross').textContent(),'+723.651');
    assert.strictEqual(await surface.locator('#lc-archive-net').textContent(),'+455.151');
    await surface.locator('#lc-language-en').click();
    assert.strictEqual(await archiveXm.locator('.lc-tank-expand').getAttribute('aria-label'),'Hide vehicle breakdown');
    assert.strictEqual(await surface.locator('#lc-archive-net').textContent(),'+455,151');
    assert.deepStrictEqual(await surface.evaluate(()=>window.__mutations),[]);
    checks.push('Daily archived Frontline battles use the same exact per-tank cards and expandable included-reserve costs, switch language live and keep the day-wide aggregate separate without save/reset/refresh mutations');
    for(const nativeWidth of [760,402]){
        await surface.setViewportSize({width:nativeWidth+48,height:1050});
        await surface.evaluate(width=>{window.viewEnv.getClientSizePx=()=>({width:width+48,height:1050});
            window.dispatchEvent(new Event('resize'));},nativeWidth);
        await surface.waitForFunction(width=>window.__nativeSize.width===width,nativeWidth);
        const geometry=await surface.locator('#lc-archive-vehicles .lc-tank-finance-card').evaluateAll(cards=>cards.map(card=>{
            const bounds=card.getBoundingClientRect(),header=card.querySelector('.lc-tank-card-header');
            return {width:bounds.width,scrollWidth:card.scrollWidth,children:Array.from(header.children).map(node=>{
                const r=node.getBoundingClientRect();return {className:node.className,width:r.width,
                    left:r.left-bounds.left,right:r.right-bounds.left};})};}));
        assert.strictEqual(geometry.length,4);
        for(const card of geometry){assert(card.scrollWidth<=Math.ceil(card.width),'Frontline card must not overflow at '+nativeWidth+': '+JSON.stringify(card));
            for(const child of card.children)assert(child.width>0&&child.left>=-1&&child.right<=card.width+1,
                'Art, name/tier, result and toggle must fit at '+nativeWidth+': '+JSON.stringify(child));}
        assert.strictEqual(await surface.locator('#lc-archive-net').textContent(),'+455,151');
    }
    await surface.locator('#lc-archive-vehicles').scrollIntoViewIfNeeded();
    await surface.locator('#lc-window').screenshot({path:path.join(__dirname,'frontline-narrow-preview.png')});
    checks.push('Actual760px and402px native details surfaces keep all four Frontline art/name/tier/result/expand controls inside each card without horizontal overflow or changing the archived financial total');
    await surface.close();
};
