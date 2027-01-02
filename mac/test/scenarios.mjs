// What mac/test/run.mjs plays. Positions are those of the 640x480 menus or of the game's picture; units are found by their state, not by position.

const UNIT = {    // src/kknd.h, enum UNIT_ID
    rifleman: 0, sapper: 6, monsterTruck: 31, anacondaTank: 34, tanker: 23, mutantTanker: 24, mobileOutpost: 40, clanhallWagon: 41,
    plasmaTank: 76, sentinelDroid: 77, mech: 78, gort: 74, powerStation: 48, outpost: 58, clanhall: 59, machineShop: 60, beastEnclosure: 62,
};
const PAGE = { main: 0 };

// count units for each of two sides, left and right on the screen
async function armies(g, start, count) {
    const kinds = [0, 34, 4, 30, 14, 36, 16, 38], other = start.units.find(u => u.side && u.enemy)?.side;
    check(other, 'nobody to fight against');
    const left = start.units[0].mapX - start.units[0].x, top = start.units[0].mapY - start.units[0].y;
    for (let i = 0; i < count; ++i) {
        const x = 40 + i % 5 * 44, y = 60 + Math.floor(i / 5) * 48;
        await g.js(`Module._test_spawn(${kinds[i % 8]}, ${start.side}, ${left + x}, ${top + y})`);
        await g.js(`Module._test_spawn(${kinds[i % 8] + (i & 1)}, ${other}, ${left + 580 - x}, ${top + y + 16})`);
    }
    await g.until('armies', s => s.units.length >= start.units.length + count, 20);
    await g.frames(60);
}

// Every kind of gun fires to the right and to the left; the enemy stands in the middle.
async function casings(g, guns) {
    const start = await startKaos(g), other = start.units.find(u => u.side && u.enemy)?.side;
    check(other, 'nobody to fight against');
    const x0 = start.units[0].mapX - start.units[0].x + 230, y0 = start.units[0].mapY - start.units[0].y;
    const put = (unit, side, x, y) => g.js(`Module._test_spawn(${unit}, ${side}, ${x0 + x}, ${y0 + y})`);
    await g.js(`Module._test_look(${x0}, ${y0})`);
    for (const u of start.units) if (u.enemy && u.mapX < x0 + 1000 && u.mapY < y0 + 900) await g.js(`Module._test_kill(${u.id})`);
    await g.frames(120);
    for (const [i, unit] of guns.entries()) {
        const y = 60 + i * 400 / guns.length;
        await put(unit, start.side, 320, y);
        await put(unit, start.side, 520, y);
    }
    await g.js('Module._test_add_cash(20000)');
    if (guns.includes(57)) {    // towers are built first
        await g.js('Module._test_set_speed(800)');
        for (let still = 0, cash = -1, i = 0; still < 4 && i < 40; ++i) {    // they are paid for while they are built, now and then with a pause
            await g.frames(90);
            const now = (await g.state()).cash;
            still = now === cash ? still + 1 : 0;
            cash = now;
        }
        await g.js('Module._test_set_speed(100)');
    }
    for (const y of [80, 190, 300, 390]) await put(UNIT.mobileOutpost, other, 420, y);    // lasts for a while
    await g.frames(90);
    for (let i = 0; i < 24; ++i) {
        await g.frames(7);
        await g.picture(String(i).padStart(2, '0'));
    }
    g.note(`${await g.fps()} fps`);
}

// A picture of the level, and the same with the tiles painted over it: ground that is blocked, buildings, and their edges, where units pass but nothing can be built
async function paintTiles(g, n) {
    const s = await g.state(), tiles = await g.js('UTF8ToString(Module._test_tiles())'), across = s.mapWidth / 32, data = await g.picture(`group${n}`);
    const painted = await g.js(`(async () => { const i = new Image(); i.src = 'data:image/png;base64,${data}'; await i.decode();
        const c = document.createElement('canvas'); c.width = i.width; c.height = i.height; const x = c.getContext('2d'), k = i.width / ${s.width}, t = ${JSON.stringify(tiles)};
        x.drawImage(i, 0, 0);
        for (let n = 0; n < t.length; ++n) { const colour = { B: '255,0,0', o: '255,230,0', '#': '255,0,255' }[t[n]]; if (!colour) continue;
            const a = (n % ${across} * 32 - ${s.viewX}) * k, b = ((n / ${across} | 0) * 32 - ${s.viewY}) * k;
            x.fillStyle = 'rgba(' + colour + ',.28)'; x.strokeStyle = 'rgb(' + colour + ')'; x.fillRect(a, b, 32 * k, 32 * k); x.strokeRect(a, b, 32 * k, 32 * k); }
        return c.toDataURL('image/png').split(',')[1]; })()`);
    g.save(`tiles${n}`, painted);
}

// Finished buildings with the tiles they block painted over them: red blocked, yellow the edge where units pass
async function ranges(g, groups, evolved = false) {
    const start = await startKaos(g, evolved), x0 = start.units[0].mapX - start.units[0].x + 230, y0 = start.units[0].mapY - start.units[0].y;
    await g.js(`Module._test_look(${x0}, ${y0})`);
    for (const u of start.units) if (u.mapX < x0 + 1000 && u.mapY < y0 + 900 && (u.enemy || u.mapX > x0 - 60)) await g.js(`Module._test_kill(${u.id})`);
    await g.frames(240);
    await g.js('Module._test_add_cash(90000)');
    await g.js('Module._test_set_speed(800)');
    for (const [n, kinds] of groups.entries()) {
        const before = new Set((await g.state()).units.map(u => u.id));
        for (const [i, unit] of kinds.entries()) await g.js(`Module._test_spawn(${unit}, ${start.side}, ${(x0 + 80 + i % 3 * 170 >> 5 << 5) + 16}, ${(y0 + (i < 3 ? 110 : 310) >> 5 << 5) + 16})`);
        const mine = async () => (await g.state()).units.filter(u => kinds.includes(u.unit) && !before.has(u.id));
        for (let i = 0, last = -1, cash = -2; i < 40 && (last !== cash || (await mine()).some(u => u.building)); ++i) { await g.frames(60); last = cash; cash = (await g.state()).cash; }
        await paintTiles(g, n);
        if (n === groups.length - 1) break;
        for (const u of await mine()) await g.js(`Module._test_kill(${u.id})`);
        await g.frames(300);
    }
}

// The buildings of one side, below them in the colour of an enemy: made, finished, damaged, in ruins
async function sideBuildings(g, kinds, evolved = false) {
    const start = await startKaos(g, evolved), other = start.units.find(u => u.side && u.enemy)?.side;
    check(other, 'no enemy');
    const x0 = start.units[0].mapX - start.units[0].x + 230, y0 = start.units[0].mapY - start.units[0].y;
    await g.js(`Module._test_look(${x0}, ${y0})`);
    for (const u of start.units) if (u.mapX < x0 + 1000 && u.mapY < y0 + 900 && (u.enemy || u.mapX > x0 - 60)) await g.js(`Module._test_kill(${u.id})`);
    await g.frames(240);
    await g.js('Module._test_add_cash(30000)');
    for (const [i, unit] of kinds.entries()) for (const y of [120, 330]) {
        await g.js(`Module._test_spawn(${unit}, ${start.side}, ${x0 + 80 + i * 150}, ${y0 + y})`);
    }
    const mine = async () => (await g.state()).units.filter(u => kinds.includes(u.unit) && u.x > -50 && u.x < 640 && u.y > 0 && u.y < 480);
    await g.until('all of them', s => s.units.filter(u => kinds.includes(u.unit)).length >= kinds.length * 2);
    await g.js('Module._test_set_speed(400)');
    for (let i = 0; i < 6; ++i) { await g.frames(i ? 60 : 20); await g.picture(`made-${i}`); }
    await g.js('Module._test_set_speed(800)');
    for (let before = 0, cash = -1, i = 0; (before !== cash || (await mine()).some(u => u.building)) && i < 25; ++i) {    // a tower does not say that it is being made, but it costs money
        await g.frames(120);
        before = cash;
        cash = (await g.state()).cash;
    }
    check(!(await mine()).some(u => u.building), 'not finished');
    for (const u of await mine()) if (u.y > 240) await g.js(`Module._test_colour(${u.id}, ${other})`);
    await g.js('Module._test_set_speed(100)');
    for (let i = 0; i < 4; ++i) { await g.frames(9); await g.picture(`finished-${i}`); }
    g.note((await mine()).map(u => `${u.unit} ${u.building ? 'being made' : u.hp}`).join(', '));
    for (const u of await mine()) await g.js(`Module._test_hurt(${u.id}, ${Math.round(u.hp * .7)})`);
    await g.frames(60);
    g.note((await mine()).map(u => `${u.unit} ${u.hp}`).join(', '));
    await g.picture('damaged');
    for (const u of await mine()) await g.js(`Module._test_kill(${u.id})`);
    for (const n of [6, 20, 60]) { await g.frames(n); await g.picture(`gone-${n}`); }
    g.note(`${await g.fps()} fps`);
}

export function check(condition, text) {
    if (!condition) throw new Error(text);
}

const own = (s, unit) => s.units.filter(u => u.side === s.side && u.unit === unit);

const NO_FUTURE = 5;    // row of a map in the list of Kaos Mode, mlti_06.lvl

// The open list of maps shows 8 of them, the wheel moves it by one
async function chooseMap(g, map) {
    await g.mouse('mouseMoved', 450 + ((await g.state()).width - 640) / 2, 169);
    await g.wheel(20);
    const first = Math.max(0, map - 7);
    await g.wheel(-first);
    await g.menu(450, 169 + 16 * (map - first));
}

async function startKaos(g, evolved = false, map = NO_FUTURE, inMenu = false, open = false) {
    if (!inMenu) await g.mainMenu();
    if (!open) {
        await g.menu(320, 409);
        await g.until('Kaos Mode opens', s => s.page !== PAGE.main);
        await g.frames(60);
    }
    if (map !== false) {
        await g.menu(368, 140);    // list of maps
        await g.frames(30);
        await chooseMap(g, map);
        await g.frames(30);
    }
    if (evolved) {
        await g.menu(105, 182);
        await g.frames(30);
    }
    await g.menu(130, 437);
    const s = await g.until('level starts', s => s.screen === 'level' && s.units.length > 10, 120);
    await g.frames(60);
    return s;
}

async function select(g, unit) {
    const u = own(await g.state(), unit)[0];
    check(u, `no unit ${unit}`);
    await g.click(u.x, u.y);
    return u;
}

async function move(g, unit, dx, dy) {
    const before = await select(g, unit);
    await g.click(before.x + dx, before.y + dy);
    // others may stand on the very spot, so more than half the way is enough
    await g.until(`unit ${unit} moves`, s => {
        const u = s.units.find(u => u.id === before.id);
        return u && Math.hypot(u.mapX - before.mapX - dx, u.mapY - before.mapY - dy) < Math.hypot(dx, dy) * .45;
    }).catch(e => {
        throw new Error(`${e.message}; from ${before.x},${before.y} by ${dx},${dy}`);
    });
}

async function deploy(g, vehicle, building) {
    const u = await select(g, vehicle);
    await g.frames(10);
    await g.click(u.x, u.y);
    await g.until('base unfolds', s => own(s, building).some(b => !b.building));
    await g.frames(150);    // the new buttons in the sidebar need a moment
}

// Opens the menu of buildings, takes one and puts it on the ground
async function build(g, row, unit, x, y) {
    const cash = (await g.state()).cash;
    await g.click(-15, 144);
    await g.frames(70);    // the menu slides open
    await g.click(-48, row);
    await g.frames(40);
    await g.mouse('mouseMoved', x, y);
    await g.frames(20);
    await g.click(x, y);
    await g.until('construction starts', s => own(s, unit).some(b => b.building));
    await g.frames(60);
    await g.picture('construction');
    const s = await g.until('building is finished', s => own(s, unit).some(b => !b.building), 120);
    check(s.cash < cash, 'the building cost nothing');
    await g.frames(30);
    await g.picture('finished');
}

// A derrick opens on the oil, a tanker drives between it and the power station: pictures of both stops
async function tanker(g, evolved) {
    const [derrick, truck, station] = evolved ? [22, 24, 49] : [21, 23, 48];
    const start = await startKaos(g, evolved), left = start.units[0].mapX - start.units[0].x, top = start.units[0].mapY - start.units[0].y;
    const oil = evolved ? { x: 507, y: 405 } : { x: 494, y: 422 }, home = evolved ? { x: 250, y: 100 } : { x: 250, y: 400 };
    await g.js(`Module._test_spawn(${station}, ${start.side}, ${left + home.x}, ${top + home.y})`);
    await g.js(`Module._test_spawn(${derrick}, ${start.side}, ${left + oil.x - 90}, ${top + oil.y})`);
    await g.frames(60);
    await select(g, derrick);
    await g.click(oil.x, oil.y);
    await g.until('drill rig', s => !own(s, derrick).length, 40);
    await g.until('power station', s => own(s, station).some(b => !b.building), 40);
    if (!own(await g.state(), truck).length) await g.js(`Module._test_spawn(${truck}, ${start.side}, ${left + 330}, ${top + 440})`);
    const stops = [];
    for (let i = 0, still = 0, last; i < 220 && stops.length < 2; ++i) {
        await g.frames(12);
        const t = own(await g.state(), truck)[0];
        still = last && t && t.x === last.x && t.y === last.y ? still + 1 : 0;
        last = t;
        if (still !== 3) continue;
        const name = Math.hypot(t.x - oil.x, t.y - oil.y) < 90 ? 'rig' : 'station';
        if (stops.includes(name)) continue;
        stops.push(name);
        g.note(`${name}: tanker at ${t.x}, ${t.y}`);
        await g.picture(name);
    }
    await g.picture('end');
    check(stops.length === 2, 'the tanker does not reach both stops');
}

// The first soldier of the menu leaves the new base: a picture every few frames, his legs have to move
async function recruit(g, evolved) {
    await startKaos(g, evolved);
    if (!evolved) await move(g, UNIT.anacondaTank, -180, 60);
    await deploy(g, evolved ? UNIT.clanhallWagon : UNIT.mobileOutpost, evolved ? UNIT.clanhall : UNIT.outpost);
    const known = new Set((await g.state()).units.map(u => u.id));
    await g.click(-15, 80);
    await g.frames(70);
    await g.click(-48, 80);
    const fresh = s => s.units.filter(u => u.side === s.side && !known.has(u.id) && !u.building);
    await g.until('a soldier', s => fresh(s).length, 60);
    for (let i = 0; i < 8; ++i) {
        const u = fresh(await g.state())[0];
        g.note(`${u.x},${u.y}`);
        await g.picture(`${i}`);
        await g.frames(5);
    }
}

// The trainer of the debug page: speed, orders that are ready at once, highest levels and ranks
// The list of the player's buildings has to stay in order when the last building of a kind, and the last one of all, is destroyed
async function rebuild(g, evolved) {
    const start = await startKaos(g, evolved), vehicle = evolved ? UNIT.clanhallWagon : UNIT.mobileOutpost, base = evolved ? UNIT.clanhall : UNIT.outpost;
    const other = evolved ? UNIT.beastEnclosure : UNIT.machineShop, at = (x, y) => `${start.viewX + x}, ${start.viewY + y}`;
    const destroy = async unit => {
        for (const b of own(await g.state(), unit)) await g.js(`Module._test_kill(${b.id})`);
        await g.until(`${unit} is gone`, s => !own(s, unit).length);
        await g.frames(60);
    };
    await deploy(g, vehicle, base);
    await destroy(base);
    await g.js(`Module._test_spawn(${other}, ${start.side}, ${at(130, 400)})`);
    await g.until('another building', s => own(s, other).some(b => !b.building), 60);
    await destroy(other);
    await g.js(`Module._test_spawn(${vehicle}, ${start.side}, ${at(300, 240)})`);
    let last;    // it first drives to the middle of its cell
    await g.until('a new vehicle stands still', s => { const u = own(s, vehicle)[0], still = u && last && u.x === last.x && u.y === last.y; last = u; return still; });
    await g.frames(60);
    await deploy(g, vehicle, base);
    await g.picture('new-base');
    await build(g, evolved ? 176 : 208, evolved ? UNIT.beastEnclosure : UNIT.powerStation, evolved ? 410 : 400, evolved ? 385 : 400);
    await g.picture('building');
}

