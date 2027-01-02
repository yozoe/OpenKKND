#!/usr/bin/env node
// Plays short scenarios in the browser build without a window and checks what happens.
//
//   node mac/test/run.mjs [--update] [--list] [--jobs=3] [scenario ...]
//
// Needs Node 22 or later, Google Chrome (or CHROME=<path>) and a finished build. Chrome gets an empty profile of its own, the game an empty
// folder for saves. Pictures and report: build-mac/test/. --update replaces the reference pictures by what is on the screen now.
import { spawn } from 'node:child_process';
import fs from 'node:fs';
import net from 'node:net';
import os from 'node:os';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import scenarios, { check } from './scenarios.mjs';

const HERE = path.dirname(fileURLToPath(import.meta.url)), ROOT = path.resolve(HERE, '../..');
const OUT = path.join(ROOT, 'build-mac/test'), REFERENCE = path.join(HERE, 'reference');
const DATA = process.env.OPENKKND_DATA_DIR || path.join(ROOT, 'bin');
const CHROME = process.env.CHROME || '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome';
const args = process.argv.slice(2), update = args.includes('--update');
const JOBS = +(args.find(a => a.startsWith('--jobs='))?.slice(7) ?? 3);
const wanted = args.filter(a => !a.startsWith('--'));

const sleep = ms => new Promise(r => setTimeout(r, ms));
const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'openkknd-test-'));
const children = [];

function freePort() {
    return new Promise(done => {
        const server = net.createServer().listen(0, '127.0.0.1', () => {
            const { port } = server.address();
            server.close(() => done(port));
        });
    });
}

async function serve(data, saves) {
    const port = await freePort();
    children.push(spawn('python3', [path.join(ROOT, 'mac/serve.py'), String(port)], {
        stdio: 'ignore', env: { ...process.env, OPENKKND_DATA_DIR: data, OPENKKND_SAVE_DIR: saves },
    }));
    for (let i = 0; i < 100; ++i) {
        try {
            await fetch(`http://localhost:${port}/`);
            return port;
        } catch { await sleep(100); }
    }
    throw new Error('mac/serve.py does not answer');
}

let devtools;
async function startChrome() {
    const profile = path.join(tmp, 'chrome');
    children.push(spawn(CHROME, ['--headless=new', '--remote-debugging-port=0', `--user-data-dir=${profile}`, '--no-first-run',
        '--no-default-browser-check', '--mute-audio', '--disable-renderer-backgrounding',
        '--disable-background-timer-throttling', '--disable-backgrounding-occluded-windows', '--autoplay-policy=no-user-gesture-required', 'about:blank'], { stdio: 'ignore' }));
    for (let i = 0; i < 200; ++i) {
        try {
            const port = fs.readFileSync(path.join(profile, 'DevToolsActivePort'), 'utf8').split('\n')[0];
            devtools = `http://127.0.0.1:${port}`;
            return;
        } catch { await sleep(100); }
    }
    throw new Error('Chrome does not start');
}

