// The debug panel of the browser build: http://localhost:8765/debug/
// Goes straight into a level, changes the speed, production and upgrades, puts units, buildings and oil on the map, destroys them, and compares with the original art.
// Uses the functions of mac/state.cpp.
(() => {
  const UNITS = {
    '幸存者步兵': { 0: '步枪兵', 4: '特警', 2: '喷火兵', 14: '火箭筒兵', 16: '狙击手', 6: '爆破兵', 10: '破坏者', 12: '技师', 18: '将军' },
    '幸存者车辆': { 28: '四驱皮卡', 26: '越野摩托', 30: '全地形车', 32: '喷火全地形车', 38: '机炮坦克', 34: '蟒蛇坦克', 36: '弹幕战车', 23: '油罐车', 21: '移动钻井车', 40: '移动前哨站', 44: '轰炸机' },
    '幸存者建筑': { 58: '前哨站', 60: '机械车间', 48: '发电站', 65: '研究所', 63: '维修站', 50: '拘留所', 52: '警戒塔', 54: '加农炮塔', 56: '导弹阵地', 46: '钻井台' },
    '进化者步兵': { 1: '狂战士', 5: '霰弹枪手', 3: '纵火狂', 7: '暴徒', 15: '巴祖卡炮手', 17: '疯狂哈里', 11: '捣乱者', 13: '机械师', 19: '军阀' },
    '进化者车辆和巨兽': { 27: '恐狼', 29: '边三轮摩托', 31: '怪兽卡车', 33: '巨蝎', 35: '战争乳齿象', 37: '巨型甲虫', 39: '导弹蟹', 24: '油罐车', 22: '移动钻井车', 41: '氏族大厅马车', 43: '雷霆黄蜂' },
    '进化者建筑': { 59: '氏族大厅', 61: '铁匠铺', 62: '野兽围栏', 49: '发电站', 66: '炼金大厅', 64: '兽栏', 51: '囚笼', 53: '机枪巢', 55: '霰弹炮塔', 57: '旋转炮', 47: '钻井台' },
    '中立': { 67: '科技地堡', 68: '小屋' },
  };
  const OIL = { '富矿': 100000, '普通': 40000, '快枯竭': 4000, '枯竭': 0 };
  const KAOS = { 16: '中央油田', 17: '猎人谷', 18: '北京中轴线', 19: '平壤大同江', 20: '迪拜海岸', 21: '东京湾', 22: '塞纳河畔' };
  const two = n => String(n).padStart(2, '0'), range = (a, b) => Array.from({ length: b - a + 1 }, (_, i) => a + i);
  const LEVELS = [    // the order of levels[] in src/_unsorted_data.cpp
    ['混战地图', range(1, 22).map(n => [n < 19 ? 29 + n : n + 49, `mlti_${two(n)}`, `${n} ${KAOS[n] ?? ''}`])],
    ['幸存者战役', range(1, 25).map(n => [n < 16 ? n - 1 : n + 32, `surv_${two(n)}`, `第 ${n} 关`])],
    ['进化者战役', range(1, 25).map(n => [n < 16 ? n + 14 : n + 42, `mute_${two(n)}`, `第 ${n} 关`])],
  ];

  document.head.insertAdjacentHTML('beforeend', `<style>
    #debug { position: fixed; left: 0; top: 0; max-height: 100vh; width: 236px; box-sizing: border-box; overflow: auto; padding: 8px 10px; z-index: 9;
      background: rgba(24, 20, 16, .9); color: #e8dcc4; font: 13px/1.5 system-ui, sans-serif; border-right: 1px solid #6b5638; user-select: none; }
    #debug.closed { width: auto; } #debug.closed > :not(header) { display: none; }
    #debug header { display: flex; justify-content: space-between; gap: 12px; font-weight: 600; cursor: pointer; }
    #debug h4 { margin: 10px 0 4px; font-size: 13px; color: #f0a040; } #debug select { width: 100%; margin-bottom: 4px; }
    #debug select, #debug button { font: inherit; color: inherit; background: #3a3026; border: 1px solid #6b5638; border-radius: 4px; padding: 2px 7px; }
    #debug button { margin: 0 3px 4px 0; cursor: pointer; } #debug button:hover { background: #55452f; }
    #debug button.on { background: #b8651b; color: #fff; } #debug small { display: block; color: #b5a789; min-height: 1.5em; }
  </style>`);
  const box = document.createElement('div');
  box.id = 'debug';
  document.body.append(box);

  const canvas = Module.canvas, game = () => Module._test_state && JSON.parse(Module.UTF8ToString(Module._test_state()));
  const add = (parent, tag, text = '', set = {}) => {
    const e = Object.assign(document.createElement(tag), { textContent: text }, set);
    parent.append(e);
    return e;
  };
  const button = (text, run) => add(box, 'button', text, { onclick: run });
  let tool = null;    // { button, use(x, y, state) }: what a click on the map does
  const choose = (b, use) => {
    tool?.button.classList.remove('on');
    tool = tool?.button === b && !b.keep ? null : { button: b, use };
    tool?.button.classList.add('on');
  };
  const toolButton = (text, use) => { const b = button(text, () => choose(b, use)); return b; };

  const header = add(box, 'header', '');
  add(header, 'span', '调试面板');
  add(header, 'span', '收起 / 展开');
  header.onclick = () => box.classList.toggle('closed');
  const status = add(box, 'small', '游戏启动中…');

  add(box, 'h4', '地图');
  const levels = add(box, 'select'), current = new URLSearchParams(location.search).get('OPENKKND_LEVEL');
  for (const [title, list] of LEVELS) {
    const group = add(levels, 'optgroup', '', { label: title });
    for (const [index, file, name] of list) {
      const o = add(group, 'option', name, { value: index });
      fetch(`../data/HD/${file}.hdm`, { method: 'HEAD' }).then(r => { o.textContent += r.ok ? '（高清）' : '（原版画面）'; }).catch(() => {});
    }
  }
  if (current !== null) levels.value = current;
  const enter = faction => { location.search = `?OPENKKND_LEVEL=${levels.value}&OPENKKND_FACTION=${faction}`; };
  button('用幸存者进入', () => enter(0));
  button('用进化者进入', () => enter(1));
  add(box, 'small', '战役的阵营由关卡决定');

  add(box, 'h4', '修改器');
  const speeds = [[50, '½×'], [100, '1×'], [200, '2×'], [400, '4×'], [800, '8×']].map(([percent, name]) => {
    const b = button(name, () => {
      Module._test_set_speed(percent);
      speeds.forEach(o => o.classList.toggle('on', o === b));
    });
    b.title = '游戏速度，游戏里按 F7';
    b.percent = percent;
    return b;
  });
  speeds[1].classList.add('on');
  const toggle = (text, title, set) => {
    const b = button(text, () => set(b.classList.toggle('on') ? 1 : 0));
    b.title = title;
    return b;
  };
  box.append(document.createElement('br'));
  const instant = toggle('一键生产', 'F8：下单的兵、车辆、建筑和研究马上完成，不花石油', on => Module._test_instant_production(on));
  const upgrades = toggle('无限升级', 'F9：我方建筑升到最高级，单位升到最高军衔，新造的也一样', on => Module._test_all_upgrades(on));
  add(box, 'small', '只对我方有效，再点一次关闭。游戏里也可以按 F6 去黑雾、F7 变速、F8 一键生产、F9 无限升级');

  add(box, 'h4', '放单位和建筑');
  const units = add(box, 'select');
  for (const [title, list] of Object.entries(UNITS)) {
    const group = add(units, 'optgroup', '', { label: title });
    for (const [id, name] of Object.entries(list)) add(group, 'option', name, { value: id });
  }
  const side = add(box, 'select');
  add(side, 'option', '我方', { value: 'own' });
  add(side, 'option', '敌方', { value: 'enemy' });
  const sideOf = s => side.value === 'own' ? s.side : s.units.find(u => u.enemy && u.side)?.side ?? 3 - s.side;
  const place = (x, y, s) => Module._test_spawn(+units.value, sideOf(s), x, y);
  const put = toolButton('点地图放置', place);
  units.onchange = () => { units.blur(); if (tool?.button !== put) choose(put, place); };
  side.onchange = () => side.blur();
  button('排列整类', () => {
    const s = game(), group = units.selectedOptions[0].parentElement, building = group.label.includes('建筑') || group.label === '中立';
    if (s?.screen !== 'level') return;
    const step = building ? 150 : 64, columns = Math.max(1, Math.floor((s.width - 330) / step));
    [...group.children].filter(o => !['46', '47'].includes(o.value)).forEach((o, i) =>    // rigs need oil
      Module._test_spawn(+o.value, sideOf(s), s.viewX + 220 + i % columns * step, s.viewY + 90 + Math.floor(i / columns) * step));
  });

  add(box, 'h4', '油井');
  for (const [name, amount] of Object.entries(OIL)) toolButton(name, (x, y, s) => {
    const near = s.oil.findIndex(o => Math.hypot(o.x - x, o.y - y) < 48);
    if (near >= 0) Module._test_set_oil(near, amount);
    else Module._test_add_oil(x, y, Math.max(amount, 1)), amount || setTimeout(() => Module._test_set_oil(0, 0), 300);
  });
  let next = -1;
  button('看下一口', () => {
    const s = game();
    if (!s?.oil?.length) return;
    next = (next + 1) % s.oil.length;
    Module._test_look(Math.max(0, s.oil[next].x - s.width / 2), Math.max(0, s.oil[next].y - s.height / 2));
  });
  add(box, 'small', '选一种状态再点地图：点到油井就改它，点空地就新放一口');

  add(box, 'h4', '效果和画面');
  toolButton('点击摧毁', (x, y, s) => {
    const u = s.units.map(u => ({ ...u, d: Math.hypot(u.mapX - x, u.mapY - y) })).sort((a, b) => a.d - b.d)[0];
    if (u?.d < 60) Module._test_kill(u.id);
  });
  button('去掉黑雾', () => { const s = game(); if (s?.screen === 'level') Module._test_look(s.viewX, s.viewY); });
  button('加 10000 石油', () => Module._test_add_cash(10000));
  let original = false;
  const compare = button('看原版画面', () => {
    original = !original;
    Module._test_show_original(original ? 1 : 0);
    compare.classList.toggle('on', original);
  });
  add(box, 'small', '右键取消选中的工具');

  // a click with a tool is not for the game
  const at = (event, s) => {
    const r = canvas.getBoundingClientRect(), scale = Math.min(r.width / s.width, r.height / s.height);
    return [(event.clientX - r.left - (r.width - s.width * scale) / 2) / scale + s.viewX, (event.clientY - r.top - (r.height - s.height * scale) / 2) / scale + s.viewY].map(Math.round);
  };
  for (const type of ['mousedown', 'mouseup', 'click', 'contextmenu']) addEventListener(type, event => {
    if (!tool || event.target !== canvas) return;
    event.stopImmediatePropagation();
    if (type === 'contextmenu') { event.preventDefault(); choose(tool.button); }
    if (type !== 'mousedown' || event.button !== 0) return;
    const s = game();
    if (s?.screen === 'level') tool.use(...at(event, s), s);
  }, true);

  let frames = 0;
  const count = () => { ++frames; requestAnimationFrame(count); };
  count();
  setInterval(() => {
    const s = game(), fps = frames;
    frames = 0;
    if (!s) return;
    speeds.forEach(b => b.classList.toggle('on', b.percent === s.speed));    // the keys change them too
    instant.classList.toggle('on', s.instant);
    upgrades.classList.toggle('on', s.upgrades);
    status.textContent = s.screen === 'level' ? `${fps} fps · ${s.units.length} 个单位 · ${s.oil.length} 口油井 · 视野 ${s.viewX}, ${s.viewY}` : '选一张地图进入';
  }, 1000);
})();