async function trainer(g, evolved) {
    await g.until('level starts', s => s.screen === 'level' && s.units.length > 10, 120);
    await g.mouse('mouseMoved', 320, 240);    // in the corner it would move the view
    const press = async text => { check(await g.js(`(() => { const b = [...document.querySelectorAll('#debug button')].find(b => b.textContent === '${text}'); b?.click(); return !!b; })()`), `no button ${text}`); await g.frames(10); };
    const keys = async (key, code, times, done) => {
        for (let i = 0; i < times; ++i) { await g.key(key, code); await g.frames(10); }
        check(done(await g.state()), `${key} does not work`);
    };
    await g.frames(60);
    await g.picture('panel');
    await g.js(`document.querySelector('#debug header').click()`);
    const speeds = [];
    for (const name of ['1×', '½×', '2×', '4×', '8×', '1×']) {
        await press(name);
        speeds.push((await g.measure(2)).speed);
    }
    g.note(`${speeds.join(', ')} steps a second at 1, 1/2, 2, 4, 8 and 1`);
    const [one, half, two, four, eight, again] = speeds;
    check(half < one * .6 && two > one * 1.7 && four > one * 3 && eight > four && Math.abs(again - one) < 6, 'the speed is wrong');

    const fog = () => g.js('Module._test_fog()');
    check(await fog() > 1000, 'there is no fog at the start');
    await keys('F6', 117, 1, () => true);
    await g.picture('fog');
    check(await fog() === 0, 'F6 does not remove the fog');
    await keys('F7', 118, 2, s => s.speed === 400);
    await g.picture('key');
    await keys('F7', 118, 2, s => s.speed === 100);
    if (evolved) await keys('F8', 119, 1, s => s.instant); else await press('一键生产');
    const base = evolved ? UNIT.clanhall : UNIT.outpost, [row, unit, x, y] = evolved ? [176, UNIT.beastEnclosure, 410, 385] : [208, UNIT.powerStation, 400, 400];
    if (!evolved) await move(g, UNIT.anacondaTank, -90, 60);
    await deploy(g, evolved ? UNIT.clanhallWagon : UNIT.mobileOutpost, base);
    const cash = (await g.state()).cash;
    await g.click(-15, 144);
    await g.frames(70);
    await g.click(-48, row);
    await g.frames(40);
    await g.mouse('mouseMoved', x, y);
    await g.frames(20);
    for (let i = 0; i < 6 && !own(await g.state(), unit).length; ++i) {    // a scout of the enemy may stand there
        await g.click(x, y);
        await g.frames(60);
    }
    check(own(await g.state(), unit).some(b => !b.building), 'the building is not ready at once');
    const known = new Set((await g.state()).units.map(u => u.id)), fresh = s => s.units.filter(u => u.side === s.side && !known.has(u.id) && u.unit < 20);
    await g.click(-15, 144);    // closes the menu of buildings, which would push the other one to the left
    await g.frames(70);
    await g.click(-15, 80);
    await g.frames(70);
    await g.picture('menu');
    for (let i = 0; i < 3; ++i) await g.click(-48, 80);
    await g.until('three soldiers', s => fresh(s).length >= 3, 5);
    check((await g.state()).cash >= cash - 5, `it cost ${cash - (await g.state()).cash}`);

    const levels = evolved ? { [UNIT.clanhall]: 5, [UNIT.beastEnclosure]: 4 } : { [UNIT.outpost]: 5, [UNIT.powerStation]: 5 };
    const others = s => s.units.filter(u => u.side !== s.side).map(u => u.rank).reduce((a, b) => a + b, 0), before = others(await g.state());
    if (evolved) await keys('F9', 120, 1, s => s.upgrades); else await press('无限升级');
    await g.until('highest levels and ranks', s => Object.entries(levels).every(([u, n]) => own(s, +u).every(b => b.rank === n)) && s.units.filter(u => u.side === s.side && u.unit < 20).every(u => u.rank === 2), 10);
    await g.frames(120);
    const s = await g.state();
    check(own(s, base)[0].rank === 5 && others(s) - before < 3, 'the computer gets upgrades too');
    await g.picture('upgraded');
    await press('8×');
    await g.frames(600);    // all of it together
    await g.picture('fast');
    await press('1×');
    await press('无限升级');
    await g.js(`Module._test_spawn(${UNIT.anacondaTank}, ${s.side}, ${s.viewX + 300}, ${s.viewY + 200})`);
    const tanks = new Set(own(await g.state(), UNIT.anacondaTank).map(u => u.id));
    await g.until('a new tank without a rank', s => own(s, UNIT.anacondaTank).some(u => !tanks.has(u.id) && u.rank === 0), 10);
}

// Pictures of the whole map, width x height original pixels, named by the place of their upper left corner
async function wholeMap(g, map, width, height, campaign = false) {
    if (campaign) await startCampaign(g, map);
    else await startKaos(g, false, map);
    const start = await g.state();
    if (campaign) check(start.level === map, `level ${start.level} started`);
    // soldiers beside the map make the computer players hang, and a wrong size mostly means a wrong level
    check(start.mapWidth === width && start.mapHeight === height, `the map has ${start.mapWidth} x ${start.mapHeight} pixels`);
    for (let y = 80; y < height; y += 150) {
        for (let x = 80; x < width; x += 150) await g.js(`Module._test_spawn(${UNIT.rifleman}, ${start.side}, ${x}, ${y})`);
    }
    await g.frames(90);
    await g.mouse('mouseMoved', 320, 240);
    for (let y = 0; y < height; y += 440) {
        for (let x = 0; x < width; x += 600) {
            const at = [Math.min(x, width - 608), Math.min(y, height - 480)];
            await g.js(`Module._test_look(${at})`);
            await g.frames(6);
            await g.picture(at.join('-'));
        }
    }
    const lowest = await g.fps();
    g.note(`${lowest} fps`);
}

// Survivors level 1, past the briefing
async function startCampaign(g, level = 0) {
    await g.mainMenu();
    await g.menu(320, 257);
    await g.until('New Game opens', s => s.page !== PAGE.main);
    await g.frames(60);
    await g.menu(235, 210);
    await g.until('briefing', s => s.screen === 'other');
    if (level) await g.js(`Module._test_set_level(${level})`);
    for (let i = 0; i < 20 && (await g.state()).screen !== 'level'; ++i) {
        await g.key('Escape', 27).catch(() => {});
        await new Promise(r => setTimeout(r, 1500));
    }
    await g.until('level starts', s => s.screen === 'level' && s.units.length > 5, 120);
    await g.frames(60);
}

async function leaveLevel(g) {
    await g.click(-15, (await g.state()).hd ? 47 : 80);      // the original strip has the oil above it
    await g.until('menu opens', s => s.paused);
    await g.frames(30);
    const s = await g.state();
    const top = (s.height - 480) / 2;
    await g.click(s.width / 2, top + 190);
    await g.frames(30);
    await g.click(s.width / 2 - 32, top + 197);
    await g.until('back in the main menu', s => s.screen === 'menu', 90);
    await g.frames(60);
}

const noMusic = Object.fromEntries(['M', 'S'].flatMap(side => Array.from({ length: 25 }, (_, i) => [`MB_${side}${String(i + 1).padStart(2, '0')}.WAV`, ''])));

// A map of make_map.py: enter, look for rigs without oil, leave
async function newMap(g, map) {
    const s = await startKaos(g, false, map);
    check(s.level === (map < 18 ? 30 + map : 50 + map), `level ${s.level} started`);
    await g.frames(120);
    const rigless = g.log.filter(l => l.includes('has no oil'));
    check(!rigless.length, rigless[0]);
    await g.picture('level');
    await leaveLevel(g);
}

// With a tanker selected every other unit can be selected, and a tanker on its way bobs up and down
async function tankerPointer(g) {
    const start = await startKaos(g), left = start.units[0].mapX - start.units[0].x, top = start.units[0].mapY - start.units[0].y;
    for (const u of start.units) if (u.x > -100 && u.x < 900 && u.y > -100 && u.y < 600) await g.js(`Module._test_kill(${u.id})`);
    await g.frames(300);
    for (const [unit, x, y] of [[UNIT.tanker, 120, 150], [UNIT.mutantTanker, 120, 300], [UNIT.rifleman, 300, 150], [UNIT.anacondaTank, 400, 150]])
        await g.js(`Module._test_spawn(${unit}, ${start.side}, ${left + x}, ${top + y})`);
    await g.frames(120);
    const one = async unit => (await g.state()).units.find(u => u.side === start.side && u.unit === unit && u.x > 0 && u.x < 600 && u.y > 0 && u.y < 440);
    for (const [tanker, other] of [[UNIT.tanker, UNIT.rifleman], [UNIT.mutantTanker, UNIT.anacondaTank], [UNIT.tanker, UNIT.mutantTanker]]) {
        for (const unit of [tanker, other]) {
            const u = await one(unit);
            await g.mouse('mouseMoved', u.x, u.y - 4);
            await g.frames(40);     // not a double click
            await g.picture(`${tanker}-${other}-${unit}`);
            await g.click(u.x, u.y - 4);
            await g.frames(20);
            const names = (await g.state()).units.filter(u => u.selected).map(u => u.unit).join();
            check(names === `${unit}`, `selected is [${names}] instead of ${unit}`);
        }
        await g.frames(40);
    }
    for (const unit of [UNIT.tanker, UNIT.mutantTanker]) {
        const u = await one(unit);
        await g.click(u.x, u.y - 4);
        await g.frames(40);
        await g.click(540, u.y);
        await g.frames(40);
        for (let i = 0; i < 4; ++i) { await g.picture(`drives-${unit}-${i}`); await g.frames(5); }
        check((await one(unit)).x > u.x + 20, 'the tanker does not drive');
        await g.drag(540, 40, []);
    }
}

// Two quick clicks on a unit select all own units of its kind on the screen, two slow ones only that unit
async function doubleClick(g) {
    const start = await startKaos(g), left = start.units[0].mapX - start.units[0].x, top = start.units[0].mapY - start.units[0].y;
    for (const u of start.units) if (u.x > -100 && u.x < 900 && u.y > -100 && u.y < 600) await g.js(`Module._test_kill(${u.id})`);
    await g.frames(300);
    const kinds = [[UNIT.rifleman, 120, 120], [UNIT.rifleman, 220, 120], [UNIT.rifleman, 320, 120], [UNIT.sapper, 120, 200], [UNIT.sapper, 220, 200],
        [UNIT.tanker, 120, 290], [UNIT.tanker, 260, 290], [UNIT.tanker, 400, 290], [UNIT.anacondaTank, 420, 120], [UNIT.anacondaTank, 420, 220], [UNIT.rifleman, 320, -120]];
    for (const [unit, x, y] of kinds) await g.js(`Module._test_spawn(${unit}, ${start.side}, ${left + x}, ${top + y})`);
    await g.frames(120);
    const own = async () => (await g.state()).units.filter(u => u.side === start.side);
    const clicks = async (one, slow) => {
        await g.mouse('mouseMoved', one.x, one.y - 4);
        await g.frames(6);
        const send = (type, buttons) => g.send('Input.dispatchMouseEvent', { type, buttons, button: 'left', clickCount: 1, ...g.at });
        for (const i of [0, 1]) {
            if (i) await new Promise(done => setTimeout(done, slow ? 900 : 60));
            await send('mousePressed', 1);
            await new Promise(done => setTimeout(done, 60));
            await send('mouseReleased', 0);
        }
    };
    const twice = async (name, unit, slow, expected) => {
        await clicks((await own()).find(u => u.unit === unit && u.y > 0), slow);
        await g.frames(20);
        await g.picture(name);
        const names = (await own()).filter(u => u.selected).map(u => u.unit).join();
        check(names === Array(expected).fill(unit).join(), `${name}: selected are [${names}] instead of ${expected} of ${unit}`);
    };
    const nobody = async () => { await g.drag(540, 40, []); check(!(await own()).some(u => u.selected), 'a right click leaves units selected'); };
    for (const [name, unit, slow, expected] of [['slow', UNIT.rifleman, true, 1], ['riflemen', UNIT.rifleman, false, 3], ['tanks', UNIT.anacondaTank, false, 2], ['sappers', UNIT.sapper, false, 2]]) {
        await twice(name, unit, slow, expected);
        await nobody();
    }
    await twice('tankers', UNIT.tanker, false, 3);
    await g.js(`Module._test_kill(${(await own()).find(u => u.unit === UNIT.tanker).id})`);      // the others still obey without a new selection
    await g.frames(60);
    const before = await own();
    await g.click(300, 420);
    await g.frames(90);
    const moved = (await own()).filter(u => { const b = before.find(b => b.id === u.id); return u.unit === UNIT.tanker && Math.hypot(u.mapX - b.mapX, u.mapY - b.mapY) > 20; });
    check(moved.length === 2, `${moved.length} of 2 tankers obey`);
    await nobody();
    // a unit that walks on between the clicks
    await twice('one', UNIT.rifleman, true, 1);
    await g.click(560, 300);
    await nobody();
    await twice('walking', UNIT.rifleman, false, 3);
    await nobody();
    // a crowd walks over the right edge of the screen: whoever shows a health bar obeys, and nobody else
    const s = await g.state(), width = s.width - 32;
    for (let row = 0; row < 8; ++row) for (let i = 0; i < 6; ++i) await g.js(`Module._test_spawn(${UNIT.rifleman}, ${start.side}, ${Math.round(s.viewX) + 60 + i * 36 + row * 5}, ${Math.round(s.viewY) + 60 + row * 40})`);
    await g.frames(30);
    await clicks((await own()).find(u => u.unit === UNIT.rifleman && u.x > 50 && u.x < 400 && u.y > 50 && u.y < 400), false);
    await g.frames(10);
    await g.click(width - 30, 250);
    const post = [Math.round(s.viewX) - 260, Math.round(s.viewY) + 250];
    await g.js(`Module._test_spawn(${UNIT.rifleman}, ${start.side}, ${post})`);     // stands still and is clicked
    await g.js(`Module._test_look(${Math.round(s.viewX) - 330 + s.width / 2}, ${Math.round(s.viewY) + s.height / 2})`);
    await g.frames(5);
    const still = (await own()).filter(u => u.unit === UNIT.rifleman).sort((a, b) => Math.hypot(a.mapX - post[0], a.mapY - post[1]) - Math.hypot(b.mapX - post[0], b.mapY - post[1]))[0];
    let differ = 0, crowd = [];
    for (let round = 0; round < 20; ++round) {
        await clicks(still, false);
        await g.frames(6);
        const all = await own();
        differ += all.filter(u => u.selected !== u.bar).length;
        crowd.push(all.filter(u => u.selected).length);
        await new Promise(done => setTimeout(done, 300));
    }
    check(Math.max(...crowd) - Math.min(...crowd) > 10, `the crowd does not cross the edge: ${crowd}`);
    check(!differ, `${differ} times a unit with a health bar did not obey or the other way round`);
}