// One page with the game in it.
class Game {
    static async open(name, port, { width = 1280, height = 960, query = '?window=1', config = '', files = {} } = {}) {
        const g = new Game();
        Object.assign(g, { name, width, height, errors: [], log: [], calls: new Map(), next: 1, start: Date.now() });
        const target = await (await fetch(`${devtools}/json/new?about:blank`, { method: 'PUT' })).json();
        g.target = target.id;
        g.socket = new WebSocket(target.webSocketDebuggerUrl);
        await new Promise((done, fail) => { g.socket.onopen = done; g.socket.onerror = fail; });
        g.socket.onmessage = m => g.receive(JSON.parse(m.data));
        await g.send('Runtime.enable');
        await g.send('Page.enable');
        // the game puts the mouse back to the middle when its page loses the focus, for example to the page of another scenario
        await g.send('Emulation.setFocusEmulationEnabled', { enabled: true });
        await g.send('Emulation.setDeviceMetricsOverride', { width, height, deviceScaleFactor: 1, mobile: false });
        await g.send('Page.addScriptToEvaluateOnNewDocument', { source: `
            window.testFrames = 0;
            for (const C of [self.WebGLRenderingContext, self.WebGL2RenderingContext]) {
                const clear = C.prototype.clear;
                C.prototype.clear = function (...a) { ++testFrames; return clear.apply(this, a); };
            }` });
        // config.txt of the player
        if (config) await g.send('Page.addScriptToEvaluateOnNewDocument', { source: `const load = window.fetch;
            window.fetch = (url, ...a) => String(url).endsWith('config.txt') ? Promise.resolve(new Response(${JSON.stringify(config)})) : load(url, ...a);` });
        // other contents for files of the game, null for a file that is missing; what the game writes to them is not kept
        await g.send('Page.addScriptToEvaluateOnNewDocument', { source: `{ const load = window.fetch, files = ${JSON.stringify(files)};
            window.fetch = (url, options) => {
                const name = Object.keys(files).find(f => String(url).endsWith('/' + f));
                return name ? Promise.resolve(files[name] === null && options?.method !== 'PUT' ? new Response('', { status: 404 }) : new Response(files[name])) : load(url, options);
            }; }` });
        await g.send('Page.navigate', { url: `http://localhost:${port}/${query}` });
        return g;
    }

    receive(m) {
        if (m.id) {
            const { done, fail } = this.calls.get(m.id);
            this.calls.delete(m.id);
            return m.error ? fail(new Error(m.error.message)) : done(m.result);
        }
        if (m.method === 'Runtime.exceptionThrown') {
            const d = m.params.exceptionDetails;
            this.errors.push((d.exception?.description || d.text).split('\n').slice(0, 9).join(' | '));
        } else if (m.method === 'Runtime.consoleAPICalled') {
            const text = m.params.args.map(a => a.value ?? a.description).join(' ');
            this.log.push(text);
            if (/abort|memory access|out of bounds|unreachable|SIGSEGV|out of memory|cannot (load|save)/i.test(text)) this.errors.push(text);
        } else if (m.method === 'Inspector.targetCrashed') {
            this.errors.push('the page crashed');
        }
    }

    send(method, params = {}) {
        const id = this.next++;
        this.socket.send(JSON.stringify({ id, method, params }));
        return new Promise((done, fail) => this.calls.set(id, { done, fail }));
    }

    async js(expression) {
        const r = await this.send('Runtime.evaluate', { expression, awaitPromise: true, returnByValue: true });
        if (r.exceptionDetails) throw new Error(r.exceptionDetails.exception?.description || r.exceptionDetails.text);
        return r.result.value;
    }

    async state() {
        const text = await this.js('typeof Module !== "undefined" && Module._test_state && testFrames > 0 ? Module.UTF8ToString(Module._test_state()) : ""');
        return text ? JSON.parse(text) : { screen: 'starting', units: [] };
    }

    // Waits until test(state) is true. Never waits for a fixed time: the machine may be busy.
    async until(what, test, seconds = 30) {
        const end = Date.now() + seconds * 1000;
        for (;;) {
            if (this.errors.length) throw new Error(this.errors[0]);
            const s = await this.state();
            if (test(s)) {
                fs.appendFileSync(path.join(OUT, this.name + '.times'), `${((Date.now() - this.start) / 1000).toFixed(1)} s: ${what}\n`);
                return s;
            }
            if (Date.now() > end) {
                await this.picture('failed');
                const { units, ...rest } = s;
                throw new Error(`timeout: ${what} (${JSON.stringify(rest)}, ${units.length} units)`);
            }
            await sleep(100);
        }
    }

