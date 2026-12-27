// What mac/test/run.mjs plays. Positions are those of the 640x480 menus or of the game's picture; units are found by their state, not by position.

const UNIT = {    // src/kknd.h, enum UNIT_ID
    rifleman: 0, monsterTruck: 31, anacondaTank: 34, mobileOutpost: 40, clanhallWagon: 41,
    powerStation: 48, outpost: 58, clanhall: 59, machineShop: 60, beastEnclosure: 62,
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

export function check(condition, text) {
    if (!condition) throw new Error(text);
}

const own = (s, unit) => s.units.filter(u => u.side === s.side && u.unit === unit);

const NO_FUTURE = 5;    // row of a map in the list of Kaos Mode, mlti_06.lvl

async function startKaos(g, evolved = false, map = NO_FUTURE, inMenu = false) {
    if (!inMenu) await g.mainMenu();
    await g.menu(320, 409);
    await g.until('Kaos Mode opens', s => s.page !== PAGE.main);
    await g.frames(60);
    if (map !== false) {
        await g.menu(368, 140);    // list of maps
        await g.frames(30);
        await g.menu(450, 169 + 16 * map);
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

// Pictures of the whole map, width x height original pixels, named by the place of their upper left corner
async function wholeMap(g, map, width, height) {
    const start = await startKaos(g, false, map);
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

async function leaveLevel(g) {
    await g.click(-15, 47);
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
            await g.mainMenu();
            await g.menu(320, 257);
            await g.until('New Game opens', s => s.page !== PAGE.main);
            await g.frames(60);
            await g.menu(235, 210);
            await g.until('briefing', s => s.screen === 'other');
            for (let i = 0; i < 20 && (await g.state()).screen !== 'level'; ++i) {
                await g.key('Escape', 27).catch(() => {});
                await new Promise(r => setTimeout(r, 1500));
            }
            await g.until('level starts', s => s.screen === 'level' && s.units.length > 5, 120);
            await g.frames(60);
            await g.picture('start');
            check((await g.state()).level === 0, 'another level started');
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
            for (const row of [3, 6, 9]) {
                await g.mouse('mouseMoved', 450 + ((await g.state()).width - 640) / 2, 169 + 16 * row);
                await g.frames(20);
                await g.picture(`row-${row}`);
            }
            await g.key('ArrowDown', 40);
            await g.frames(20);
            await g.picture('key-down');
            await g.menu(600, 460);    // closes the list, the choice stays
            await g.frames(30);
            await g.picture('cancelled');
            await g.menu(368, 140);
            await g.frames(30);
            await g.menu(450, 169 + 16 * 7);
            await g.frames(30);
            await g.picture('chosen');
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