// The minimap: its size, a picture with units on it, and a click into each of its quarters, which moves the view there
async function minimap(g, start, map, width, height) {
    const s = await start(g, map), button = s.hd ? 16 : 48;
    await g.js(`Module._test_spawn(${UNIT.outpost}, ${s.side}, ${s.mapWidth / 2}, ${s.mapHeight / 2})`);    // the button needs an outpost of level 2
    await g.frames(60);
    await g.js('Module._test_set_speed(800), Module._test_instant_production(1), Module._test_all_upgrades(1)');
    await g.until('the outpost has level 2', s => s.units.some(u => u.side === s.side && u.unit === UNIT.outpost && u.rank > 1));
    await g.frames(60);
    await g.js('Module._test_set_speed(100), Module._test_instant_production(0), Module._test_all_upgrades(0)');
    await g.click(-15, button);
    await g.frames(30);
    const m = (await g.until('the minimap opens', s => s.minimap.shown)).minimap;
    check(m.width === width && m.height === height, `the minimap has ${m.width} x ${m.height} pixels`);
    await g.picture('fog');
    await g.js(`Module._test_look(0, 0)`);      // takes the fog away
    for (const [fx, fy] of [[0.25, 0.25], [0.75, 0.25], [0.25, 0.75], [0.75, 0.75], [0.5, 0.5]]) {
        await g.click(m.x + 2 + m.width * fx, m.y + 2 + m.height * fy);
        await g.frames(10);
        const v = await g.state(), limit = (at, size) => Math.max(0, Math.min(at, size));
        const x = limit(s.mapWidth * fx - v.width / 2, s.mapWidth - v.width + 32), y = limit(s.mapHeight * fy - v.height / 2, s.mapHeight - v.height);
        check(Math.abs(v.viewX - x) < 70 && Math.abs(v.viewY - y) < 70, `a click at ${fx}, ${fy} shows ${v.viewX}, ${v.viewY} instead of ${x}, ${y}`);
        await g.picture(`at-${fx}-${fy}`);
    }
    // the view follows the mouse while the left button is held down, also beside the minimap, and stays when it is released
    const moves = async () => { const s = await g.state(); return [s.viewX, s.viewY]; }, seen = [], scale = g.width / (await g.state()).width;
    const steps = Array(20).fill([m.width * 0.5 / 20 * scale, m.height * 0.5 / 20 * scale]), watch = async () => { seen.push((await moves()).join()); };
    await g.drag(m.x + 2 + m.width * 0.25, m.y + 2 + m.height * 0.25, steps, true, watch);
    const v = await g.state(), aim = (size, shown, most) => Math.max(0, Math.min(size * 0.75 - shown / 2, most)), at = await moves();
    const x = aim(v.mapWidth, v.width, v.mapWidth - v.width + 32), y = aim(v.mapHeight, v.height, v.mapHeight - v.height);
    check(Math.abs(at[0] - x) < 70 && Math.abs(at[1] - y) < 70, `dragging ended at ${at} instead of ${x}, ${y}`);
    check(new Set(seen).size > 6, `only ${new Set(seen).size} different views while dragging`);
    await g.drag(m.x + 2 + m.width * 0.5, m.y + 2 + m.height * 0.5, Array(10).fill([-m.width * scale / 8, 0]), true);
    check((await g.state()).viewX < 40, 'the view is not at the left edge after dragging beside the minimap');
    const rest = (await moves()).join();
    await g.mouse('mouseMoved', m.x + 2 + m.width * 0.8, m.y + 2 + m.height * 0.8);
    await g.frames(10);
    check((await moves()).join() === rest, 'the view moved without a button');
    // the middle of the white frame stays at the mouse, in slow and in fast movements: no gliding
    const held = (type, buttons) => g.send('Input.dispatchMouseEvent', { type, buttons, button: 'left', clickCount: type === 'mouseMoved' ? 0 : 1, ...g.at });
    await g.mouse('mouseMoved', m.x + 2 + m.width * 0.4, m.y + 2 + m.height * 0.5);
    await held('mousePressed', 1);
    await g.frames(4);
    for (const step of [...Array(16).fill(scale / 2), m.width * scale * 0.2, -m.width * scale * 0.3, m.width * scale * 0.15]) {
        g.at = { x: g.at.x + step, y: g.at.y - step / 2 };
        await held('mouseMoved', 1);
        await g.frames(3);
        const v = await g.state(), f = v.minimap, mouse = [(g.at.x / scale - m.x - 2) / m.width, (g.at.y / scale - m.y - 2) / m.height];
        const limit = (at, most) => Math.max(0, Math.min(at, most)), shown = [v.width - 32, v.height];
        const aim = [v.mapWidth, v.mapHeight].map((size, i) => limit(mouse[i] * size - shown[i] / 2, size - shown[i]));
        const exact = [v.mapWidth / m.width / scale + 2, v.mapHeight / m.height / scale + 2];     // the mouse is known to one pixel of the screen
        check(Math.abs(v.viewX - aim[0]) < exact[0] && Math.abs(v.viewY - aim[1]) < exact[1], `the mouse is at ${mouse}, the view at ${v.viewX}, ${v.viewY} instead of ${aim}`);
        const middle = [f.frameX + f.frameWidth / 2, f.frameY + f.frameHeight / 2], want = [(aim[0] + shown[0] / 2) / v.mapWidth * m.width, (aim[1] + shown[1] / 2) / v.mapHeight * m.height];
        check(Math.abs(middle[0] - want[0]) <= 1.5 && Math.abs(middle[1] - want[1]) <= 1.5, `the middle of the white frame is at ${middle} instead of ${want}`);
    }
    await g.picture('held');
    await held('mouseReleased', 0);
    await g.click(-15, button);
    await g.frames(30);
    check(!(await g.state()).minimap.shown, 'the minimap does not close');
    return m;
}
// The game is won while the button is held down on the minimap. Its script rests from then on, and the messages to it must not use up all there are
async function minimapAtTheEnd(g, m) {
    await g.click(-15, 16);
    await g.until('the minimap opens again', s => s.minimap.shown);
    await g.mouse('mouseMoved', m.x + 30, m.y + 30);
    await g.mouse('mousePressed', m.x + 30, m.y + 30, 1);
    for (const u of (await g.state()).units) if (u.enemy) await g.js(`Module._test_kill(${u.id})`);
    await g.until('the game is won', s => s.paused, 60);
    const before = await g.js('Module._test_free_events()');
    for (let i = 0; i < 3; ++i) await g.frames(100);
    const after = await g.js('Module._test_free_events()');
    if (before < 0 || after < 0) g.note('the level was left before the messages could be counted');
    else check(after > before - 50, `${before - after} messages wait after 300 pictures`);
    await g.mouse('mouseReleased', m.x + 30, m.y + 30);
}
const kaosMap = (g, map) => startKaos(g, false, map), campaignMap = async (g, map) => { await startCampaign(g, map); return g.state(); };

// Soldiers walk from one side of every ruin, wreck and house of a map to the other. The engine follows walls and can get caught in notches, so the outline
// of what is blocked matters. Names those who do not arrive
async function around(g, map, half) {
    const start = await startKaos(g, false, map), tiles = await g.js('UTF8ToString(Module._test_tiles())'), w = start.mapWidth / 32, h = start.mapHeight / 32;
    const at = (x, y) => x < 1 || y < 1 || x >= w - 1 || y >= h - 1 ? '#' : tiles[y * w + x], seen = new Set(), ways = [];
    for (let n = 0; n < tiles.length; ++n) {
        if (tiles[n] !== '#' || seen.has(n)) continue;
        const group = [n];
        seen.add(n);
        for (const q of group) for (const d of [-w - 1, -w, -w + 1, -1, 1, w - 1, w, w + 1]) if (tiles[q + d] === '#' && !seen.has(q + d)) { seen.add(q + d); group.push(q + d); }
        const xs = group.map(q => q % w), ys = group.map(q => q / w | 0), l = Math.min(...xs), r = Math.max(...xs), t = Math.min(...ys), b = Math.max(...ys);
        if (group.length > 400 || b - t > 9) continue;      // water, cliffs
        for (const x of r - l > 5 ? [l + 1, l + r >> 1, r - 1] : [l + r >> 1]) ways.push([x, b + 2, x, t - 2], [x, t - 2, x, b + 2]);
        if (r - l < 13) ways.push([l - 2, t + b + 1 >> 1, r + 2, t + b + 1 >> 1], [r + 2, t + b + 1 >> 1, l - 2, t + b + 1 >> 1]);
    }
    for (const u of start.units) if (u.enemy && !(u.unit >= 48 && u.unit <= 68)) await g.js(`Module._test_kill(${u.id})`);      // nobody is to shoot at them
    const free = (x, y) => [0, 1, -1].every(d => at(x + d, y) === '.' && at(x, y + d) === '.'), walkers = [], known = new Set((await g.state()).units.map(u => u.id));
    for (const [a, b, c, d] of ways.filter(w => free(w[0], w[1]) && free(w[2], w[3])).filter((w, i) => i % 2 === half)) {
        walkers.push({ from: [a * 32 + 16, b * 32 + 16], to: [c * 32 + 16, d * 32 + 16] });
        await g.js(`Module._test_spawn(${UNIT.rifleman}, ${start.side}, ${a * 32 + 16}, ${b * 32 + 16})`);
    }
    await g.frames(90);      // they take a step first
    const mine = (await g.state()).units.filter(u => !known.has(u.id) && u.unit === UNIT.rifleman && u.side === start.side);
    for (const k of walkers) {
        const u = mine.find(u => !u.taken && Math.hypot(u.mapX - k.from[0], u.mapY - k.from[1]) < 60);
        if (!u) continue;
        u.taken = true;
        k.id = u.id;
        k.from = [u.mapX, u.mapY];
        await g.js(`Module._test_look(${(k.from[0] + k.to[0] >> 1) - 290}, ${(k.from[1] + k.to[1] >> 1) - 230})`);
        await g.frames(3);
        const s = await g.state(), now = s.units.find(u => u.id === k.id);
        if (!now) continue;
        await g.mouse('mouseMoved', now.x, now.y);
        await g.frames(1);
        await g.click(now.x, now.y);
        await g.frames(2);
        await g.click(k.to[0] - s.viewX, k.to[1] - s.viewY);
        await g.frames(2);
    }
    await g.frames(600);
    const before = new Map((await g.state()).units.map(u => [u.id, u]));
    await g.frames(120);
    const now = new Map((await g.state()).units.map(u => [u.id, u])), caught = [];
    let gone = 0, unmoved = 0, never = 0;
    for (const k of walkers) {
        if (!k.id) { ++never; k.lost = true; continue; }
        const u = now.get(k.id), v = before.get(k.id);
        if (!u || !v) { ++gone; continue; }
        if (Math.hypot(u.mapX - k.from[0], u.mapY - k.from[1]) < 24) { ++unmoved; continue; }      // the click did not reach the soldier
        if (Math.hypot(u.mapX - k.to[0], u.mapY - k.to[1]) > 70 && Math.hypot(u.mapX - v.mapX, u.mapY - v.mapY) < 20) caught.push(`${k.from} to ${k.to} at ${u.mapX},${u.mapY}`);
    }
    g.note(`${walkers.length} soldiers, ${gone} died, ${never} never there (${walkers.filter(k => k.lost).slice(0, 12).map(k => k.from).join(' ')}), ${unmoved} not ordered, ${caught.length} caught: ${caught.join('; ')}`);
    check(!caught.length, `${caught.length} of ${walkers.length} are caught`);
}

// What the other sides do in the first minute
async function otherSides(g, map) {
    await startKaos(g, false, map);
    // the units of the player can come a moment after those of the others
    const start = await g.until('the own units are there', s => s.units.some(u => u.side === s.side), 60), count = s => Object.entries(s.units.reduce((n, u) => ({ ...n, [u.side]: (n[u.side] ?? 0) + 1 }), {})).map(e => e.join(':')).join(' ');
    g.note(`sides ${count(start)}`);
    for (let i = 0; i < 3; ++i) {
        await new Promise(r => setTimeout(r, 18000));
        const s = await g.state();
        const old = new Map(start.units.map(u => [u.id, u]));
        const moved = s.units.filter(u => u.side !== s.side && old.has(u.id) && Math.hypot(u.mapX - old.get(u.id).mapX, u.mapY - old.get(u.id).mapY) > 100).length;
        const mine = start.units.find(u => u.side === start.side);
        const nearest = Math.min(...s.units.filter(u => u.enemy).map(u => Math.hypot(u.mapX - mine.mapX, u.mapY - mine.mapY)));
        g.note(`${count(s)}, moved ${moved}, nearest enemy ${nearest | 0}`);
    }
    await g.picture('end');
}

// One soldier walks from one place to another, both in pixels of the map; look is the corner of the screen
// block: left, top, right, bottom of something the unit has to go around
async function walk(g, map, from, to, look, unit = UNIT.rifleman, block = null) {
    const start = await startKaos(g, false, map);
    await g.js(`Module._test_spawn(${unit}, ${start.side}, ${from})`);
    await g.js(`Module._test_look(${look})`);
    await g.frames(60);
    const near = s => s.units.filter(u => u.side === s.side && u.unit === unit).sort((a, b) => Math.hypot(a.mapX - from[0], a.mapY - from[1]) - Math.hypot(b.mapX - from[0], b.mapY - from[1]))[0];
    const u = near(await g.state());
    const through = o => check(!block || o.mapX <= block[0] || o.mapX >= block[2] || o.mapY <= block[1] || o.mapY >= block[3], `went through it at ${o.mapX}, ${o.mapY}`);
    for (let i = 0; i < 3; ++i) {      // a click can miss a soldier who still turns or walks
        const now = (await g.state()).units.find(o => o.id === u.id);
        if (Math.hypot(now.mapX - u.mapX, now.mapY - u.mapY) > 20) break;
        await g.click(now.x, now.y);
        await g.frames(10);
        await g.click(to[0] - look[0], to[1] - look[1]);
        for (let k = 0; k < 12; ++k) {
            await g.frames(5);
            if (block) through((await g.state()).units.find(o => o.id === u.id));
        }
    }
    const way = [];
    let beside = false;
    for (let i = 0; i < 110; ++i) {
        const now = (await g.state()).units.find(o => o.id === u.id);
        if (!now) break;
        through(now);
        if (block && !beside && (now.mapX - from[0]) * (to[0] - from[0]) + (now.mapY - from[1]) * (to[1] - from[1]) > Math.hypot(to[0] - from[0], to[1] - from[1]) ** 2 / 2) { beside = true; await g.picture('beside'); }
        way.push(`${now.mapX},${now.mapY}`);
        if (Math.hypot(now.mapX - to[0], now.mapY - to[1]) < 40) break;
        await g.frames(block ? 6 : 20);
    }
    await g.picture('end');
    const [x, y] = way.at(-1).split(',');
    check(Math.hypot(x - to[0], y - to[1]) < 40, `stopped at ${x}, ${y}`);
    g.note(way.filter((p, i) => i % 6 === 0 || i === way.length - 1).join(' '));
}

// Every tanker has to keep driving between rig and power station
async function tankers(g, map) {
    await startKaos(g, false, map);
    const isTanker = u => u.unit === UNIT.tanker || u.unit === UNIT.mutantTanker, seen = new Map();
    let last;
    for (let i = 0; i < 240; ++i) {
        last = (await g.state()).units.filter(isTanker);
        for (const u of last) seen.set(u.id, [...seen.get(u.id) ?? [], u]);
        await g.frames(15);
    }
    check(last.length > 5, `${last.length} tankers are left`);
    const reach = way => Math.hypot(...['mapX', 'mapY'].map(k => Math.max(...way.map(u => u[k])) - Math.min(...way.map(u => u[k]))));
    // the way of the last 25 seconds; new ones wait for their first rig
    const still = last.filter(u => seen.get(u.id).length > 200 && reach(seen.get(u.id).slice(-100)) < 60);
    await g.js(`Module._test_look(${(still[0] ?? last[0]).mapX - 300}, ${(still[0] ?? last[0]).mapY - 240})`);
    await g.frames(10);
    await g.picture('end');
    check(!still.length, `stopped: ${still.map(u => `side ${u.side} at ${u.mapX}, ${u.mapY}`).join('; ')}`);
    g.note(`${last.length} tankers`);
}

// Every button of the Survivors: soldiers, vehicles, buildings, towers, air strike
async function icons(g, colour = false, evolved = false) {
    if (colour) {
        await g.mainMenu();
        await g.menu(320, 409);
        await g.until('Kaos Mode opens', s => s.page !== PAGE.main);
        await g.frames(60);
        await g.menu(210, 140);
        await g.frames(30);
        await g.menu(210, 161 + 16 * 2 + 8);
        await g.frames(30);
    }
    const start = await startKaos(g, evolved, NO_FUTURE, colour, colour), left = start.units[0].mapX - start.units[0].x, top = start.units[0].mapY - start.units[0].y;
    await g.js('Module._test_add_cash(30000)');
    const buildings = evolved ? [59, 61, 66, 62] : [58, 60, 65, 48];
    for (const [i, [x, y]] of [[90, 400], [260, 400], [430, 400], [90, 200]].entries()) await g.js(`Module._test_spawn(${buildings[i]}, ${start.side}, ${left + x}, ${top + y})`);
    await g.js('Module._test_set_speed(800)');
    await g.until('the buildings', s => buildings.every(u => own(s, u).some(b => !b.building)), 60);
    await g.js('Module._test_all_upgrades(1)');
    await g.frames(400);
    await g.js('Module._test_set_speed(100)');
    for (const y of [80, 112, 144, 176, 208]) { await g.click(-15, y); await g.frames(40); }
    await g.mouse('mouseMoved', 200, 60);
    await g.frames(20);
    await g.picture('menus');

    // No gap when one of them is gone, and the others keep their order.
    const closed = async (what, groups) => {
        await g.frames(40);
        const menus = (await g.state()).menus.sort((a, b) => b.x - a.x);
        check([...new Set(menus.map(m => m.group))].join() === groups, `${what}: menus ${menus.map(m => m.group)} instead of ${groups}`);
        check(menus.every((m, i) => !i || menus[i - 1].x - m.x === 32), `${what}: a gap, ${menus.map(m => m.x)}`);
        check(!menus.length || menus[0].x === first, `${what}: the first is at ${menus[0]?.x} instead of ${first}`);
        await g.mouse('mouseMoved', 200, 60);
        await g.frames(20);
        await g.picture(what);
    };
    const first = Math.max(...(await g.state()).menus.map(m => m.x));
    await closed('all', '0,1,2,3,4');
    await g.click(-15, 112);
    await closed('without-vehicles', '0,2,3,4');
    await g.click(-15, 80);
    await closed('without-infantry', '2,3,4');
    await g.click(-15, 112);
    await closed('vehicles-again', '2,3,4,1');
    await g.click(-15, 16);
    await closed('minimap', '2,3,4,1');
    await g.click(-15, 16);
    await closed('no-minimap', '2,3,4,1');
    const factories = evolved ? [61, 62] : [60];      // everything that makes vehicles
    for (const unit of factories) for (const u of own(await g.state(), unit)) await g.js(`Module._test_kill(${u.id})`);
    await g.frames(200);
    await closed('factory-lost', '2,3,4');
}