    // Milliseconds for each step of the game, by part; see mac/state.cpp
    async measure(seconds = 3) {
        await this.js('Module._test_measure()');
        const fps = await this.fps(seconds);
        const times = JSON.parse(await this.js('Module.UTF8ToString(Module._test_times())'));
        return { fps, ...times, speed: +(times.steps / seconds).toFixed(1) };
    }

    async frames(n) {
        const start = await this.js('testFrames');
        for (let i = 0; i < 600; ++i) {
            if (await this.js('testFrames') >= start + n) return;
            await sleep(30);
        }
        await this.picture('failed');
        throw new Error('the picture stands still');
    }

    async fps(seconds = 3) {
        const [n, t] = await this.js(`(async () => { const n = testFrames, t = performance.now();
            await new Promise(r => setTimeout(r, ${seconds * 1000})); return [testFrames - n, performance.now() - t]; })()`);
        return +(n / t * 1000).toFixed(1);
    }

    async key(key, code) {
        for (const type of ['rawKeyDown', 'keyUp']) {
            await this.send('Input.dispatchKeyEvent', { type, key, code: key, windowsVirtualKeyCode: code });
            await sleep(150);    // videos and loading have no regular frames
        }
    }

    // Position in pixels of the game's picture. A negative x counts from the right border.
    async mouse(type, x, y, buttons = 0) {
        const s = await this.state();
        const scale = Math.min(this.width / s.width, this.height / s.height);
        if (x < 0) x += s.width;
        this.at = { x: (this.width - s.width * scale) / 2 + x * scale, y: (this.height - s.height * scale) / 2 + y * scale };
        await this.send('Input.dispatchMouseEvent', {
            type, buttons, button: type === 'mouseMoved' ? 'none' : 'left', clickCount: type === 'mouseMoved' ? 0 : 1, ...this.at,
        });
        await this.frames(5);
    }

    // Hold the right button and move in steps, which scrolls the map
    async drag(x, y, steps, left = false, watch = null) {
        await this.mouse('mouseMoved', x, y);
        const held = left ? 1 : 2, name = left ? 'left' : 'right';
        const send = (type, buttons, button) => this.send('Input.dispatchMouseEvent', { type, buttons, button, clickCount: type === 'mouseMoved' ? 0 : 1, ...this.at });
        await send('mousePressed', held, name);
        await this.frames(5);
        for (const [dx, dy] of steps) {
            this.at = { x: this.at.x + dx, y: this.at.y + dy };
            await send('mouseMoved', held, name);
            await this.frames(2);
            if (watch) await watch();
        }
        await this.frames(5);
        await send('mouseReleased', 0, name);
        await this.frames(5);
    }

    async click(x, y) {
        await this.mouse('mouseMoved', x, y);
        await this.mouse('mousePressed', x, y, 1);
        await this.mouse('mouseReleased', x, y);
    }

    // Turn the wheel where the mouse is, one step after the other, positive is up
    async wheel(steps) {
        const at = this.at ?? { x: 0, y: 0 };
        for (let i = 0; i < Math.abs(steps); ++i) {
            await this.send('Input.dispatchMouseEvent', { type: 'mouseWheel', ...at, deltaX: 0, deltaY: steps > 0 ? -100 : 100 });
            await this.frames(3);
        }
    }

    // Position in the 640x480 of a menu, which is in the middle of a wide picture
    async menu(x, y) {
        const s = await this.state();
        await this.click(x + (s.width - 640) / 2, y);
    }

    save(name, data) { fs.writeFileSync(path.join(OUT, `${this.name}-${name}.png`), Buffer.from(data, 'base64')); }

    async picture(name) {
        const { data } = await this.send('Page.captureScreenshot', { format: 'png' });
        this.save(name, data);
        return data;
    }