async function tight(g, evolved = false) {
    const start = await startKaos(g, evolved), left = start.units[0].mapX - start.units[0].x, top = start.units[0].mapY - start.units[0].y;
    for (const u of start.units) if (u.x > 0 && u.x < 700 && u.y > 0 && u.y < 480) await g.js(`Module._test_kill(${u.id})`);
    await g.frames(300);
    const known = new Set((await g.state()).units.map(u => u.id)), kinds = evolved ? [31, 32, 34, 29, 35, 24] : [25, 26, 27, 28, 30, 23];
    for (let i = 0; i < 18; ++i) await g.js(`Module._test_spawn(${kinds[i % 6]}, ${start.side}, ${left + 60 + i % 6 * 80}, ${top + 90 + (i / 6 | 0) * 130})`);
    await g.frames(60);
    await g.click(5, 50);
    const { width, height } = await g.state();
    await g.mouse('mouseMoved', 10, 40);
    await g.mouse('mousePressed', 10, 40, 1);
    await g.mouse('mouseMoved', 540, height - 20, 1);
    await g.mouse('mouseReleased', 540, height - 20);
    await g.frames(20);
    await g.click(...(evolved ? [280, 220] : [160, 290]));     // a spot without a vehicle
    await g.frames(420);
    await g.picture('standing');
    const mine = (await g.state()).units.filter(u => !known.has(u.id) && u.side === start.side);
    const gaps = mine.map(u => Math.min(...mine.filter(o => o !== u).map(o => Math.hypot(o.x - u.x, o.y - u.y))));
    g.note(`${mine.length} units, nearest neighbour ${Math.round(Math.min(...gaps))} to ${Math.round(Math.max(...gaps))} px`);
    g.note(mine.map(u => `${u.unit}:${u.x},${u.y}`).join(' '));
    await g.js('Module._test_set_speed(25)');
    const middle = u => Math.hypot(u.x - 200, u.y - 290);
    for (const u of mine.filter(u => ![26, 27, 31, 35].includes(u.unit) || evolved).sort((a, b) => middle(a) - middle(b)).slice(0, 2)) await g.js(`Module._test_kill(${u.id})`);
    for (let i = 0; i < 30; ++i) { await g.frames(5); await g.picture(`burst${String(i).padStart(2, '0')}`); }
}

// Starting money and colour in Kaos Mode
async function lists(g) {
    await g.mainMenu();
    await g.menu(320, 409);
    await g.until('Kaos Mode opens', s => s.page !== PAGE.main);
    await g.frames(60);
    await g.menu(350, 98);             // money, by the button
    await g.frames(30);
    await g.picture('money');
    await g.menu(480, 119 + 16 * 1 + 8);    // the second row, 4000
    await g.frames(30);
    await g.menu(210, 140);            // colour, by the name
    await g.frames(30);
    await g.picture('colour');
    await g.wheel(-20);
    await g.menu(210, 161 + 16 * 3 + 8);    // the eleventh of 15, brown
    await g.frames(30);
    await g.picture('chosen');
    await g.menu(210, 140);            // open and close without a choice
    await g.frames(30);
    await g.key('Escape', 27);
    await g.frames(30);
    await g.picture('unchanged');
    await startKaos(g, false, false, true, true);
    await g.picture('level');
    const { cash } = await g.state();
    check(cash === 4000, `started with ${cash}`);
}

// a few of one unit on both sides
const duel = (unit, name) => ({
    about: `${name} of two sides: standing, on their way, fighting`, slow: true,
    async run(g) {
        const start = await startKaos(g), other = start.units.find(u => u.side && u.enemy)?.side;
        check(other, 'nobody to fight against');
        const left = start.units[0].mapX - start.units[0].x, top = start.units[0].mapY - start.units[0].y;
        const spawn = (side, x, y) => g.js(`Module._test_spawn(${unit}, ${side}, ${left + x}, ${top + y})`);
        for (let i = 0; i < 3; ++i) await spawn(start.side, 90 + i * 80, 90);
        await g.frames(40);
        await g.picture('standing');
        const u = await select(g, unit);
        await g.click(u.x + 60, u.y + 140);
        for (let i = 0; i < 4; ++i) {
            await g.frames(14);
            await g.picture(`moving-${i}`);
        }
        await g.frames(60);
        const from = own(await g.state(), unit).find(v => v.id === u.id);
        check(from && Math.hypot(from.mapX - u.mapX, from.mapY - u.mapY) > 40, 'the unit did not move');
        for (let i = 0; i < 3; ++i) await spawn(other, 360, 70 + i * 90);
        for (let i = 0; i < 8; ++i) {
            await g.frames(11);
            await g.picture(`fight-${i}`);
        }
        const s = await g.state(), hurt = s.units.filter(v => v.unit === unit);
        check(hurt.length < 6 || hurt.some(v => v.hp < u.hp), 'nobody was hit');
        g.note(`${hurt.map(v => v.hp).join(' ')}; ${await g.fps()} fps`);
    },
});

async function dying(g, kinds = [2, 4, 12, 1]) {       // flamer, SWAT, technician, berserker
    const start = await startKaos(g), other = start.units.find(u => u.side && u.enemy)?.side;
    const left = start.units[0].mapX - start.units[0].x, top = start.units[0].mapY - start.units[0].y;
    const known = new Set(start.units.map(u => u.id));
    for (let i = 0; i < 24; ++i)
        await g.js(`Module._test_spawn(${kinds[i % kinds.length]}, ${i < 12 ? start.side : other}, ${left + 60 + i % 8 * 70}, ${top + 70 + (i >> 3) * 90})`);
    // the feet below the lower edge of the picture, the rest in it
    for (let i = 0; i < 6; ++i) await g.js(`Module._test_spawn(${kinds[i % Math.max(3, kinds.length - 1)]}, ${start.side}, ${left + 60 + i * 60}, ${top + start.height + 6})`);
    await g.frames(20);
    const mine = (await g.state()).units.filter(u => !known.has(u.id) && kinds.includes(u.unit));
    check(mine.length >= 20, `only ${mine.length} soldiers`);
    // each walks another way for a moment, so that they do not all look in one direction
    for (const [i, u] of mine.filter(u => u.side === start.side).entries()) {
        await g.click(u.x, u.y);
        await g.click(u.x + Math.round(60 * Math.sin(i * Math.PI / 4)), u.y - Math.round(60 * Math.cos(i * Math.PI / 4)));
    }
    await g.frames(12);
    await g.js('Module._test_set_speed(25)');
    await g.picture('before');
    await g.js(`${JSON.stringify(mine.map(u => u.id))}.forEach(id => Module._test_kill(id))`);
    for (let i = 0; i < 40; ++i) { await g.frames(2); await g.picture(`fall${String(i).padStart(2, '0')}`); }
    await g.js('Module._test_set_speed(100)');
    await g.frames(90);
    await g.picture('after');
    const rest = (await g.state()).units.filter(u => mine.some(m => m.id === u.id));
    check(!rest.length, `${rest.length} of the dead are still there`);
}

// Soldiers of these kinds standing, walking and firing at the same soldiers of another colour
async function soldiers(g, kinds) {
    const start = await startKaos(g), other = start.units.find(u => u.side && u.enemy)?.side;
    const left = start.units[0].mapX - start.units[0].x, top = start.units[0].mapY - start.units[0].y;
    const put = (unit, side, x, y) => g.js(`Module._test_spawn(${unit}, ${side}, ${left + x}, ${top + y})`);
    const n = kinds.length, step = 480 / n;
    for (let i = 0; i < 2 * n; ++i) await put(kinds[i % n], start.side, 60 + i % n * step, 70 + (i / n | 0) * 90);
    await g.frames(60);
    await g.picture('standing');
    const row = (await g.state()).units.filter(u => u.side === start.side && kinds.includes(u.unit)).slice(-2 * n);
    for (const [i, u] of row.entries()) {
        await g.click(u.x, u.y);
        await g.click(u.x + Math.round(90 * Math.sin(i * Math.PI / 4)), u.y - Math.round(90 * Math.cos(i * Math.PI / 4)));
    }
    for (let i = 0; i < 4; ++i) { await g.frames(9); await g.picture(`walking${i}`); }
    for (let i = 0; i < n; ++i) await put(kinds[i], other, 60 + i * step, 330);      // the same soldiers of another colour as targets
    for (const x of [140, 380]) await put(35, other, x, 250);
    await g.js('Module._test_set_speed(25)');
    for (let i = 0; i < 40; ++i) { await g.frames(3); await g.picture(`firing${String(i).padStart(2, '0')}`); }
}

// These vehicles or beasts standing, on their way, firing at the same ones of another colour
async function machines(g, kinds, evolved = false) {
    const start = await startKaos(g, evolved), other = start.units.find(u => u.side && u.enemy)?.side;
    const n = kinds.length;
    const left = start.units[0].mapX - start.units[0].x, top = start.units[0].mapY - start.units[0].y;
    const put = (unit, side, x, y) => g.js(`Module._test_spawn(${unit}, ${side}, ${left + x}, ${top + y})`);
    if (evolved) for (const u of start.units) if (u.side === start.side && u.y < 440) await g.js(`Module._test_kill(${u.id})`);    // they stand in the way
    if (evolved) await g.frames(120);
    const known = new Set(start.units.map(u => u.id));
    for (let i = 0; i < n; ++i) await put(kinds[i], start.side, 60 + i % 6 * 90, 70 + (i / 6 | 0) * 90);
    await g.frames(60);
    await g.picture('standing');
    const row = (await g.state()).units.filter(u => !known.has(u.id) && u.side === start.side && kinds.includes(u.unit)).slice(0, n)
        .sort((a, b) => [23, 24].includes(a.unit) - [23, 24].includes(b.unit));    // the base may have built something as well
    check(row.length >= n, `only ${row.length} vehicles`);
    const targets = [[30, 200], [100, 30], [240, 100], [330, 110], [440, 60], [560, 190], [30, 440], [240, 330], [110, 270], [330, 420], [560, 420]];    // free places
    const moved = s => s.units.filter(u => row.some(v => v.id === u.id && Math.hypot(u.mapX - v.mapX, u.mapY - v.mapY) > 20));
    let now = await g.state();
    for (let round = 0; round < 3 && moved(now).length < 6; ++round) {    // a click can hit another vehicle that passes
        for (const [i, u] of row.entries()) {
            const at = now.units.find(v => v.id === u.id);
            if (!at || moved(now).includes(at)) continue;
            await g.click(at.x, at.y);
            await g.frames(4);
            await g.click(...targets[i]);
            await g.frames(4);
        }
        for (let i = 0; i < 6; ++i) { await g.frames(16); if (!round) await g.picture(`moving${i}`); }
        now = await g.state();
    }
    const count = moved(now).length;
    check(count >= 6, `only ${count} vehicles moved`);
    for (let i = 0; i < n; ++i) await put(kinds[i], other, 60 + i % 6 * 90, 280 + (i / 6 | 0) * 80);      // the same of another colour as targets
    await g.js('Module._test_set_speed(25)');
    for (let i = 0; i < 24; ++i) { await g.frames(4); await g.picture(`firing${String(i).padStart(2, '0')}`); }
    await g.js('Module._test_set_speed(100)');
    g.note(`${count} moved, ${await g.fps()} fps`);
}

async function wrecks(g) {
    const start = await startKaos(g);
    const left = start.units[0].mapX - start.units[0].x, top = start.units[0].mapY - start.units[0].y;
    const known = new Set(start.units.map(u => u.id));
    for (const u of start.units) if (u.side === start.side && u.unit < 46) await g.js(`Module._test_kill(${u.id})`);
    await g.frames(150);
    const kinds = [52, 53, 54, 55, 56, 57, 32, 34, 35, 39, 36, 31];
    for (const [i, kind] of kinds.entries()) await g.js(`Module._test_spawn(${kind}, ${start.side}, ${left + 90 + i % 4 * 130}, ${top + 110 + Math.floor(i / 4) * 130})`);
    await g.frames(200);
    const units = (await g.state()).units.filter(u => !known.has(u.id));
    g.note(units.map(u => u.unit).join(' '));
    await g.js('Module._test_set_speed(50)');
    for (const u of units) await g.js(`Module._test_kill(${u.id})`);
    for (let i = 0; i < 24; ++i) { await g.picture(String(i).padStart(2, '0')); await g.frames(4); }
    await g.js('Module._test_set_speed(100)');
    check(!(await g.state()).units.some(u => units.some(v => v.id === u.id)), 'a destroyed unit is still there');
    g.note(`${await g.fps()} fps`);
}