    // Compares the screen with mac/test/reference/<name>.png. Allowed: 2 % of the picture clearly different.
    async compare(name, allowed = 2) {
        await this.mouse('mouseMoved', 2, 470);
        const file = path.join(REFERENCE, name + '.png'), now = await this.picture(name);
        const [small, share] = await this.js(`(async () => {
            const load = async data => { const i = new Image(); i.src = 'data:image/png;base64,' + data; await i.decode();
                const c = document.createElement('canvas'); c.width = 320; c.height = Math.round(320 * i.height / i.width);
                const x = c.getContext('2d'); x.imageSmoothingQuality = 'high'; x.drawImage(i, 0, 0, c.width, c.height);
                return [c, x.getImageData(0, 0, c.width, c.height).data]; };
            const [canvas, a] = await load(${JSON.stringify(now)}), old = ${JSON.stringify(
                !update && fs.existsSync(file) ? fs.readFileSync(file, 'base64') : '')};
            let different = 0;
            if (old) { const b = (await load(old))[1]; if (a.length !== b.length) different = a.length / 4;
                else for (let i = 0; i < a.length; i += 4)
                    different += Math.max(Math.abs(a[i] - b[i]), Math.abs(a[i + 1] - b[i + 1]), Math.abs(a[i + 2] - b[i + 2])) > 40; }
            return [canvas.toDataURL('image/png').split(',')[1], old ? different / a.length * 400 : -1]; })()`);
        if (share < 0) {
            check(update, `no reference picture ${name}.png, make it with --update`);
            fs.mkdirSync(REFERENCE, { recursive: true });
            fs.writeFileSync(file, Buffer.from(small, 'base64'));
            return this.note(`${name}: new reference`);
        }
        this.note(`${name}: ${share.toFixed(1)} % different`);
        check(share <= allowed, `${name} looks different from the reference: ${share.toFixed(1)} % of the picture`);
    }

    // Black lines one or two pixels wide with something brighter on both sides: gaps between the parts the picture is put together from.
    async blackLines(name) {
        const data = await this.picture(name);
        return this.js(`(async () => { const i = new Image(); i.src = 'data:image/png;base64,${data}'; await i.decode();
            const c = document.createElement('canvas'); c.width = i.width; c.height = i.height; const x = c.getContext('2d');
            x.drawImage(i, 0, 0); const w = c.width, h = c.height, d = x.getImageData(0, 0, w, h).data; let lines = 0;
            const light = (a, b) => { const p = (b * w + a) * 4; return d[p] + d[p + 1] + d[p + 2]; };
            const thin = (a, b, dx, dy) => light(a, b) < 12 && light(a - 2 * dx, b - 2 * dy) > 60 && light(a + 2 * dx, b + 2 * dy) > 60;
            for (const [dx, dy] of [[1, 0], [0, 1]]) for (let q = 4; q < (dx ? w * .9 : h) - 4; ++q) for (let r = 4, run = 0; r < (dx ? h : w * .9) - 4; ++r) {
                run = thin(dx ? q : r, dx ? r : q, dx, dy) ? run + 1 : 0; if (run === 14) ++lines; }
            return lines; })()`);
    }

    // Share of the picture that is finer than the original pixels, in percent: high with HD art, low without. For a doubled picture.
    async detail() {
        const data = await this.picture('detail');
        return this.js(`(async () => { const i = new Image(); i.src = 'data:image/png;base64,${data}'; await i.decode();
            const c = document.createElement('canvas'); c.width = i.width; c.height = i.height; const x = c.getContext('2d');
            x.drawImage(i, 0, 0); const d = x.getImageData(0, 0, c.width, c.height).data; let fine = 0, all = 0;
            for (let py = 200; py < 760; py += 2) for (let px = 100; px < 1000; px += 2) { const p = (py * c.width + px) * 4;
                ++all; fine += Math.abs(d[p] - d[p + 4]) + Math.abs(d[p] - d[p + c.width * 4]) > 4; }
            return Math.round(fine / all * 100); })()`);
    }

    // Address 0 is ordinary memory in WebAssembly: writing through a null pointer passes here, but crashes on Windows. Nothing belongs below 1024.
    async checkAddressZero() {
        const found = await this.js('Array.from(Module._test_low_memory ? Module.UTF8ToString(Module._test_low_memory()).split(" ").filter(Boolean) : ["not checked"])');
        check(!found.length, `written through a null pointer, at ${found.join(', ')}`);
    }

    note(text) { (this.notes ??= []).push(text); }

    async close() {
        await fetch(`${devtools}/json/close/${this.target}`);
        this.socket.close();
    }

    // ----- steps used by several scenarios

    async mainMenu() {
        for (let i = 0; i < 12; ++i) {    // Escape skips the videos, but would quit the game in the main menu
            const s = await this.until(`press ${i}`, s => s.screen !== 'starting');
            if (s.screen === 'menu') break;
            await this.key('Escape', 27);
            await sleep(1000);
        }
        await this.until('main menu', s => s.screen === 'menu');
        await this.frames(60);
    }
}

async function main() {
    if (args.includes('--list')) return Object.entries(scenarios).forEach(([n, s]) => console.log(n.padEnd(12), s.about + (s.slow ? ' (only when named)' : '')));
    for (const n of wanted) check(scenarios[n], `no scenario ${n}, see --list`);
    fs.rmSync(OUT, { recursive: true, force: true });
    fs.mkdirSync(OUT, { recursive: true });

    // the game files without HD/
    const plain = path.join(tmp, 'plain');
    fs.mkdirSync(plain);
    for (const f of fs.readdirSync(DATA)) if (f !== 'HD') fs.symlinkSync(path.join(DATA, f), path.join(plain, f));
    await startChrome();

    const results = [], todo = Object.entries(scenarios).filter(([name, s]) => wanted.length ? wanted.includes(name) : !s.slow);
    const play = async ([name, s]) => {
        const start = Date.now(), saves = path.join(tmp, 'saves-' + name);
        let game, error = '';
        try {
            const port = await serve(s.withoutHd ? plain : DATA, saves);
            game = await Game.open(name, port, s);
            await s.run(game);
            await game.checkAddressZero();
            check(!game.errors.length, game.errors[0]);
        } catch (e) {
            error = e.message;
            try { await game?.picture('failed'); } catch { /* the page may be gone */ }
        }
        for (const row of game?.table ?? []) console.log(row);
        if (game?.table) fs.writeFileSync(path.join(OUT, name + '.txt'), game.table.join('\n') + '\n');
        const line = `${error ? 'FAILED' : 'ok    '} ${name.padEnd(12)} ${Math.round((Date.now() - start) / 1000)} s  ${(game?.notes ?? []).join('; ')}${error ? '\n       ' + error : ''}`;
        console.log(line);
        results.push(line);
        if (game) fs.writeFileSync(path.join(OUT, name + '.log'), game.log.join('\n'));
        await game?.close().catch(() => {});
    };
    // several at the same time: they do not depend on each other
    await Promise.all(Array.from({ length: JOBS }, async () => {
        while (todo.length) await play(todo.shift());
    }));
    fs.writeFileSync(path.join(OUT, 'report.txt'), results.join('\n') + '\n');
    const failed = results.filter(r => r.startsWith('FAILED')).length;
    console.log(failed ? `${failed} of ${results.length} failed, pictures in build-mac/test/` : `all ${results.length} passed`);
    process.exitCode = failed ? 1 : 0;
}

function cleanUp() {
    for (const c of children.splice(0)) c.kill();
}

function removeTemporary() {
    fs.rmSync(tmp, { recursive: true, force: true, maxRetries: 5, retryDelay: 200 });
}
for (const signal of ['SIGINT', 'SIGTERM']) process.on(signal, async () => { cleanUp(); await sleep(500); removeTemporary(); process.exit(1); });
try {
    await main();
} catch (e) {
    console.error(e.message);
    process.exitCode = 1;
} finally {
    cleanUp();
    await sleep(500);
    removeTemporary();
}