export default {
    menus: {
        about: 'main menu and its pages look like the reference pictures',
        async run(g) {
            await g.mainMenu();
            check((await g.state()).hd, 'HD art is off');
            await g.compare('main-menu');
            await g.menu(320, 257);
            await g.until('New Game opens', s => s.page !== PAGE.main);
            await g.frames(60);
            await g.compare('new-game');
        },
    },
    wide: {
        about: 'main menu in a 16:9 window', width: 1600, height: 900,
        async run(g) {
            await g.mainMenu();
            const s = await g.state();
            check(s.width === 854 || s.width === 852, `the picture is ${s.width} pixels wide`);
            await g.compare('main-menu-wide');
        },
    },
    resolution: {
        about: 'a resolution of 1920x1080 in config.txt: the menus fill a 1600x900 window, a level shows more of the map', width: 1600, height: 900,
        config: 'vga_resolution_width=1920\nvga_resolution_height=1080\n',
        async run(g) {
            await g.mainMenu();
            await g.compare('main-menu-wide');
            await startKaos(g, false, NO_FUTURE, true);
            const s = await g.state();
            check(s.width === 1920 && s.height === 1080, `the level is ${s.width} x ${s.height}`);
            await g.picture('level');
            await leaveLevel(g);
            await g.compare('main-menu-wide');
        },
    },
    resolution54: {
        about: 'a resolution of 1280x1024 in config.txt: the menus fill a 1280x1024 window, a level shows more of the map', width: 1280, height: 1024,
        config: 'vga_resolution_width=1280\nvga_resolution_height=1024\n',
        async run(g) {
            await g.mainMenu();
            await g.picture('menu');
            await startKaos(g, false, NO_FUTURE, true);
            const s = await g.state();
            check(s.width === 1280 && s.height === 1024, `the level is ${s.width} x ${s.height}`);
            await g.picture('level');
            await leaveLevel(g);
            await g.picture('menu-again');
        },
    },
    survivors: {
        about: 'Kaos Mode on No Future: move a tank, outpost, power station, menu, back to the main menu',
        async run(g) {
            await startKaos(g);
            const detail = await g.detail();
            g.note(`detail ${detail} %`);
            check(detail > 30, 'the level is not drawn in HD');
            await move(g, UNIT.anacondaTank, -180, 60);
            await deploy(g, UNIT.mobileOutpost, UNIT.outpost);
            await build(g, 208, UNIT.powerStation, 400, 340);
            g.note(`${await g.fps()} fps`);

            const tank = await select(g, UNIT.anacondaTank);    // something has to move, or a broken pause would not show
            await g.click(tank.x + 330, tank.y - 30);
            await g.until('tank drives', s => s.units.find(u => u.id === tank.id)?.mapX > tank.mapX + 8);
            await g.click(-15, 47);
            const before = await g.until('menu opens', s => s.paused);
            await g.frames(60);
            const after = await g.state();
            check(JSON.stringify(before.units) === JSON.stringify(after.units), 'units move while the menu is open');
            await g.picture('menu');
            await g.click(326, 190 - 27);    // back to the game
            await g.until('menu closes', s => !s.paused);
            await g.until('tank drives on', s => {
                const now = s.units.find(u => u.id === tank.id), then = before.units.find(u => u.id === tank.id);
                return now && Math.hypot(now.mapX - then.mapX, now.mapY - then.mapY) > 20;
            });
            await g.frames(30);
            await leaveLevel(g);
            await g.compare('main-menu');
        },
    },
    evolved: {
        about: 'the same for the Evolved: monster truck, clan hall, beast enclosure',
        async run(g) {
            await startKaos(g, true);
            await move(g, UNIT.monsterTruck, -120, -150);
            await deploy(g, UNIT.clanhallWagon, UNIT.clanhall);
            await build(g, 176, UNIT.beastEnclosure, 410, 385);
            g.note(`${await g.fps()} fps`);
        },
    },
    campaign: {
        about: 'Survivors level 1: start, move a soldier, leave',
        async run(g) {
            await startCampaign(g);
            await g.picture('start');
            check((await g.state()).level === 0, 'another level started');
            // the map packs are large: at the start only their headers are fetched, and no pack stays in the in-memory file system
            const [maps, kept] = await g.js(`(() => {
                const sizes = performance.getEntriesByType('resource').filter(e => e.name.endsWith('.hdm')).map(e => e.encodedBodySize);
                const find = d => Module.FS.readdir(d).filter(n => n[0] !== '.').flatMap(n => {
                    const p = d + (d === '/' ? '' : '/') + n;
                    return ['/dev', '/proc'].includes(p) ? [] : Module.FS.isDir(Module.FS.stat(p).mode) ? find(p) : p.endsWith('.hdm') ? [p] : []; });
                return [sizes, find('/')]; })()`);
            const whole = maps.filter(s => s > 1000);
            g.note(`${maps.length - whole.length} headers and ${whole.length} whole maps, ${Math.round(whole.reduce((a, b) => a + b, 0) / 1e6)} MB`);
            check(maps.length > 50 && whole.length < 25, `${whole.length} of ${maps.length} maps were fetched as a whole`);
            check(!kept.length, `maps stay in memory: ${kept.join(', ')}`);
            await move(g, UNIT.rifleman, 60, 40);
            g.note(`${await g.fps()} fps`);
        },
    },
    original: {
        about: 'without HD/: main menu and a level in the original look', withoutHd: true,
        async run(g) {
            await g.mainMenu();
            await g.compare('main-menu-original');
            await startKaos(g);
            const detail = await g.detail();
            g.note(`detail ${detail} %`);
            check(detail < 15, 'something is still drawn in HD');
            await move(g, UNIT.anacondaTank, -180, 60);
        },
    },
    crowd: {
        about: 'how long a step of the game takes with 20 to 200 more units on the screen', slow: true,
        async run(g) {
            await startKaos(g);
            g.note(await g.js(`(() => { const c = document.createElement('canvas').getContext('webgl'), e = c.getExtension('WEBGL_debug_renderer_info'); return c.getParameter(e.UNMASKED_RENDERER_WEBGL); })()`));
            const parts = ['scripts', 'moves', 'animation', 'turrets', 'input', 'map', 'draw', 'sprites', 'effects', 'ground', 'upload', 'pump'];
            g.table = ['speed: steps of the game in a second. ms for each step; draw, sprites, effects, ground and upload for each picture. draw contains the others; pump is waiting', '',
                `units order   fps speed ${parts.map(p => p.padStart(9)).join(' ')}     drawn`];
            // half soldiers, half vehicles, in the free places between those of the start
            const kinds = [0, 34, 4, 30, 14, 36, 16, 38];
            const places = [];
            for (let y = 48; y < 470; y += 32) for (let x = 24; x < 590; x += 32) places.push([x, y]);
            const start = await g.state(), left = start.units[0].mapX - start.units[0].x, top = start.units[0].mapY - start.units[0].y;
            const free = places.filter(([x, y]) => start.units.every(u => Math.hypot(u.x - x, u.y - y) > 45) && x + y > 150);    // the corner stays empty for the mouse
            for (let i = free.length - 1, seed = 7; i > 0; --i) {    // always the same order
                seed = seed * 1103515245 + 12345 & 0x7fffffff;
                const j = seed % (i + 1);
                [free[i], free[j]] = [free[j], free[i]];
            }
            let placed = 0;
            const row = async (count, order) => {
                const m = await g.measure(2);
                g.table.push(`${String(count).padStart(5)} ${order} ${m.fps.toFixed(1).padStart(5)} ${m.speed.toFixed(1).padStart(5)} `
                    + `${parts.map(p => m[p].toFixed(2).padStart(9)).join(' ')} ${String(m.drawn).padStart(9)}`);
            };
            await row(0, 'stand');
            for (const count of [20, 50, 100, 200]) {
                for (; placed < count; ++placed) {
                    const [x, y] = free[placed % free.length];
                    await g.js(`Module._test_spawn(${kinds[placed % kinds.length]}, ${start.side}, ${left + x + (placed >= free.length ? 12 : 0)}, ${top + y})`);
                }
                await g.until(`${count} units`, s => s.units.filter(u => u.side === s.side).length >= count, 20);
                await g.frames(120);    // their pictures are loaded
                await row(count, 'stand');
                await g.picture(`${count}`);
                await g.mouse('mouseMoved', 12, 12);
                await g.mouse('mousePressed', 12, 12, 1);
                await g.mouse('mouseMoved', 300, 300, 1);
                await g.mouse('mouseMoved', 600, 470, 1);
                await g.mouse('mouseReleased', 600, 470);
                const before = await g.state();
                await g.click(count % 40 ? 60 : 540, count % 40 ? 420 : 60);
                await g.frames(20);
                await row(count, 'move ');
                const after = await g.state();
                const moved = after.units.filter(u => { const b = before.units.find(b => b.id === u.id); return b && Math.hypot(b.mapX - u.mapX, b.mapY - u.mapY) > 5; }).length;
                g.table.push(`       ${moved} units moved, ${after.units.filter(u => u.x > 0 && u.y > 0 && u.x < 608 && u.y < 480).length} on the screen`);
            }
            await g.picture('moving');
        },
    },
    fullscreen: {
        about: 'the first click changes to full screen, Escape and a click leave and return',
        query: '',
        async run(g) {
            await g.mainMenu();
            const full = () => g.js('!!document.fullscreenElement');
            const wait = async (wanted, what) => {
                for (let i = 0; i < 50 && await full() !== wanted; ++i) await g.frames(6);
                check(await full() === wanted, what);
            };
            check(!await full(), 'full screen before a click');
            await g.send('Page.bringToFront');
            await g.click(5, 5);
            await wait(true, 'no full screen after a click');
            await g.frames(60);
            await g.picture('full');
            await g.js('document.exitFullscreen()');    // what Escape does in a browser
            await wait(false, 'full screen does not end');
            await g.send('Page.bringToFront');    // the pages of other scenarios may have taken its place
            await g.click(5, 5);
            await wait(true, 'no full screen after the second click');
        },
    },
    oldmap: {
        about: 'HD units of two sides on a map that still has its original art',
        async run(g) {
            const start = await startKaos(g, false, false);
            await armies(g, start, 8);
            await g.picture('armies');
            check(await g.detail() > 0, 'the units are not drawn in HD');
        },
    },
    seams: {
        about: 'no black lines around moving units on a map with its original art, full HD window', width: 1920, height: 1080, slow: true,
        async run(g) {
            const start = await startKaos(g, false, false);
            await armies(g, start, 12);
            await g.mouse('mouseMoved', 830, 300);    // the pointer has a black outline
            const lines = [];
            for (let i = 0; i < 8; ++i) {
                await g.frames(7);
                lines.push(await g.blackLines(`${i}`));
            }
            g.note(`black lines: ${lines.join(' ')}`);
            check(lines.every(n => !n), 'black lines in the picture');
        },
    },
    buildings: {
        about: 'buildings while they are made and finished, to look at the pictures', slow: true,
        async run(g) {
            const start = await startKaos(g), left = start.units[0].mapX - start.units[0].x, top = start.units[0].mapY - start.units[0].y;
            const kinds = [58, 59, 60, 61, 68];    // outpost, clan hall, machine shop, blacksmith, hut. A tech bunker has to belong to the map
            for (let i = 0; i < kinds.length; ++i) {
                await g.js(`Module._test_spawn(${kinds[i]}, ${start.side}, ${left + 100 + i % 3 * 190}, ${top + 110 + Math.floor(i / 3) * 220})`);
            }
            for (let i = 1; i <= 7; ++i) {
                await g.frames(i < 3 ? 60 : 180);
                await g.picture(`${i}`);
            }
            g.note((await g.state()).units.filter(u => kinds.includes(u.unit)).map(u => `${u.unit}${u.building ? ' (being made)' : ''}`).join(', '));
        },
    },
    tanker: {
        about: 'a tanker at the drill rig and at the power station', slow: true,
        run: g => tanker(g, false),
    },
    mutetanker: {
        about: 'the same for the Evolved', slow: true,
        run: g => tanker(g, true),
    },
    recruit: {
        about: 'soldiers leave the outpost', slow: true,
        run: g => recruit(g, false),
    },
    muterecruit: {
        about: 'the same for the Evolved', slow: true,
        run: g => recruit(g, true),
    },
    sidecar: {
        about: 'Evolved bikes with sidecar of two sides: standing, on their way, fighting', slow: true,
        async run(g) {
            const bike = 29, start = await startKaos(g, true), other = start.units.find(u => u.side && u.enemy)?.side;
            const left = start.units[0].mapX - start.units[0].x, top = start.units[0].mapY - start.units[0].y;
            const spawn = (side, x, y) => g.js(`Module._test_spawn(${bike}, ${side}, ${left + x}, ${top + y})`);
            for (let i = 0; i < 3; ++i) await spawn(start.side, 90 + i * 60, 90);
            await g.frames(40);
            await g.picture('standing');
            const u = await select(g, bike);
            await g.click(u.x - 90, u.y + 100);
            for (let i = 0; i < 4; ++i) {
                await g.frames(14);
                await g.picture(`moving-${i}`);
            }
            await g.frames(80);
            for (let i = 0; i < 3; ++i) await spawn(other, 200, 60 + i * 50);
            for (let i = 0; i < 3; ++i) {
                await g.frames(25);
                await g.picture(`fight-${i}`);
            }
            g.note(own(await g.state(), bike).map(u => `${u.x},${u.y}`).join(' ') + `; ${await g.fps()} fps`);
        },
    },
    plasmatank: duel(UNIT.plasmaTank, 'Plasma Tanks'),
    sentineldroid: duel(UNIT.sentinelDroid, 'Sentinel Droids'),
    mech: duel(UNIT.mech, 'Mechs'),
    gort: duel(UNIT.gort, 'GORTs'),
    flamethrower: {
        about: 'how long an ATV Flamethrower needs for a tower, compared with other vehicles', slow: true,
        async run(g) {
            const start = await startKaos(g), other = start.units.find(u => u.side && u.enemy)?.side;
            const left = start.units[0].mapX - start.units[0].x, top = start.units[0].mapY - start.units[0].y;
            for (const [i, unit] of [32, 30, 34].entries()) {    // ATV Flamethrower, ATV, Anaconda tank
                const known = new Set((await g.state()).units.map(u => u.id));
                await g.js(`Module._test_spawn(57, ${other}, ${left + 470}, ${top + 90})`);
                await g.frames(20);
                await g.js(`Module._test_spawn(${unit}, ${start.side}, ${left + 420}, ${top + 90})`);
                const log = [];
                let last;
                for (let f = 0; f < 200; ++f) {
                    await g.frames(3);
                    const s = await g.state(), t = s.units.find(u => !known.has(u.id) && u.unit === 57);
                    if (last !== undefined && t?.hp !== last) log.push(`${f * 3}:${t?.hp ?? 'gone'}`);
                    last = t?.hp;
                    if (!t && f > 20) break;
                    if (f === 30) await g.picture(`${unit}`);
                }
                g.note(`unit ${unit}: ${log.join(' ')}`);
            }
        },
    },
    forceattack: {
        about: 'Alt and a click: flames and shells hurt the own unit they are ordered to attack, and no other own unit in between', slow: true,
        async run(g) {
            const start = await startKaos(g), left = start.units[0].mapX - start.units[0].x, top = start.units[0].mapY - start.units[0].y;
            for (const unit of [32, 2, UNIT.anacondaTank]) {     // ATV Flamethrower, flamer, tank
                const known = new Set((await g.state()).units.map(u => u.id));
                const put = async (kind, x, y) => { await g.js(`Module._test_spawn(${kind}, ${start.side}, ${left + x}, ${top + y})`); await g.frames(10); };
                await put(unit, 240, 400);
                await put(UNIT.rifleman, 290, 400);
                await put(UNIT.tanker, 340, 400);
                await g.frames(40);
                const now = async () => (await g.state()).units.filter(u => !known.has(u.id));
                const [attacker, between, target] = await now();
                check(target?.unit === UNIT.tanker, `unit ${unit}: the units are not there`);
                await g.drag(540, 40, []);
                await g.click(attacker.x, attacker.y);
                await g.frames(5);
                const alt = type => g.send('Input.dispatchKeyEvent', { type, key: 'Alt', code: 'AltLeft', windowsVirtualKeyCode: 18 });
                await alt('keyDown');
                await g.frames(5);
                await g.click(target.x, target.y);
                await g.frames(5);
                await alt('keyUp');
                let after;
                for (let i = 0; i < 40; ++i) {
                    await g.frames(5);
                    after = (await now()).find(u => u.id === target.id);
                    if (i === 8) await g.picture(`unit-${unit}`);
                    if (!after || after.hp < target.hp) break;
                }
                g.note(`unit ${unit}: own tanker ${target.hp} -> ${after?.hp ?? 'gone'}`);
                check(!after || after.hp < target.hp, `unit ${unit} does no damage to an own unit`);
                const passed = (await now()).find(u => u.id === between.id);
                check(unit === UNIT.anacondaTank || passed?.hp === between.hp, `unit ${unit} hurts the own soldier in between`);
                for (const u of await now()) await g.js(`Module._test_kill(${u.id})`);
                await g.frames(120);
            }
        },
    },
    fire: {
        about: 'pictures: flamethrowers firing in eight directions, then vehicles that explode', slow: true, width: 1600, height: 900,
        async run(g) {
            const start = await startKaos(g), other = start.units.find(u => u.side && u.enemy)?.side;
            const left = start.units[0].mapX - start.units[0].x, top = start.units[0].mapY - start.units[0].y;
            const known = new Set(start.units.map(u => u.id)), put = (kind, side, x, y) => g.js(`Module._test_spawn(${kind}, ${side}, ${left + x}, ${top + y})`);
            for (const u of start.units) if (u.side === start.side && u.unit < 46) await g.js(`Module._test_kill(${u.id})`);
            await g.frames(150);
            const spots = Array.from({ length: 8 }, (_, i) => [90 + i % 4 * 150, 110 + (i >> 2) * 190, i * Math.PI / 4]);
            for (const [x, y, a] of spots) await put(57, other, Math.round(x + 52 * Math.cos(a)), Math.round(y + 46 * Math.sin(a)));
            await g.frames(20);
            for (const [i, [x, y]] of spots.entries()) await put(i % 3 === 1 ? 2 : 32, start.side, x, y);     // also soldiers with a flamethrower
            await g.frames(50);
            await g.js('Module._test_set_speed(25)');
            for (let i = 0; i < 36; ++i) { await g.frames(12); await g.picture(`jet${String(i).padStart(2, '0')}`); }
            await g.js('Module._test_set_speed(100)');
            const now = (await g.state()).units.filter(u => !known.has(u.id)), vehicles = now.filter(u => u.unit === 32);
            check(now.some(u => u.unit === 57 && u.hp < 2480), 'nobody fires');
            await g.js('Module._test_set_speed(50)');
            for (const u of vehicles.slice(0, 3)) await g.js(`Module._test_kill(${u.id})`);
            for (let i = 0; i < 26; ++i) { await g.frames(7); await g.picture(`boom${String(i).padStart(2, '0')}`); }
            await g.js('Module._test_set_speed(100)');
            g.note(`${(await g.state()).fps ?? ''}`);
        },
    },
    wrecks: { about: 'pictures: towers and vehicles that are destroyed, until they are gone', slow: true, width: 1600, height: 900, run: wrecks },
    wrecksoriginal: { about: 'the same without HD/', slow: true, withoutHd: true, width: 1600, height: 900, run: wrecks },
    explosions: {
        about: 'pictures: shells and rockets hitting, then buildings that are destroyed', slow: true, width: 1600, height: 900,
        async run(g) {
            const start = await startKaos(g), other = start.units.find(u => u.side && u.enemy)?.side;
            const left = start.units[0].mapX - start.units[0].x, top = start.units[0].mapY - start.units[0].y;
            const known = new Set(start.units.map(u => u.id)), put = (kind, side, x, y) => g.js(`Module._test_spawn(${kind}, ${side}, ${left + x}, ${top + y})`);
            for (const u of start.units) if (u.side === start.side && u.unit < 46) await g.js(`Module._test_kill(${u.id})`);
            await g.frames(150);
            for (const y of [90, 190, 290]) await put(57, other, 330, y);
            await g.frames(20);
            for (const [i, y] of [90, 190, 290].entries()) await put([34, 39, 35][i], start.side, 130, y);     // tank, missile crab, mastodon
            await g.js('Module._test_set_speed(50)');
            for (let i = 0; i < 24; ++i) { await g.frames(8); await g.picture(`shell${String(i).padStart(2, '0')}`); }
            await g.js('Module._test_set_speed(100)');
            check((await g.state()).units.some(u => u.unit === 57 && !known.has(u.id) && u.hp < 2480), 'nobody hits');
            await put(58, other, 420, 200);
            await g.frames(30);
            const building = (await g.state()).units.find(u => u.unit === 58 && !known.has(u.id));
            check(building, 'the building is not there');
            await g.js('Module._test_set_speed(50)');
            await g.js(`Module._test_kill(${building.id})`);
            for (let i = 0; i < 30; ++i) { await g.frames(9); await g.picture(`building${String(i).padStart(2, '0')}`); }
            await g.js('Module._test_set_speed(100)');
            g.note(`${await g.fps()} fps`);
        },
    },
    lists: { about: 'Kaos Mode: starting money and colour are chosen from lists and arrive in the level', slow: true, run: lists },
    listsoriginal: { about: 'the same without HD/', slow: true, withoutHd: true, run: lists },
    maplist: {
        about: 'the list of maps in Kaos Mode with a preview of each map', width: 1600, height: 900, slow: true,
        run: async g => {
            await g.mainMenu();
            await g.menu(320, 409);
            await g.until('Kaos Mode opens', s => s.page !== PAGE.main);
            await g.frames(60);
            await g.picture('closed');
            await g.menu(368, 140);
            await g.frames(30);
            await g.picture('open');
            const middle = ((await g.state()).width - 640) / 2, row = n => 169 + 16 * n;
            await g.mouse('mouseMoved', 450 + middle, row(3));
            await g.frames(20);
            await g.picture('row-3');
            await g.wheel(-20);
            await g.picture('wheel-end');
            await g.mouse('mouseMoved', 450 + middle, row(7));
            await g.frames(20);
            await g.picture('last');
            // the bar at the right: up to the start and half way down
            await g.mouse('mouseMoved', 568 + middle, row(7));
            await g.frames(10);
            await g.mouse('mousePressed', 568 + middle, row(7), 1);
            await g.frames(10);
            await g.mouse('mouseMoved', 568 + middle, row(0) - 10, 1);
            await g.frames(20);
            await g.picture('dragged');
            await g.mouse('mouseReleased', 568 + middle, row(0) - 10);
            for (let i = 0; i < 10; ++i) await g.key('ArrowDown', 40);
            await g.frames(20);
            await g.picture('keys-down');
            await g.menu(600, 460);    // closes the list, the choice stays
            await g.frames(30);
            await g.picture('cancelled');
            await g.menu(368, 140);
            await g.frames(30);
            await chooseMap(g, 15);
            await g.frames(30);
            await g.picture('chosen');
            await g.menu(368, 140);
            await g.frames(30);
            await g.picture('open-again');
        },
    },
    ranges: { about: 'the buildings of the Survivors with the tiles they block painted over them', slow: true, run: g => ranges(g, [[52, 54, 56], [58, 60, 48, 65, 63, 50]]) },
    rangesneutral: {
        about: 'the same for a tech bunker and a hut', slow: true,
        async run(g) {      // the game cannot make one in the middle of a level, so one of the map is looked at
            await g.mainMenu();
            await g.menu(320, 409);
            await g.until('Kaos Mode opens', s => s.page !== PAGE.main);
            await g.frames(60);
            await g.menu(300, 182);      // bunkers on
            await g.frames(30);
            await g.picture('menu');
            await startKaos(g, false, 17, true, true);
            const side = (await g.state()).side, u = (await g.state()).units.find(u => u.unit === 67);
            check(u, `no bunker on the map, only ${[...new Set((await g.state()).units.map(u => u.unit))].join(' ')}`);
            await g.js(`Module._test_look(${u.mapX - 300}, ${u.mapY - 240})`);
            const tiles = await g.js('UTF8ToString(Module._test_tiles())'), v = await g.state(), w = v.mapWidth / 32, spots = [];
            for (let y = (v.viewY >> 5) + 3; y < (v.viewY >> 5) + 12; ++y) for (let x = (v.viewX >> 5) + 3; x < (v.viewX >> 5) + 15; ++x) {
                if ([-2, -1, 0, 1, 2].every(a => [-2, -1, 0, 1, 2].every(b => tiles[(y + a) * w + x + b] === '.')) && x + 3 < w) spots.push([x * 32 + 16, y * 32 + 16]);
            }
            check(spots.length, 'no room for the hut');
            await g.js(`Module._test_spawn(68, ${side}, ${spots[0]})`);
            await g.frames(120);
            await paintTiles(g, 0);
        },
    },
    rangesevolved: { about: 'the same for the Evolved', slow: true, run: g => ranges(g, [[53, 55, 57, 51], [59, 61, 62, 49, 66, 64]], true) },
    rangesoriginal: { about: 'the same with the original art', slow: true, withoutHd: true, run: g => ranges(g, [[52, 54, 56], [58, 60, 48, 65, 63, 50]]) },
    drag: {
        about: 'the map follows the mouse while the right button is down, also in single pixels, and rests when the mouse rests', size: [1280, 720],
        async run(g) {
            await startKaos(g);
            const view = async () => { const s = await g.state(); return [s.viewX, s.viewY]; };
            const s = await g.state();
            await g.js(`Module._test_look(${s.mapWidth / 2}, ${s.mapHeight / 2})`);       // away from the edges of the map
            await g.frames(10);
            const before = await view(), scale = Math.min(g.width / s.width, g.height / s.height);
            await g.drag(200, 200, Array(60).fill([1, 1]));
            const after = await view(), expected = 2 * 60 / scale;
            g.note(`moved ${after[0] - before[0]}, ${after[1] - before[1]}, expected ${expected.toFixed(1)}`);
            for (const i of [0, 1]) check(Math.abs(after[i] - before[i] - expected) <= 3, `moved ${after[i] - before[i]} instead of ${expected.toFixed(1)}`);
            await g.drag(200, 200, Array(30).fill([0, 0]));
            check((await view()).join() === after.join(), 'the map moved although the mouse did not');
        },
    },
    tight: {
        about: 'vehicles ordered to one place, standing as close as the game lets them, then blowing up one after the other, to look at the pictures', slow: true, run: g => tight(g),
    },
    tightevolved: { about: 'the same for the Evolved', slow: true, run: g => tight(g, true) },
    tightoriginal: { about: 'the same with the original art', slow: true, withoutHd: true, run: g => tight(g, true) },
    icons: { about: 'all production menus of the Survivors, in blue', slow: true, run: g => icons(g) },
    icons2: { about: 'the same in another colour', slow: true, run: g => icons(g, true) },
    evolvedicons: { about: 'all production menus of the Evolved, in blue', slow: true, run: g => icons(g, false, true) },
    evolvedicons2: { about: 'the same in another colour', slow: true, run: g => icons(g, true, true) },
    gallery: {
        about: 'pictures of the gallery: the titles and four drawings, two of them the last ones of a column', slow: true,
        async run(g) {
            await g.mainMenu();
            await g.menu(320, 345);
            await g.until('the gallery opens', s => s.page !== PAGE.main);
            await g.frames(60);
            await g.picture('titles');
            for (const [name, x, y] of [['outpost', 175, 307], ['missile-battery', 100, 349], ['bomber', 92, 273], ['mute-drillrig', 355, 327]]) {
                await g.menu(x, y);
                await g.frames(60);
                await g.picture(name);
                await g.menu(500, 418);    // back to the titles
                await g.frames(60);
            }
            await g.picture('back');
        },
    },
    screens: {
        about: 'pictures of the full screens: start, briefing of a level, picture before a new mission', width: 1600, height: 900, slow: true,
        async run(g) {
            await g.mainMenu();
            await g.menu(320, 377);
            await g.until('New Missions opens', s => s.page !== PAGE.main);
            await g.frames(60);
            await g.picture('list');
            await g.menu(178, 424);
            await g.frames(120);
            await g.picture('mission-1');
            await g.frames(200);
            await g.picture('mission-2');
        },
    },
    screensfixed: {
        about: 'as screens, with 1920x1080 in config.txt: pictures of the full screens: start, briefing of a level, picture before a new mission', width: 1600, height: 900, slow: true,
        config: 'vga_resolution_width=1920\nvga_resolution_height=1080\n',
        async run(g) {
            await g.mainMenu();
            await g.menu(320, 377);
            await g.until('New Missions opens', s => s.page !== PAGE.main);
            await g.frames(60);
            await g.picture('list');
            await g.menu(178, 424);
            await g.frames(120);
            await g.picture('mission-1');
            await g.frames(200);
            await g.picture('mission-2');
        },
    },
    briefing: {
        about: 'pictures of the briefing of Survivors level 1 on a wide display', width: 1600, height: 900, slow: true,
        async run(g) {
            await g.mainMenu();
            await g.menu(320, 257);
            await g.until('New Game opens', s => s.page !== PAGE.main);
            await g.frames(60);
            await g.menu(235, 210);
            await g.until('briefing', s => s.screen === 'other');
            for (let i = 1; i < 4; ++i) {
                await new Promise(r => setTimeout(r, 3000));
                await g.picture(String(i));
            }
        },
    },
    shots: {
        about: 'every kind of shot, dying dire wolves and the pointers on the battlefield', slow: true,
        async run(g) {
            const start = await startKaos(g), other = start.units.find(u => u.side && u.enemy)?.side;
            check(other, 'nobody to fight against');
            const left = start.units[0].mapX - start.units[0].x, top = start.units[0].mapY - start.units[0].y;
            const mine = [1, 15, 37, 39, 35, 6], enemies = [36, 14, 34, 27, 27, 27];    // berserker, bazooka, beetle, crab, mastodon, sapper
            for (let i = 0; i < 6; ++i) {
                for (let k = 0; k < 3; ++k) {
                    await g.js(`Module._test_spawn(${mine[i]}, ${start.side}, ${left + 60 + k * 50}, ${top + 70 + i * 60})`);
                    await g.js(`Module._test_spawn(${enemies[i]}, ${other}, ${left + 330 + k * 60}, ${top + 70 + i * 60})`);
                }
            }
            await g.until('armies', s => s.units.length >= start.units.length + 30, 20);
            for (let i = 1; i <= 10; ++i) {
                await g.frames(14);
                await g.picture(String(i).padStart(2, '0'));
            }
            const u = await select(g, 39).catch(() => select(g, 35));
            await g.frames(20);
            await g.picture('selected');
            const enemy = (await g.state()).units.find(e => e.side === other && e.x > 20 && e.x < 560 && e.y > 40 && e.y < 440);
            if (enemy) {
                await g.mouse('mouseMoved', enemy.x, enemy.y);
                await g.frames(20);
                await g.picture('attack');
            }
            await g.click(u.x + 40, u.y + 50);
            await g.frames(8);
            await g.picture('order');
            g.note(`${await g.fps()} fps`);
        },
    },
    wolves: {
        about: 'dire wolves under fire, to see them die', slow: true,
        async run(g) {
            const start = await startKaos(g), other = start.units.find(u => u.side && u.enemy)?.side;
            check(other, 'nobody to fight against');
            const left = start.units[0].mapX - start.units[0].x, top = start.units[0].mapY - start.units[0].y;
            for (let i = 0; i < 12; ++i) {
                await g.js(`Module._test_spawn(4, ${start.side}, ${left + 200 + i % 6 * 30}, ${top + 200 + (i > 5) * 40})`);
                await g.js(`Module._test_spawn(27, ${other}, ${left + 180 + i % 6 * 40}, ${top + 90 + (i > 5) * 40})`);
            }
            for (let i = 1; i <= 24; ++i) {
                await g.frames(12);
                await g.picture(String(i).padStart(2, '0'));
            }
        },
    },
    map01: {
        about: 'as map04, mlti_01', slow: true,
        run: g => wholeMap(g, 0, 1600, 3200),
    },
    map02: {
        about: 'as map04, mlti_02', slow: true,
        run: g => wholeMap(g, 1, 2880, 2560),
    },
    map14: {
        about: 'as map04, mlti_14', slow: true,
        run: g => wholeMap(g, 13, 3200, 2880),
    },
    map03: {
        about: 'as map04, mlti_03', slow: true,
        run: g => wholeMap(g, 2, 2560, 2304),
    },
    map05: {
        about: 'as map04, mlti_05', slow: true,
        run: g => wholeMap(g, 4, 2880, 2176),
    },
    map07: {
        about: 'as map04, mlti_07', slow: true,
        run: g => wholeMap(g, 6, 2432, 1920),
    },
    map09: {
        about: 'as map04, mlti_09', slow: true,
        run: g => wholeMap(g, 8, 3200, 1728),
    },
    map12: {
        about: 'as map04, mlti_12', slow: true,
        run: g => wholeMap(g, 11, 3200, 2880),
    },
    map13: {
        about: 'as map04, mlti_13', slow: true,
        run: g => wholeMap(g, 12, 3200, 3200),
    },
    map15: {
        about: 'as map04, mlti_15', slow: true,
        run: g => wholeMap(g, 14, 3200, 2880),
    },
    saveload: {
        about: 'save in Survivors level 1 and load it again', slow: true,
        files: { 'save.lst': null, 'game0.sav': null },
        async run(g) {
            await startCampaign(g);
            await g.click(-15, 47);
            await g.until('menu opens', s => s.paused);
            await g.frames(30);
            await g.click(325, 142);    // save
            await g.frames(40);
            await g.picture('save-list');
            await g.click(300, 230);    // the button, then the name for the first line
            await g.frames(20);
            for (const c of 'ABC') {
                for (const type of ['rawKeyDown', 'keyUp']) {
                    await g.send('Input.dispatchKeyEvent', { type, key: c.toLowerCase(), code: 'Key' + c, windowsVirtualKeyCode: c.charCodeAt(0) });
                    await g.frames(20);
                }
            }
            await g.picture('named');
            await g.key('Enter', 13);
            await g.frames(90);
            const saved = await g.state();
            await g.picture('saved');
            if (!saved.paused) await g.click(-15, 47);
            await g.frames(30);
            await g.click(325, 118);    // load
            await g.frames(40);
            await g.picture('load-list');
            await g.click(300, 230);
            await g.until('the level is loaded again', () => g.log.filter(l => /GAME_PrepareLevel: enter/.test(l)).length > 1, 30);
            const s = await g.until('units are back', s => s.screen === 'level' && s.units.length > 5, 60);
            await g.frames(60);
            await g.picture('loaded');
            check(s.level === 0 && s.units.length === saved.units.length, `${s.units.length} units in level ${s.level}, ${saved.units.length} were saved`);
        },
    },
    missinglevel: {
        about: 'a saved game of a level that is not installed is refused, the game goes on to the main menu', slow: true,
        query: '?window=1&OPENKKND_LOAD=0', files: { 'save.lst': 'ActiveSlot=0\nSlot 0 = TEST 45\n', 'MLTI_16.LVL': null },
        async run(g) {
            await g.mainMenu();
            check(g.log.some(l => l.includes('level that is not installed')), 'the saved game was not looked at');
            await g.picture('end');
        },
    },
    oilstates: {
        about: 'the four states of an oil deposit, free and under a rig of each side; a rig runs dry', slow: true,
        query: 'debug/?OPENKKND_LEVEL=47',
        async run(g) {
            const start = await g.until('level starts', s => s.screen === 'level' && s.units.length > 10, 120);
            const enemy = start.units.find(u => u.enemy && u.side)?.side, left = 40 * 32, top = 58 * 32;
            for (const [i, amount] of [100000, 40000, 4000, 1].entries()) {
                for (const row of [0, 1, 2]) await g.js(`Module._test_add_oil(${left + 96 + 160 * i}, ${top + 64 + 160 * row}, ${amount})`);
            }
            await g.frames(20);
            for (const row of [0, 1, 2]) {     // new ones come first in the list
                const s = await g.state(), n = s.oil.findIndex(o => Math.abs(o.x - left - 96 - 480) < 32 && Math.abs(o.y - top - 64 - 160 * row) < 32);
                check(n >= 0, 'the new deposit is missing');
                await g.js(`Module._test_set_oil(${n}, 0)`);
                await g.frames(5);
            }
            for (const i of [0, 1, 2, 3]) {
                await g.js(`Module._test_spawn(46, ${start.side}, ${left + 96 + 160 * i}, ${top + 224})`);
                await g.js(`Module._test_spawn(47, ${enemy}, ${left + 96 + 160 * i}, ${top + 384})`);
            }
            await g.mouse('mouseMoved', 320, 240);     // at the border it would scroll
            await g.js(`Module._test_look(${left}, ${top})`);
            await g.frames(200);
            const s = await g.state(), here = s.oil.filter(o => o.x > left && o.x < left + 640 && o.y > top && o.y < top + 480);
            g.note(here.map(o => `${o.left}${o.rig ? ' rig' : ''}`).join(', '));
            for (const n of [1, 2, 3]) { await g.picture(`${n}`); await g.frames(22); }
            check(here.filter(o => o.rig).length === 8, 'rigs are missing');
            g.note(`${await g.fps()} fps`);
            await g.js('Module._test_show_original(1)');
            await g.frames(10);
            await g.picture('original');
        },
    },
    debugpanel: {
        about: 'the debug panel: into a campaign level, units, oil, destroying, the original art', slow: true,
        query: 'debug/?OPENKKND_LEVEL=5',
        async run(g) {
            const start = await g.until('level starts', s => s.screen === 'level' && s.units.length > 3, 120);
            check(start.level === 5, `level ${start.level} started`);
            const press = async text => { check(await g.js(`(() => { const b = [...document.querySelectorAll('#debug button')].find(b => b.textContent === '${text}'); b?.click(); return !!b; })()`), `no button ${text}`); await g.frames(10); };
            await press('去掉黑雾');
            await press('排列整类');
            await g.until('a row of units', s => s.units.length >= start.units.length + 9);
            await press('富矿');
            await g.click(start.width / 2 + 60, start.height - 90);
            await g.until('a new deposit', s => s.oil.length === start.oil.length + 1);
            await press('加 10000 石油');
            const rich = await g.state();
            check(rich.cash >= start.cash + 10000, 'no money');
            await g.frames(60);
            await g.picture('units');
            await press('点击摧毁');
            const u = (await g.state()).units.find(u => u.x > 260 && u.x < start.width - 100 && u.y > 40 && u.y < start.height - 60);
            await g.click(u.x, u.y);
            await g.until('it is destroyed', s => !s.units.some(o => o.id === u.id));
            await g.picture('destroyed');
            await press('看原版画面');
            await g.picture('original');
        },
    },
    trainer: { about: 'the trainer of the debug page: speed, instant production, upgrades', slow: true, query: 'debug/?OPENKKND_LEVEL=35', run: g => trainer(g, false) },
    rebuild: { about: 'all buildings are destroyed one after the other, then a new base is founded and builds', run: g => rebuild(g, false) },
    muterebuild: { about: 'the same for the Evolved', slow: true, run: g => rebuild(g, true) },
    mutetrainer: { about: 'the same for the Evolved', slow: true, query: 'debug/?OPENKKND_LEVEL=35&OPENKKND_FACTION=1', run: g => trainer(g, true) },
    campaigntrainer: { about: 'the trainer in a level of the campaign with bases', slow: true, query: 'debug/?OPENKKND_LEVEL=7', run: async g => {
        await g.until('level starts', s => s.screen === 'level' && s.units.length > 10, 120);
        await g.mouse('mouseMoved', 320, 240);
        for (const text of ['一键生产', '无限升级', '8×']) await g.js(`[...document.querySelectorAll('#debug button')].find(b => b.textContent === '${text}').click()`);
        await g.until('all units have the highest rank', s => { const u = s.units.filter(u => u.side === s.side && u.unit < 20); return u.length && u.every(u => u.rank === 2); }, 20);
        for (let i = 0; i < 40; ++i) await g.frames(20);
        const s = await g.state();
        g.note(`level ${s.level}, ${s.units.filter(u => u.side === s.side).length} own units, ranks ${s.units.filter(u => u.side === s.side).map(u => u.rank).join('')}`);
        await g.picture('level');
    } },
    debugintro: {
        about: 'the debug page without a level goes to the main menu without the opening video', slow: true,
        query: 'debug/',
        async run(g) {
            await g.until('main menu without a key pressed', s => s.screen === 'menu', 15);
        },
    },
    debugapart: {
        about: 'the saved games of the debug page are not those of the game, and the game does not start in a level', slow: true,
        query: '?window=1&OPENKKND_LEVEL=47',
        async run(g) {
            await g.mainMenu();
            const status = (url, options) => g.js(`fetch('${url}', ${JSON.stringify(options ?? {})}).then(r => r.ok ? r.text() : String(r.status))`);
            const before = await status('data/save.lst');
            await status('debug/data/save.lst', { method: 'PUT', body: 'debug' });
            check(await status('debug/data/save.lst') === 'debug', 'the debug page cannot save');
            check(await status('data/save.lst') === before, 'the debug page changed the saved games of the game');
            check(!await g.js(`!!document.getElementById('debug')`), 'the panel is in the game');
        },
    },
    debugevolved: {
        about: 'the debug page starts Kaos Mode as the Evolved and an Evolved campaign level', slow: true,
        query: 'debug/?OPENKKND_LEVEL=35&OPENKKND_FACTION=1',
        async run(g) {
            const s = await g.until('level starts', s => s.screen === 'level' && s.units.length > 10, 120);
            check(s.level === 35 && s.units.some(u => u.side === s.side && u.unit % 2 === 1), `side ${s.side} is not Evolved`);
            await g.frames(60);
            await g.picture('kaos');
            await g.js(`location.search = '?OPENKKND_LEVEL=17'`);
            await new Promise(r => setTimeout(r, 1500));
            const m = await g.until('campaign starts', s => s.screen === 'level' && s.level === 17 && s.units.length > 3, 120);
            check(m.side === 2, `side ${m.side}`);
            await g.frames(60);
            await g.picture('campaign');
        },
    },
    surv02: { about: 'as map04, Survivors level 2', slow: true, run: g => wholeMap(g, 1, 1600, 1280, true) },
    surv03: { about: 'as map04, Survivors level 3', slow: true, run: g => wholeMap(g, 2, 1600, 1280, true) },
    surv04: { about: 'as map04, Survivors level 4', slow: true, run: g => wholeMap(g, 3, 1408, 2240, true) },
    surv05: { about: 'as map04, Survivors level 5', slow: true, run: g => wholeMap(g, 4, 2560, 2560, true) },
    surv06: { about: 'as map04, Survivors level 6', slow: true, run: g => wholeMap(g, 5, 2880, 2560, true) },
    surv07: { about: 'as map04, Survivors level 7', slow: true, run: g => wholeMap(g, 6, 6400, 1408, true) },
    surv08: { about: 'as map04, Survivors level 8', slow: true, run: g => wholeMap(g, 7, 1856, 1408, true) },
    surv09: { about: 'as map04, Survivors level 9', slow: true, run: g => wholeMap(g, 8, 2560, 1408, true) },
    surv10: { about: 'as map04, Survivors level 10', slow: true, run: g => wholeMap(g, 9, 2624, 2432, true) },
    surv12: { about: 'as map04, Survivors level 12', slow: true, run: g => wholeMap(g, 11, 2560, 1600, true) },
    surv11: { about: 'as map04, Survivors level 11', slow: true, run: g => wholeMap(g, 10, 1920, 3200, true) },
    surv13: { about: 'as map04, Survivors level 13', slow: true, run: g => wholeMap(g, 12, 1728, 1856, true) },
    surv14: { about: 'as map04, Survivors level 14', slow: true, run: g => wholeMap(g, 13, 2368, 1600, true) },
    surv15: { about: 'as map04, Survivors level 15', slow: true, run: g => wholeMap(g, 14, 2624, 2112, true) },
    // the place in levels[]: Evolved 1 to 15 come before the Kaos Mode maps, Survivors and Evolved 16 to 25 after them
    surv16: { about: 'as map04, Survivors level 16', slow: true, run: g => wholeMap(g, 48, 1728, 1984, true) },
    surv17: { about: 'as map04, Survivors level 17', slow: true, run: g => wholeMap(g, 49, 3008, 1984, true) },
    surv18: { about: 'as map04, Survivors level 18', slow: true, run: g => wholeMap(g, 50, 3840, 2240, true) },
    surv19: { about: 'as map04, Survivors level 19', slow: true, run: g => wholeMap(g, 51, 2048, 2176, true) },
    surv20: { about: 'as map04, Survivors level 20', slow: true, run: g => wholeMap(g, 52, 2560, 2112, true) },
    surv21: { about: 'as map04, Survivors level 21', slow: true, run: g => wholeMap(g, 53, 3200, 3136, true) },
    surv22: { about: 'as map04, Survivors level 22', slow: true, run: g => wholeMap(g, 54, 3200, 2624, true) },
    surv23: { about: 'as map04, Survivors level 23', slow: true, run: g => wholeMap(g, 55, 2048, 1792, true) },
    surv24: { about: 'as map04, Survivors level 24', slow: true, run: g => wholeMap(g, 56, 2368, 2560, true) },
    surv25: { about: 'as map04, Survivors level 25', slow: true, run: g => wholeMap(g, 57, 2752, 3264, true) },
    mute01: { about: 'as map04, Evolved level 1', slow: true, run: g => wholeMap(g, 15, 1920, 1216, true) },
    mute02: { about: 'as map04, Evolved level 2', slow: true, run: g => wholeMap(g, 16, 1856, 2240, true) },
    mute03: { about: 'as map04, Evolved level 3', slow: true, run: g => wholeMap(g, 17, 1664, 1280, true) },
    mute04: { about: 'as map04, Evolved level 4', slow: true, run: g => wholeMap(g, 18, 2560, 2560, true) },
    mute05: { about: 'as map04, Evolved level 5', slow: true, run: g => wholeMap(g, 19, 2048, 1536, true) },
    mute06: { about: 'as map04, Evolved level 6', slow: true, run: g => wholeMap(g, 20, 1600, 2624, true) },
    mute07: { about: 'as map04, Evolved level 7', slow: true, run: g => wholeMap(g, 21, 1600, 1344, true) },
    mute08: { about: 'as map04, Evolved level 8', slow: true, run: g => wholeMap(g, 22, 1600, 3520, true) },
    mute09: { about: 'as map04, Evolved level 9', slow: true, run: g => wholeMap(g, 23, 2880, 2560, true) },
    mute10: { about: 'as map04, Evolved level 10', slow: true, run: g => wholeMap(g, 24, 1536, 2688, true) },
    mute11: { about: 'as map04, Evolved level 11', slow: true, run: g => wholeMap(g, 25, 1600, 2112, true) },
    mute12: { about: 'as map04, Evolved level 12', slow: true, run: g => wholeMap(g, 26, 1920, 1600, true) },
    mute13: { about: 'as map04, Evolved level 13', slow: true, run: g => wholeMap(g, 27, 1984, 2240, true) },
    mute14: { about: 'as map04, Evolved level 14', slow: true, run: g => wholeMap(g, 28, 2304, 1728, true) },
    mute15: { about: 'as map04, Evolved level 15', slow: true, run: g => wholeMap(g, 29, 2048, 1792, true) },
    mute16: { about: 'as map04, Evolved level 16', slow: true, run: g => wholeMap(g, 58, 1920, 2432, true) },
    mute17: { about: 'as map04, Evolved level 17', slow: true, run: g => wholeMap(g, 59, 3840, 2240, true) },
    mute18: { about: 'as map04, Evolved level 18', slow: true, run: g => wholeMap(g, 60, 1408, 3648, true) },
    mute19: { about: 'as map04, Evolved level 19', slow: true, run: g => wholeMap(g, 61, 3328, 2240, true) },
    mute20: { about: 'as map04, Evolved level 20', slow: true, run: g => wholeMap(g, 62, 2240, 2240, true) },
    mute21: { about: 'as map04, Evolved level 21', slow: true, run: g => wholeMap(g, 63, 1920, 2240, true) },
    mute22: { about: 'as map04, Evolved level 22', slow: true, run: g => wholeMap(g, 64, 2432, 1920, true) },
    mute23: { about: 'as map04, Evolved level 23', slow: true, run: g => wholeMap(g, 65, 1920, 2752, true) },
    mute24: { about: 'as map04, Evolved level 24', slow: true, run: g => wholeMap(g, 66, 2368, 2112, true) },
    mute25: { about: 'as map04, Evolved level 25', slow: true, run: g => wholeMap(g, 67, 3200, 3200, true) },
    map17: {
        about: 'as map04, Hunter Valley', slow: true,
        run: g => wholeMap(g, 16, 3200, 2880),
    },
    map18: {
        about: 'as map04, Fallen Capital', slow: true,
        run: g => wholeMap(g, 17, 3200, 3200),
    },
    map16: {
        about: 'as map04, the map of make_map.py', slow: true,
        run: g => wholeMap(g, 15, 3200, 2880),
    },
    oilbasin: {
        about: 'map of make_map.py without music files: every rig stands on oil, then back to the main menu', slow: true,
        files: noMusic, run: g => newMap(g, 15),
    },
    tankerpointer: { about: 'with a tanker selected other units can be selected, and it bobs on its way', slow: true, run: tankerPointer },
    doubleclick: { about: 'two quick clicks on a unit select all of its kind on the screen', slow: true, run: doubleClick },
    minimap: {
        about: 'the minimap of a large map is small, a click moves the view to the right place', slow: true, run: g => minimap(g, kaosMap, 17, 116, 116),
    },
    minimaptall: { about: 'the same for a tall map', slow: true, run: async g => minimapAtTheEnd(g, await minimap(g, kaosMap, 7, 84, 164)) },
    minimapwide: { about: 'the same for the widest level of the campaign', slow: true, run: g => minimap(g, campaignMap, 6, 200, 44) },
    minimapsmall: { about: 'the same for a small level, whose minimap keeps its size', slow: true, run: g => minimap(g, campaignMap, 0, 100, 80) },
    minimaporiginal: { about: 'without HD/ the minimap keeps its original size', slow: true, withoutHd: true, run: g => minimap(g, kaosMap, 17, 200, 200) },
    fallencapital: {
        about: 'as oilbasin', slow: true,
        files: noMusic, run: g => newMap(g, 17),
    },
    fallencapitaloriginal: {
        about: 'the same without HD/', slow: true, withoutHd: true, run: g => newMap(g, 17),
    },
    huntervalley: {
        about: 'as oilbasin', slow: true,
        files: noMusic, run: g => newMap(g, 16),
    },
    cliffs: {
        about: 'map of make_map.py: a soldier has to walk around a cliff', slow: true,
        run: g => walk(g, 15, [700, 1040], [850, 1400], [420, 960]),
    },
    gate: {
        about: 'Fallen Capital: a soldier has to walk around the gate', slow: true,
        run: g => walk(g, 17, [1400, 1200], [1400, 800], [1100, 760]),
    },
    tankers18: { about: 'Fallen Capital: every tanker keeps driving to its power station', slow: true, run: g => tankers(g, 17) },
    tankers19: { about: 'Taedong River: every tanker keeps driving to its power station', slow: true, run: g => tankers(g, 18) },
    tankers20: { about: 'Dubai Coast: every tanker keeps driving to its power station', slow: true, run: g => tankers(g, 19) },
    tankers21: { about: 'Tokyo Bay: every tanker keeps driving to its power station', slow: true, run: g => tankers(g, 20) },
    tankers22: { about: 'Banks of the Seine: every tanker keeps driving to its power station', slow: true, run: g => tankers(g, 21) },
    wreck18: { about: 'Fallen Capital: a tank has to go around a wrecked car', slow: true, run: g => walk(g, 17, [690, 496], [980, 496], [460, 240], UNIT.anacondaTank, [800, 480, 864, 544]) },
    house18: { about: 'Fallen Capital: a tank has to go around a ruined house', slow: true, run: g => walk(g, 17, [544, 940], [544, 1200], [300, 800], UNIT.anacondaTank, [448, 1056, 608, 1120]) },
    sign18: { about: 'Fallen Capital: a tank has to go around a billboard', slow: true, run: g => walk(g, 17, [380, 1310], [700, 1310], [150, 1050], UNIT.anacondaTank, [448, 1248, 576, 1312]) },
    around18a: { about: 'Fallen Capital: soldiers walk around every ruin and wreck, one half', slow: true, run: g => around(g, 17, 0) },
    around18b: { about: 'Fallen Capital: soldiers walk around every ruin and wreck, the other half', slow: true, run: g => around(g, 17, 1) },
    around19a: { about: 'Taedong River: soldiers walk around every ruin and wreck, one half', slow: true, run: g => around(g, 18, 0) },
    around19b: { about: 'Taedong River: soldiers walk around every ruin and wreck, the other half', slow: true, run: g => around(g, 18, 1) },
    around20a: { about: 'Dubai Coast: soldiers walk around every ruin and wreck, one half', slow: true, run: g => around(g, 19, 0) },
    around20b: { about: 'Dubai Coast: soldiers walk around every ruin and wreck, the other half', slow: true, run: g => around(g, 19, 1) },
    around21a: { about: 'Tokyo Bay: soldiers walk around every ruin and wreck, one half', slow: true, run: g => around(g, 20, 0) },
    around21b: { about: 'Tokyo Bay: soldiers walk around every ruin and wreck, the other half', slow: true, run: g => around(g, 20, 1) },
    around22a: { about: 'Banks of the Seine: soldiers walk around every ruin and wreck, one half', slow: true, run: g => around(g, 21, 0) },
    around22b: { about: 'Banks of the Seine: soldiers walk around every ruin and wreck, the other half', slow: true, run: g => around(g, 21, 1) },
    truck18: {
        about: 'Fallen Capital: a tank passes close to the wrecked tanker, and stops beside it', slow: true,
        async run(g) {
            await walk(g, 17, [1136, 2610], [1344, 2576], [920, 2280], UNIT.anacondaTank, [1184, 2496, 1280, 2560]);
            await paintTiles(g, 0);
        },
    },
    bus21: { about: 'Tokyo Bay: a tank has to go around a wrecked bus', slow: true, run: g => walk(g, 20, [790, 976], [1100, 976], [560, 720], UNIT.anacondaTank, [896, 928, 960, 1024]) },
    bus22: { about: 'Banks of the Seine: a tank has to go around a wrecked bus', slow: true, run: g => walk(g, 21, [2450, 912], [2770, 912], [2220, 660], UNIT.anacondaTank, [2560, 896, 2656, 960]) },
    palace: {
        about: 'Fallen Capital: a soldier walks through the gap in the palace wall', slow: true,
        run: g => walk(g, 17, [1560, 800], [1720, 560], [1200, 400]),
    },
    computer: {
        about: 'Oil Basin: what the other sides do in the first minute', slow: true, run: g => otherSides(g, 15),
    },
    taedong: { about: 'as oilbasin, Taedong River', slow: true, files: noMusic, run: g => newMap(g, 18) },
    taedongoriginal: { about: 'the same without HD/', slow: true, withoutHd: true, run: g => newMap(g, 18) },
    bridge19: { about: 'Taedong River: a soldier walks over a bridge to the island', slow: true, run: g => walk(g, 18, [1560, 1080], [2020, 880], [1440, 720]) },
    okryu19: { about: 'Taedong River: a soldier walks over the Okryu Bridge', slow: true, run: g => walk(g, 18, [1480, 1790], [1880, 1780], [1400, 1440]) },
    map19: { about: 'as map04, Taedong River', slow: true, run: g => wholeMap(g, 18, 3200, 3200) },
    dubai: { about: 'as oilbasin, Dubai Coast', slow: true, files: noMusic, run: g => newMap(g, 19) },
    dubaioriginal: { about: 'the same without HD/', slow: true, withoutHd: true, run: g => newMap(g, 19) },
    causeway: { about: 'Dubai Coast: a soldier walks over the causeway to the hotel', slow: true, run: g => walk(g, 19, [790, 2176], [330, 2260], [240, 1940]) },
    map20: { about: 'as map04, Dubai Coast', slow: true, run: g => wholeMap(g, 19, 3200, 3200) },
    tokyo: { about: 'as oilbasin, Tokyo Bay', slow: true, files: noMusic, run: g => newMap(g, 20) },
    tokyooriginal: { about: 'the same without HD/', slow: true, withoutHd: true, run: g => newMap(g, 20) },
    bridge21: { about: 'Tokyo Bay: a soldier walks over the northern bridge', slow: true, run: g => walk(g, 20, [2140, 1088], [2560, 1088], [2040, 840]) },
    bay21: { about: 'Tokyo Bay: a soldier walks over the southern bridge', slow: true, run: g => walk(g, 20, [2090, 1792], [2370, 1792], [1990, 1540]) },
    map21: { about: 'as map04, Tokyo Bay', slow: true, run: g => wholeMap(g, 20, 3200, 3200) },
    seine: { about: 'as oilbasin, Banks of the Seine', slow: true, files: noMusic, run: g => newMap(g, 21) },
    seineoriginal: { about: 'the same without HD/', slow: true, withoutHd: true, run: g => newMap(g, 21) },
    bridge22: { about: 'Banks of the Seine: a soldier walks over the middle bridge', slow: true, run: g => walk(g, 21, [2048, 1400], [2048, 1800], [1730, 1350]) },
    island22: { about: 'Banks of the Seine: a soldier walks over the bridge south of Notre-Dame', slow: true, run: g => walk(g, 21, [2880, 2070], [2880, 2470], [2560, 2030]) },
    sign22: { about: 'Banks of the Seine: a soldier walks along the road under the sign', slow: true, run: g => walk(g, 21, [1088, 200], [1088, 560], [770, 140]) },
    map22: { about: 'as map04, Banks of the Seine', slow: true, run: g => wholeMap(g, 21, 3200, 3200) },
    computer22: { about: 'as computer, Banks of the Seine', slow: true, run: g => otherSides(g, 21) },
    computer21: { about: 'as computer, Tokyo Bay', slow: true, run: g => otherSides(g, 20) },
    computer20: { about: 'as computer, Dubai Coast', slow: true, run: g => otherSides(g, 19) },
    computer19: { about: 'as computer, Taedong River', slow: true, run: g => otherSides(g, 18) },
    computer18: {
        about: 'as computer, Fallen Capital', slow: true, run: g => otherSides(g, 17),
    },
    computer17: {
        about: 'as computer, Hunter Valley', slow: true, run: g => otherSides(g, 16),
    },
    map04: {
        about: 'the whole of mlti_04, with soldiers everywhere to see what covers them', slow: true,
        run: g => wholeMap(g, 3, 1920, 2432),
    },
    map08: {
        about: 'the whole of mlti_08, with soldiers everywhere to see what covers them', slow: true,
        run: g => wholeMap(g, 7, 1600, 3200),
    },
    map10: {
        about: 'the whole of mlti_10, with soldiers everywhere to see what covers them', slow: true,
        run: g => wholeMap(g, 9, 3200, 2880),
    },
    map11: {
        about: 'the whole of mlti_11, with soldiers everywhere to see what covers them', slow: true,
        run: g => wholeMap(g, 10, 3200, 2880),
    },
    deaths: {
        about: 'soldiers with a death of their own fall and lie still, in all directions and two team colours, then are taken away', slow: true, run: g => dying(g),
    },
    deaths2: {
        about: 'the same for rifleman, sapper, saboteur, rocket launcher, sniper, general and El Presidente', slow: true,
        run: g => dying(g, [0, 6, 10, 14, 16, 18, 8]),
    },
    deaths3: { about: 'the same for the nine soldiers of the Evolved and King Zog', slow: true, run: g => dying(g, [1, 3, 5, 7, 11, 13, 15, 17, 19, 9]) },
    deaths4: { about: 'the same for the dire wolf', slow: true, run: g => dying(g, [27]) },
    deathsoriginal: { about: 'the same without HD art', withoutHd: true, slow: true, run: g => dying(g) },
    wasteland: {
        about: 'the reworked Survivors: standing, walking and firing in all directions, in two team colours, to look at the pictures', slow: true,
        async run(g) {
            const start = await startKaos(g), other = start.units.find(u => u.side && u.enemy)?.side, kinds = [2, 34, 4, 12];      // flamer, Anaconda Tank, SWAT, technician
            const left = start.units[0].mapX - start.units[0].x, top = start.units[0].mapY - start.units[0].y;
            const put = (unit, side, x, y) => g.js(`Module._test_spawn(${unit}, ${side}, ${left + x}, ${top + y})`);
            for (let i = 0; i < 8; ++i) await put(kinds[i % 4], start.side, 50 + i * 66, 60);
            await put(54, start.side, 330, 130);                      // cannon towers
            await put(54, other, 560, 60);
            await g.js('Module._test_set_speed(800), Module._test_instant_production(1)');    // until the towers are built
            for (let i = 0; i < 6; ++i) { await g.frames(100); await g.picture(`building${i}`); }
            await g.js('Module._test_set_speed(100), Module._test_instant_production(0)');
            await g.frames(90);
            await g.picture('standing');
            const row = (await g.state()).units.filter(u => u.side === start.side && kinds.includes(u.unit));
            for (const [i, u] of row.slice(0, 4).entries()) {
                await g.click(u.x, u.y);
                await g.click(u.x + 60, u.y + 120 + i * 40);
            }
            for (let i = 0; i < 3; ++i) { await g.frames(9); await g.picture(`walking${i}`); }
            // targets all around the units
            for (const [x, y] of [[90, 330], [330, 330], [540, 200], [200, 210]]) await put(35, other, x, y);
            for (const [x, y] of [[150, 260], [400, 260]]) await put(2, start.side, x, y);
            for (const [x, y] of [[120, 290], [450, 290]]) await put(4, start.side, x, y);
            await put(4, other, 470, 240);
            await put(34, other, 560, 330);
            await put(2, other, 470, 330);
            await g.js('Module._test_set_speed(25)');     // slow, or a shot is over between two pictures
            for (let i = 0; i < 40; ++i) { await g.frames(3); await g.picture(`firing${String(i).padStart(2, '0')}`); }
        },
    },
    infantry: {
        about: 'rifleman, sapper, saboteur, rocket launcher, sniper and general: standing, walking and firing, to look at the pictures', slow: true,
        run: g => soldiers(g, [0, 6, 10, 14, 16, 18]),
    },
    infantry2: { about: 'the same for the nine soldiers of the Evolved', slow: true, run: g => soldiers(g, [1, 5, 3, 7, 15, 17, 11, 13, 19]) },
    vehicles: {
        about: 'the vehicles of the Survivors and the monster truck: standing, on their way, firing at another colour, to look at the pictures', slow: true,
        run: g => machines(g, [26, 28, 30, 32, 34, 36, 38, 23, 21, 40, 31]),
    },
    vehicles2: { about: 'the same for the beasts and vehicles of the Evolved', slow: true, run: g => machines(g, [27, 29, 31, 33, 35, 37, 39, 24, 22, 41], true) },
    survivorbuildings1: { about: 'outpost, machine shop and power station of two sides: made, finished, damaged, destroyed', slow: true, run: g => sideBuildings(g, [58, 60, 48]) },
    survivorbuildings2: { about: 'the same for research lab, repair bay and detention center', slow: true, run: g => sideBuildings(g, [65, 63, 50]) },
    survivorbuildings3: { about: 'the same for guard tower, missile battery and cannon tower', slow: true, run: g => sideBuildings(g, [52, 56, 54]) },
    evolvedbuildings1: { about: 'the same for the Evolved: clan hall, blacksmith and beast enclosure', slow: true, run: g => sideBuildings(g, [59, 61, 62], true) },
    evolvedbuildings2: { about: 'the same for power station, alchemy hall and menagerie', slow: true, run: g => sideBuildings(g, [49, 66, 64], true) },
    evolvedbuildings3: { about: 'the same for machinegun nest, grapeshot tower, rotary cannon and holding pen', slow: true, run: g => sideBuildings(g, [53, 55, 57, 51], true) },
    bomber: {
        about: 'bombers of two sides', slow: true,
        async run(g) {
            const start = await startKaos(g), other = start.units.find(u => u.side && u.enemy)?.side;
            const x0 = start.units[0].mapX - start.units[0].x, y0 = start.units[0].mapY - start.units[0].y;
            await g.js(`Module._test_look(${x0}, ${y0})`);
            for (const [i, side] of [start.side, other].entries()) await g.js(`Module._test_spawn(44, ${side}, ${x0 + 200 + i * 150}, ${y0 + 200})`);
            for (let i = 0; i < 12; ++i) {
                await g.frames(12);
                g.note((await g.state()).units.filter(u => u.unit === 44).map(u => `${u.x},${u.y}`).join(' '));
                await g.picture(`${i}`);
            }
        },
    },
    repair: {
        about: 'a damaged tank drives into the repair bay and is repaired', slow: true,
        async run(g) {
            const bay = 63;
            const start = await startKaos(g), left = start.units[0].mapX - start.units[0].x, top = start.units[0].mapY - start.units[0].y;
            await g.js('Module._test_add_cash(20000)');
            await g.js(`Module._test_spawn(${bay}, ${start.side}, ${left + 280}, ${top + 400})`);
            await g.js('Module._test_set_speed(800)');
            await g.until('repair bay', s => own(s, bay).some(b => !b.building), 60);
            await g.js('Module._test_set_speed(100)');
            const known = new Set((await g.state()).units.map(u => u.id));
            await g.js(`Module._test_spawn(${UNIT.anacondaTank}, ${start.side}, ${left + 440}, ${top + 420})`);
            await g.until('a tank', s => s.units.some(u => !known.has(u.id) && u.side === s.side));
            let car = (await g.state()).units.find(u => !known.has(u.id) && u.side === start.side);
            await g.js(`Module._test_hurt(${car.id}, ${Math.round(car.hp * .6)})`);
            await g.frames(60);
            const now = async () => (await g.state()).units.find(u => u.id === car.id);
            car = await now();
            const hurt = car.hp, b = own(await g.state(), bay)[0];
            await g.click(car.x, car.y);
            await g.frames(20);
            await g.click(b.x, b.y);
            for (let i = 0; i < 24; ++i) { await g.frames(20); await g.picture(String(i).padStart(2, '0')); }
            car = await now();
            g.note(`${hurt} before, ${car?.hp} after`);
            check(car?.hp > hurt, 'the tank is not repaired');
        },
    },
    casings: {
        about: 'guns of vehicles throw out cartridges, to look at the pictures', slow: true, run: g => casings(g, [38, 30, 28, 31, 29]),
    },
    towercasings: {
        about: 'the same for the guns of towers', slow: true, run: g => casings(g, [52, 53, 57]),
    },
    battle: {
        about: 'two armies on one screen, then other sizes of the window', slow: true,
        async run(g) {
            const start = await startKaos(g);
            await armies(g, start, 40);
            await g.picture('start');
            for (let i = 1; i <= 8; ++i) {
                const m = await g.measure(1), s = await g.state();
                g.note(`${s.units.length} units ${m.fps.toFixed(0)} fps, picture ${m.draw.toFixed(1)} ms, scripts ${m.scripts.toFixed(1)} ms`);
                await g.picture(`${i}`);
            }
            for (const [width, height] of [[1920, 1080], [640, 480], [1280, 960]]) {
                await g.send('Emulation.setDeviceMetricsOverride', { width, height, deviceScaleFactor: 1, mobile: false });
                await g.frames(90);
                await g.picture(`${width}`);
            }
        },
    },
};
