// SPDX-License-Identifier: AGPL-3.0-only
(() => {
  'use strict';
  // Capture the initial DOM before any controls or charts mutate it.
  const standalone = '<!doctype html>\n' + document.documentElement.outerHTML;
  const root = document.querySelector('#dqr-studio'),
    q = (s) => root.querySelector(s),
    all = (s) => [...root.querySelectorAll(s)];
  const put = (s, v) => (q(s).textContent = v ?? '—');
  const batch = (s, arr) => all(s).forEach((el, i) => (el.textContent = arr[i] ?? '—'));
  const isNum = (n) =>
    (typeof n === 'number' || (typeof n === 'string' && n.trim() !== '')) && Number.isFinite(Number(n));
  const fmt = (n, d = 0, unit = '') =>
    isNum(n)
      ? Number(n).toLocaleString('en-US', {
          minimumFractionDigits: d,
          maximumFractionDigits: d,
          roundingMode: 'halfEven',
        }) + unit
      : '—';
  const join = (xs, sep = ' · ') => xs.filter((v) => v != null && v !== '' && v !== '—').join(sep) || '—';
  const latency = (n) => (n >= 0 ? fmt(n, 1) : '—');
  const ratio = (x, y) => (isNum(x) && isNum(y) && y > 0 ? x + ' / ' + y : '—');
  const defaults = { view: 'performance', measure: 'speed', suite: 'seq', mode: 'auto', short: false };
  const prefs = { ...defaults };
  const key = 'diskquality.display.v2';
  const groups = ['view', 'measure', 'suite'];
  const media = matchMedia('(prefers-color-scheme: dark)'),
    reduced = matchMedia('(prefers-reduced-motion: reduce)');
  // Each /r/ URL owns one immutable, already sanitized payload.
  const {
    data: raw,
    phases,
    pictures,
    publicCards,
    pngCards,
  } = JSON.parse(document.getElementById('payload').textContent);
  const report = { ...raw };
  const selected = raw.selected ?? {};
  for (const name of [
    'ioping',
    'matrix',
    'production',
    'concurrency',
    'sustained',
    'network',
    'ip_quality',
    'metadata',
    'lifetime',
  ]) {
    const flag = { production: 'prod', lifetime: 'meta', metadata: 'meta' }[name] || name;
    if (flag in selected && !selected[flag]) report[name] = null;
  }
  for (const name of ['matrix', 'production', 'concurrency'])
    report[name] = (report[name] || []).filter((job) => job.name && !job.error);
  const suites = makeSuites(report);

  try {
    const saved = JSON.parse(localStorage.getItem(key));
    if (saved) {
      for (const k of groups)
        if (all('[data-' + k + ']').some((b) => b.dataset[k] === saved[k])) prefs[k] = saved[k];
      if (['dark', 'light', 'auto'].includes(saved.mode)) prefs.mode = saved.mode;
      prefs.short = saved.short === true;
    }
  } catch {}
  function theme() {
    const dark = prefs.mode === 'auto' ? media.matches : prefs.mode === 'dark';
    document.documentElement.style.colorScheme = dark ? 'dark' : 'light';
    q('.dq-sun').style.display = dark ? '' : 'none';
    q('.dq-moon').style.display = dark ? 'none' : '';
    q('.dq-mode').setAttribute('aria-label', dark ? '切换至浅色' : '切换至深色');
  }
  function motion(el) {
    if (el && !reduced.matches)
      el.animate(
        [
          { opacity: 0.55, transform: 'translateY(5px)' },
          { opacity: 1, transform: 'none' },
        ],
        { duration: 320, easing: 'ease-out' },
      );
  }
  function select(k) {
    for (const name of groups)
      for (const b of all('[data-' + name + ']'))
        b.setAttribute('aria-pressed', String(b.dataset[name] === prefs[name]));
    for (const el of all('.dq-panel')) el.hidden = el.id !== 'dq-' + prefs.view;
    q('.dq-full').hidden = prefs.short;
    q('.dq-shareline').hidden = !prefs.short;
    q('.dq-switch').setAttribute('aria-pressed', String(prefs.short));
    put('.dq-switch span', prefs.short ? '完整' : '精简');
    if (k === 'view' || k === 'short') motion(q(prefs.short ? '.dq-shareline' : '#dq-' + prefs.view));
    if (k === 'measure') chart();
    if (k === 'suite') {
      table();
      motion(q('.dq-fiobody'));
    }
    if (k === 'mode') theme();
    try {
      localStorage.setItem(key, JSON.stringify(prefs));
    } catch {}
  }
  for (const k of groups)
    for (const b of all('[data-' + k + ']'))
      b.onclick = () => {
        prefs[k] = b.dataset[k];
        select(k);
      };
  q('.dq-switch').onclick = () => {
    prefs.short = !prefs.short;
    select('short');
  };
  q('.dq-mode').onclick = () => {
    prefs.mode = document.documentElement.style.colorScheme === 'dark' ? 'light' : 'dark';
    select('mode');
  };
  media.addEventListener('change', theme);
  function chart() {
    const wait = prefs.measure === 'wait',
      field = wait ? 'w_await' : 'w_mb',
      unit = wait ? 'ms' : 'MB/s';
    const timeline = report.sustained?.timeline || [];
    const plot = q('.dq-plot'),
      labels = q('.dq-x');
    q('.plot-scroll').style.setProperty(
      '--plot-min',
      timeline.length > 5 ? timeline.length * 67 + 'px' : '0',
    );

    put('.dq-unit', unit);
    plot.replaceChildren();
    labels.replaceChildren();
    if (!timeline.length) {
      plot.textContent = '暂无采样';
      plot.style.gridTemplateColumns = '1fr';
      plot.setAttribute('aria-label', '无采样');
      return;
    }
    const grid = document.createElement('div');
    grid.className = 'dq-grid';
    for (let i = 0; i < 5; i++) grid.append(document.createElement('i'));
    plot.append(grid);
    const ceiling = Math.max(0.001, ...timeline.map((t) => (isNum(t[field]) ? +t[field] : 0))) * 1.28;

    plot.style.gridTemplateColumns = labels.style.gridTemplateColumns =
      'repeat(' + timeline.length + ',minmax(0,1fr))';
    let desc = [];
    timeline.forEach((t, i) => {
      const val = t[field],
        bar = document.createElement('div'),
        tag = document.createElement('b'),
        tick = document.createElement('span');
      const printed = fmt(val, wait ? 2 : 1),
        minute = t.min ?? i + 1;
      bar.className = 'dq-bar';
      if (phases[i] === false) bar.dataset.kind = 'mix';
      bar.style.height = (isNum(val) ? Math.max(0, (+val / ceiling) * 100) : 0) + '%';
      bar.style.setProperty('--delay', Math.min(180, i * 35) + 'ms');
      const short = isNum(t.sample_seconds) && t.sample_seconds < 59.9;
      const duration = short ? t.sample_seconds + ' 秒' : '第 ' + minute + ' 分钟';
      bar.title = (phases[i] ? '顺序写入' : '随机混合') + ' · ' + duration + ' · ' + printed + ' ' + unit;
      desc.push(bar.title);
      tag.textContent = printed;
      tick.textContent = short ? duration : '第 ' + minute + ' 分';
      bar.append(tag);
      plot.append(bar);
      labels.append(tick);
    });
    plot.setAttribute('aria-label', desc.join('，'));
  }
  function ioDirections(job, name) {
    const rows = [];
    for (const dir of ['r', 'w']) {
      const rate = job[dir + '_bw_mbs'],
        ops = job[dir + '_iops'];
      if (rate > 0 || ops > 0)
        rows.push([
          name,
          dir === 'r' ? '读取' : '写入',
          rate,
          ops,
          job[dir + '_p99_ms'],
          job[dir + '_p95_ms'],
        ]);
    }
    return rows;
  }
  function makeSuites(d) {
    const grid = { seq: [], rand: [], prod: [], pt: [] };
    const known = {
      SEQ128K_50_50: '128 KiB 50/50',
      BUF1M_50_50: 'Buf 1 MiB 50/50',
      RND8K_70_30: '8 KiB 70/30',
      RND16K_70_30: '16 KiB 70/30',
      OLTP_8K_Q32: 'OLTP 8 KiB Q32',
      WEB_16K_Q8: 'Web 16 KiB Q8',
      WAL_4K_FSYNC1: 'WAL 4 KiB fsync/1',
      CONG_4K_FSYNC4: '随机 4 KiB fsync/4',
      PT_SEED_16K_32T: '做种 16 KiB',
      PT_HASH_256K_16T: '校验 256 KiB',
      BACKUP_64K_16T: '备份 64 KiB',
      BURST_4K_32T: '突发 4 KiB',
    };
    for (const k of ['matrix', 'production', 'concurrency'])
      for (const x of d[k] || []) {
        const id = String(x.name || '');
        const group =
          k === 'production' ? 'prod' : k === 'concurrency' ? 'pt' : id.startsWith('RND') ? 'rand' : 'seq';
        const name = Object.hasOwn(known, id)
          ? known[id]
          : id.replace(/^SEQ1M_[RW]_/, '1 MiB ').replace(/^RND4K_[RW]_/, '4 KiB ');
        grid[group].push(...ioDirections(x, name));
      }
    return grid;
  }
  function table() {
    const body = q('.dq-fiobody');
    body.replaceChildren();
    const rows = suites[prefs.suite];
    for (const [name, dir, rate, ops, lat] of rows) {
      const row = body.insertRow(),
        cell = row.insertCell();
      cell.textContent = name;
      const sub = document.createElement('span');
      sub.textContent = dir;
      cell.append(sub);
      for (const n of [fmt(rate, 2), fmt(ops), fmt(lat, 2)]) row.insertCell().textContent = n;
    }
    if (!rows.length) body.insertRow().insertCell().textContent = '未测试';
  }
  function render(d) {
    const h = d.topology,
      p = d.plan ?? {},
      s = d.disk_score ?? {},
      i = d.ip_quality ?? {},
      g = d.geekbench ?? {},
      l = d.lifetime ?? {},
      u = d.sustained ?? {};
    q('#sample').hidden = d.sample_preview !== true;
    const gb = (n) => fmt(n, 1, ' GB');
    put('.dq-ip', String(h.masked_ip || '').includes('*') ? h.masked_ip : '—');
    put(
      '#host',
      join([h.virt?.split(' ')[0].toUpperCase(), h.effective_media, gb(p.disk_total_gb)], '  ·  '),
    );
    put('.dq-number', fmt(s.score, 1));
    // The target can exceed the file used after the capacity and time caps.
    const file = selected.sustained === false ? null : (p.stress_effective_gb ?? p.stress_file_gb);
    const percent = isNum(file) && p.disk_total_gb > 0 ? (100 * file) / p.disk_total_gb : null;
    const share =
      percent === null
        ? '—'
        : Number(percent).toLocaleString('en-US', { maximumFractionDigits: percent < 1 ? 2 : 1 }) + '%';
    put(
      '.facts',
      isNum(file)
        ? join(['压测文件 ' + fmt(file, 2, ' GB'), percent === null ? null : '容量占比 ' + share])
        : '',
    );
    const sec = Math.round(d.elapsed_min * 60);
    put(
      '.dq-navtime',
      isNum(d.elapsed_min) ? '测试用时 ' + Math.floor(sec / 60) + ' 分 ' + (sec % 60) + ' 秒' : '',
    );
    // Latency can come from FIO even when the ioping module was skipped.
    const keys = ['s_seq', 's_4k', 's_conc', 's_meta', 's_lat', 's_sust'];
    all('.dq-dim').forEach((el, n) => {
      const v = s[keys[n]];
      el.querySelector('b').textContent = fmt(v);
      el.querySelector('i').style.width = (isNum(v) ? Math.min(100, Math.max(0, +v)) : 0) + '%';
    });
    const matrix = d.matrix || [];
    all('.dq-val').forEach((el, n) => {
      const row = matrix.find(
        (m) => m.name === ['SEQ1M_R_Q32', 'SEQ1M_W_Q32', 'RND4K_R_Q64', 'RND4K_W_Q64'][n],
      );
      const v = row?.[['r_bw_mbs', 'w_bw_mbs', 'r_iops', 'w_iops'][n]];
      const unit = el.querySelector('small');
      unit.hidden = !isNum(v);
      el.replaceChildren(document.createTextNode(fmt(v, n < 2 ? 1 : 0)), unit);
    });
    const retention = fmt(u.summary?.retention_pct, 1, '%'),
      risk = fmt(i.composite_risk, 1),
      overselling = fmt(d.overselling?.score, 1);
    batch('#dq-performance .dq-summary b', [
      retention,
      fmt(u.seq_write?.w_bw_mbs, 1, ' MB/s'),
      fmt(u.seq_write?.w_p99_ms, 1, ' ms'),
      overselling,
    ]);
    batch('.dq-shareline b', [
      retention,
      overselling,
      isNum(g.single_core) || isNum(g.multi_core) ? fmt(g.single_core) + ' / ' + fmt(g.multi_core) : '—',
      risk,
    ]);
    batch('#dq-net .dq-summary b', [
      risk,
      ratio(i.passed_count, i.total_probes),
      ratio(i.dnsbl_hits?.length, i.dnsbl_checked),
      i.port25_open == null ? '—' : i.port25_open ? '开放' : '未开放',
    ]);
    const os = String(h.os || '').match(/^(.*?)\s+(\d+\.\d+\.\S+)$/);
    const cores = h.cpu_cores ? h.cpu_cores + (h.virtualized === false ? ' 核' : ' vCPU') : '';
    const cpu = String(h.cpu_model || '—').replace(/ \d+-Core Processor$/, '');
    batch('.dq-specs dd', [
      cpu,
      join([h.virt, cores, h.arch]),
      String(h.mem || '—').split(' (')[0],
      os?.[1] || h.os,
      os?.[2],
      fmt(g.single_core),
      fmt(g.multi_core),
      h.disk_model,
      join([h.mount_dev, h.fs_type]),
      isNum(p.disk_avail_gb) && isNum(p.disk_total_gb)
        ? fmt(p.disk_avail_gb, 1) + ' / ' + gb(p.disk_total_gb)
        : '—',
      l.lifetime_writes,
      l.smart_available == null ? '—' : l.smart_available ? '可用' : '不可用',
      join([fmt(file, 2, ' GB'), share]),
      join([p.ioengine, p.direct != null ? 'direct=' + p.direct : null]),
    ]);
    put('.dq-specs section:first-child h2:last-of-type', g.version || 'Geekbench');
    q('.dq-shareline div:nth-child(3) span').textContent = (g.version || 'Geekbench') + ' 单核 / 多核';
    const hubs = q('.dq-hubbody');
    hubs.replaceChildren();
    const cities = {
      Frankfurt: '法兰克福',
      Amsterdam: '阿姆斯特丹',
      London: '伦敦',
      'New York': '纽约',
      'Los Angeles': '洛杉矶',
      Singapore: '新加坡',
      'Hong Kong': '香港',
      Tokyo: '东京',
    };
    for (const t of [...(d.network?.hubs || [])].sort(
      (a, b) => (a.avg >= 0 ? a.avg : Infinity) - (b.avg >= 0 ? b.avg : Infinity),
    )) {
      const row = hubs.insertRow(),
        city = String(t.hub || '—').split(' (')[0];
      for (const val of [
        cities[city] || city,
        latency(t.avg),
        latency(t.min),
        latency(t.max),
        isNum(t.loss) ? Number(t.loss) + '%' : '—',
      ])
        row.insertCell().textContent = val;
    }
    if (!hubs.rows.length) hubs.insertRow().insertCell().textContent = '未测试';
    put('.dq-end span', join(['DiskQuality', String(d.version || '').split(' ')[0]], ' '));
    put('.dq-timing', join([cpu, cores]));
    put('time', String(d.report_time || '—').replace(' (Taipei Time)', ' UTC+8'));
    const probes = i.probes || [];
    q('.probes').hidden = !probes.length;
    put('.probes summary b', i.unlock_score_display || '');
    for (const probe of probes) {
      const row = q('.probes tbody').insertRow();
      const status = probeStatus(probe);
      for (const val of [probe.service, status, probe.region, probe.code])
        row.insertCell().textContent = val ?? '—';
    }
    if (!suites[prefs.suite].length) prefs.suite = Object.keys(suites).find((k) => suites[k].length) || 'seq';
    table();
    chart();
  }
  function probeStatus(probe) {
    const state = probe.state ?? (probe.ok == null ? '' : probe.ok ? 'pass' : 'denied');
    return { pass: '放行', restricted: '受限', denied: '拒绝' }[state] || '—';
  }

  // A single card model keeps all three clipboard formats in sync.
  function exportCards(d) {
    const h = d.topology,
      p = d.plan || {},
      g = d.geekbench || {},
      l = d.lifetime || {},
      s = d.disk_score || {},
      u = d.sustained || {},
      i = d.ip_quality || {},
      n = d.network || {},
      m = d.metadata || {},
      a = d.ioping || {};
    const cards = [];
    function add(group, title, headers, rows) {
      if (rows.length) cards.push({ group, title, headers, rows });
    }
    function facts(group, title, rows) {
      add(
        group,
        title,
        ['项目', '数据'],
        rows.filter(([, v]) => v != null && v !== '' && v !== '—' && v !== 'N/A'),
      );
    }
    const gb = (x) => fmt(x, 2, ' GB');
    const flag = (x) => (x == null ? null : x ? '是' : '否');
    facts('概览', 'DiskQuality' + (d.sample_preview ? ' · 示例数据' : ''), [
      ['报告时间', String(d.report_time || '').replace(' (Taipei Time)', ' UTC+8')],
      ['脚本版本', d.version],
      ['IP', h.masked_ip],
      ['测试用时', fmt(d.elapsed_min, 2, ' 分钟')],
      ['硬盘综合评分', fmt(s.score, 1, ' / 100')],
      ['超售指数', fmt(d.overselling?.score, 1)],
      ['顺序读写', fmt(s.s_seq)],
      ['4K 随机', fmt(s.s_4k)],
      ['高并发', fmt(s.s_conc)],
      ['元数据', fmt(s.s_meta)],
      ['访问延迟', fmt(s.s_lat)],
      ['持续写入', fmt(s.s_sust)],
    ]);
    facts('概览', '主机环境', [
      ['处理器', h.cpu_model],
      ['逻辑核心', h.cpu_cores],
      ['频率', h.cpu_mhz],
      ['架构', h.arch],
      ['虚拟化', h.virt],
      ['系统与内核', h.os],
      ['内存', h.mem],
      ['交换空间', h.swap],
      ['负载', h.loadavg],
      [
        g.version || 'Geekbench',
        isNum(g.single_core) || isNum(g.multi_core)
          ? '单核 ' + fmt(g.single_core) + ' · 多核 ' + fmt(g.multi_core)
          : null,
      ],
      ['跑分链接', g.url],
    ]);
    facts('概览', '存储与测试条件', [
      ['设备', join([h.disk_model, h.mount_dev, h.fs_type])],
      ['识别介质', h.effective_media],
      ['总容量', gb(p.disk_total_gb)],
      ['可用容量', gb(p.disk_avail_gb)],
      ['扇区', h.sector],
      ['调度器', h.scheduler],
      ['写缓存', h.write_cache],
      ['TRIM', flag(h.trim_supported)],
      ['累计写入', l.lifetime_writes],
      ['SMART 可用', flag(l.smart_available)],
      ['通电时间', fmt(l.smart_power_on_hours, 0, ' h')],
      ['引擎', join([p.ioengine, p.direct != null ? 'direct=' + p.direct : null])],
      ['预算', fmt(p.budget_total_min, 2, ' 分钟')],
      ['矩阵文件', d.matrix.length ? gb(p.matrix_file_gb) : null],
    ]);
    const ioCols = ['负载', '方向', 'MB/s', 'IOPS', 'P95 ms', 'P99 ms'];
    const ioRow = ([name, dir, rate, ops, p99, p95]) => [
      name,
      dir,
      fmt(rate, 2),
      fmt(ops, 1),
      fmt(p95, 2),
      fmt(p99, 2),
    ];
    for (const [key, title] of Object.entries({
      seq: '顺序',
      rand: '随机',
      prod: '生产负载',
      pt: 'PT 与备份',
    }))
      add('磁盘性能', title, ioCols, suites[key].map(ioRow));
    const failed = [];
    for (const [key, flag] of [
      ['matrix', 'matrix'],
      ['production', 'prod'],
      ['concurrency', 'concurrency'],
    ]) {
      if (selected[flag] === false) continue;
      for (const row of raw[key] || []) if (row.error) failed.push([row.name, '测试失败']);
    }
    add('磁盘性能', '异常任务', ['负载', '状态'], failed);
    facts('磁盘性能', '访问延迟 · 最小 / 平均 / 最大 / 标准差', [
      [a.direct_seek_direct === false ? '缓存寻址' : '寻址', a.direct_seek],
      ['缓存读取', a.cached_read],
      ['同步写入', a.sync_write],
    ]);
    facts('磁盘性能', '元数据', [
      ['文件数量', fmt(m.files)],
      ...['create', 'stat', 'read', 'delete'].map((k) => [k, fmt(m[k + '_fps'], 1, ' 文件/秒')]),
    ]);
    if (d.sustained) {
      facts('持久压测', '持久压测', [
        ['顺写文件', gb(p.stress_effective_gb ?? p.stress_file_gb)],
        ['混合文件', gb(p.phase_b_size_gb)],
        ['顺写计划', fmt(p.sustained_seq_sec, 0, ' s')],
        ['混合计划', fmt(p.sustained_mix_sec, 0, ' s')],
        ['初始写入', fmt(u.summary?.initial_w_mb, 2, ' MB/s')],
        ['稳态写入', fmt(u.summary?.steady_w_mb, 2, ' MB/s')],
        ['稳态写入保留率', fmt(u.summary?.retention_pct, 1, '%')],
        ['顺序写入', u.seq_write?.error ? '未完成' : null],
        ['随机混合', u.rand_mixed?.error ? '未完成' : null],
      ]);
      const rows = [];
      for (const [job, title] of [
        [u.seq_write, '顺序'],
        [u.rand_mixed, '混合'],
      ])
        if (job && !job.error) rows.push(...ioDirections(job, title).map(ioRow));
      add('持久压测', '负载均值与延迟', ioCols, rows);
      add(
        '持久压测',
        '分段采样',
        ['序号', '阶段', '读 MB/s', '写 MB/s', '写等待 ms', '利用率'],
        (u.timeline || []).map((t, k) => [
          t.min ?? k + 1,
          (phases[k] ? '顺写' : '混合') +
            (t.sample_seconds < 59.9 && isNum(t.sample_seconds) ? ' ' + t.sample_seconds + 's' : ''),
          fmt(t.r_mb, 2),
          fmt(t.w_mb, 2),
          fmt(t.w_await, 2),
          fmt(t.util, 1, '%'),
        ]),
      );
    }
    add(
      '网络',
      'TCP 延迟',
      ['节点', '平均 ms', '最低 ms', '最高 ms', '丢包'],
      (n.hubs || []).map((t) => [t.hub, latency(t.avg), latency(t.min), latency(t.max), fmt(t.loss, 1, '%')]),
    );
    add(
      '网络',
      '下载',
      ['节点', 'MB/s', 'Mbps'],
      (n.downloads || []).map((t) => [t.name, fmt(t.mbs, 2), fmt(t.mbps, 1)]),
    );
    facts('IP 质量', 'IP 与平台检测', [
      ['网络', join([i.network_mode || h.network_mode, i.ip_family])],
      ['运营商', join([i.meta?.asn, i.meta?.org])],
      ['位置', i.meta?.location],
      ['类型', i.meta?.native_type],
      ['IP 风控指数', fmt(i.composite_risk, 1)],
      ['平台放行', ratio(i.passed_count, i.total_probes)],
      ['平台受限', i.restricted_count],
      ['平台拒绝', i.denied_count],
      ['平台加权分', i.unlock_score_display],
      ['DNSBL 命中', ratio(i.dnsbl_hits?.length, i.dnsbl_checked)],
      ['命中项', i.dnsbl_hits?.join('、')],
      ['跳过项', i.dnsbl_skipped?.join('、')],
      ['端口 25 开放', flag(i.port25_open)],
    ]);
    add(
      'IP 质量',
      '检测来源',
      ['来源', '分值'],
      (i.risk_sources || []).map((r) => [r.api, r.score]),
    );
    add(
      'IP 质量',
      '平台明细',
      ['平台', '状态', '区域', 'HTTP'],
      (i.probes || []).map((r) => [r.service, probeStatus(r), r.region, r.code]),
    );
    return cards;
  }

  // Only formatter-owned control codes and Markdown delimiters may reach the output.
  const cleanCell = (x) =>
    String(x ?? '—')
      .replace(/[\x00-\x1f\x7f-\x9f\u2028-\u202e\u2066-\u2069]/g, ' ')
      .replace(/\x60/g, 'ˋ')
      .trim() || '—';
  const columns = (s) =>
    Array.from(s).reduce(
      (sum, c) =>
        sum +
        (/[\u2e80-\u9fff\uac00-\ud7af\uf900-\ufaff\uff01-\uff60]|\p{Extended_Pictographic}/u.test(c) ? 2 : 1),
      0,
    );
  function cardText(card) {
    const rows = [card.headers, ...card.rows].map((row) => row.map(cleanCell));
    const widths = card.headers.map((_, k) => Math.max(...rows.map((row) => columns(row[k]))));
    const width = Math.min(
      80,
      Math.max(52, columns(card.title) + 5, widths.reduce((a, b) => a + b) + 2 * widths.length),
    );
    const lines = ['╭─ ' + card.title + ' ' + '─'.repeat(width - columns(card.title) - 4)];
    for (const [index, row] of rows.entries()) {
      if (!index && card.headers[0] === '项目') continue;
      const cells = row.map((x, k) => {
        const padding = ' '.repeat(widths[k] - columns(x));
        const value = x;
        return k && row.length > 2 ? padding + value : value + (k === row.length - 1 ? '' : padding);
      });
      lines.push('│ ' + cells.join('  '));
    }
    lines.push('╰' + '─'.repeat(width - 1));
    return lines.join('\n');
  }
  // A hosted report has stable SVG endpoints. Offline documents contain no external dependencies.
  const sourceURL =
    /^https?:$/.test(location.protocol) && /^\/r\/[\w-]{6,32}\/?$/.test(location.pathname)
      ? location.origin + location.pathname.replace(/\/$/, '')
      : '';
  const published =
    publicCards ||
    (sourceURL &&
    !location.hostname.endsWith('.chatgpt.site') &&
    !['localhost', '127.0.0.1', '[::1]'].includes(location.hostname)
      ? sourceURL
      : '');
  function exportReport(format) {
    if (format === 'text')
      return (
        exportCards(report)
          .map((c) => cardText(c))
          .join('\n\n') +
        (published ? '\n\nDiskQuality 报告：' + published : '') +
        '\n'
      );
    const tabs = format === 'nodeseek';
    if (published) {
      const blocks = pictures.map(({ title, key }) => {
        const path = publicCards ? '/' + key + '.png' : '/glass-' + key + (pngCards ? '.png' : '.svg');
        const img = '![DiskQuality · ' + title + '](' + published + path + ')';
        return tabs ? '::: tab-item ' + title + '\n' + img + '\n:::' : img;
      });
      return (
        (tabs ? ':::: tabs\n' + blocks.join('\n') + '\n::::' : blocks.join('\n\n')) +
        (publicCards ? '\n\n[查看全部图卡](' : '\n\n[打开交互报告](') +
        published +
        ')\n'
      );
    }
    // Local file URLs are private to the sender. Provide usable tables instead.
    const row = (cells) =>
      '| ' + cells.map((v) => cleanCell(v).replace(/([\\|*_<>[\]~])/g, '\\$1')).join(' | ') + ' |';
    const groups = new Map();
    for (const c of exportCards(report)) {
      if (!groups.has(c.group)) groups.set(c.group, []);
      groups
        .get(c.group)
        .push(
          ['## ' + c.title, '', row(c.headers), row(c.headers.map(() => '---')), ...c.rows.map(row)].join(
            '\n',
          ),
        );
    }
    const parts = Array.from(groups, ([title, blocks]) =>
      tabs ? '::: tab-item ' + title + '\n' + blocks.join('\n\n') + '\n:::' : blocks.join('\n\n'),
    );
    return (tabs ? ':::: tabs\n' + parts.join('\n') + '\n::::' : parts.join('\n\n')) + '\n';
  }

  function download(blob, name) {
    const file = document.createElement('a');
    file.href = URL.createObjectURL(blob);
    file.download = 'DiskQuality-' + name;
    file.click();
    setTimeout(() => URL.revokeObjectURL(file.href), 30000);
  }
  function setupGallery() {
    const dialog = q('#dq-gallery'),
      pages = q('#dq-pages'),
      img = q('#dq-image'),
      info = q('#dq-save-info'),
      save = q('#dq-png');
    const style = document.querySelector('style').textContent;
    const font = style
      .slice(0, style.indexOf('}', style.indexOf('@font-face')) + 1)
      .replaceAll('LXGW WenKai', 'WenKai');
    let active;
    function selectPage(item) {
      active = item;
      img.classList.remove('enlarged');
      for (const b of pages.children) b.setAttribute('aria-pressed', String(b.dataset.page === item.key));
      img.alt = item.title;
      const css = font.replaceAll('&', '&amp;').replaceAll('<', '&lt;').replaceAll('>', '&gt;');
      const svg = item.svg.replace('<defs>', () => '<defs><style>' + css + '</style>');
      img.src = 'data:image/svg+xml;charset=utf-8,' + encodeURIComponent(svg);
      info.textContent = '';
      q('.dq-scroll').scrollTo(0, 0);
      dialog.scrollTop = 0;
      motion(img);
    }
    for (const item of pictures) {
      const b = document.createElement('button');
      b.type = 'button';
      b.dataset.page = item.key;
      b.textContent = item.title;
      b.onclick = () => selectPage(item);
      pages.append(b);
    }
    function show() {
      q('#dq-choices').hidden = true;
      q('.dq-open').setAttribute('aria-expanded', 'false');
      dialog.showModal();
      dialog.focus({ preventScroll: true });
      selectPage(pictures[0]);
    }
    img.onclick = (event) => {
      const bounds = img.getBoundingClientRect();
      const x = (event.clientX - bounds.left) / bounds.width;
      const y = (event.clientY - bounds.top) / bounds.height;
      img.classList.toggle('enlarged');
      const next = img.getBoundingClientRect();
      q('.dq-scroll').scrollLeft += next.left + x * next.width - event.clientX;
      dialog.scrollTop += next.top + y * next.height - event.clientY;
    };
    q('.dq-see').onclick = show;
    q('#dq-close').onclick = () => dialog.close();
    dialog.onclose = () => q('.dq-open').focus();
    dialog.onclick = (e) => {
      if (e.target === dialog) dialog.close();
    };
    for (const b of all('[data-html]'))
      b.onclick = () => download(new Blob([standalone], { type: 'text/html;charset=utf-8' }), 'report.html');
    save.onclick = async () => {
      const item = active;
      save.disabled = true;
      try {
        await img.decode();
        if (active !== item) return;
        const canvas = document.createElement('canvas');
        const factor = Math.min(
          2,
          Math.sqrt(15000000 / (img.naturalWidth * img.naturalHeight)),
          15000 / img.naturalHeight,
        );
        if (factor < 1) throw Error('Large image');
        canvas.width = Math.round(img.naturalWidth * factor);
        canvas.height = Math.round(img.naturalHeight * factor);
        canvas.getContext('2d').drawImage(img, 0, 0, canvas.width, canvas.height);
        const blob = await new Promise((resolve) => canvas.toBlob(resolve, 'image/png'));
        if (!blob) throw Error('Canvas unavailable');
        download(blob, item.key + '.png');
      } catch {
        const picture = decodeURIComponent(img.src.split(',').slice(1).join(','));
        download(new Blob([picture], { type: 'image/svg+xml' }), active.key + '.svg');
        info.textContent = '浏览器无法生成此页 PNG，已改存高清 SVG';
      } finally {
        save.disabled = false;
      }
    };
    if (new URLSearchParams(location.search).get('view') === 'export') show();
  }

  function setupExport() {
    const toggle = q('.dq-open'),
      panel = q('#dq-choices'),
      field = panel.querySelector('textarea'),
      status = q('.dq-status');
    function open(show) {
      toggle.setAttribute('aria-expanded', String(show));
      panel.hidden = !show;
      field.hidden = true;
      status.textContent = '';
      if (show) motion(panel);
    }
    toggle.onclick = () => open(panel.hidden);
    document.addEventListener('click', (e) => {
      if (!panel.hidden && !q('.dq-export').contains(e.target)) open(false);
    });
    document.addEventListener('keydown', (e) => {
      if (e.key === 'Escape' && !panel.hidden) {
        open(false);
        toggle.focus();
      }
    });
    document.addEventListener('focusin', (e) => {
      if (!panel.hidden && !q('.dq-export').contains(e.target)) open(false);
    });
    for (const choice of all('.dq-choice')) {
      const format = choice.dataset.format,
        label = { text: '文本', nodeseek: 'NodeSeek', markdown: 'Markdown' }[format];
      const copy = choice.querySelector('button');
      copy.onclick = async () => {
        const content = exportReport(format);
        field.hidden = true;
        try {
          await navigator.clipboard.writeText(content);
        } catch {
          if (panel.hidden) return;
          field.value = content;
          field.hidden = false;
          field.focus();
          field.select();
          let copied = false;
          try {
            copied = document.execCommand('copy');
          } catch {}
          if (!copied) {
            status.textContent = '已选中内容，请手动复制';
            return;
          }
          field.hidden = true;
          copy.focus();
        }
        status.textContent =
          label + ' 已复制' + (format !== 'text' && !published ? ' · 无公开图源，已使用表格' : '');
      };
      const save = document.createElement('button');
      save.type = 'button';
      save.title = '下载' + label;
      save.setAttribute('aria-label', save.title);
      save.append(toggle.querySelector('svg').cloneNode(true));
      save.onclick = () =>
        download(
          new Blob([exportReport(format)], { type: 'text/plain;charset=utf-8' }),
          format + (format === 'text' ? '.txt' : '.md'),
        );
      choice.append(save);
    }
  }
  setupExport();

  theme();
  render(report);
  select();
  setupGallery();
  document.addEventListener('visibilitychange', () => root.classList.toggle('paused', document.hidden));
  let frame;
  root.addEventListener('pointermove', (e) => {
    if (reduced.matches || e.pointerType !== 'mouse' || frame) return;
    frame = requestAnimationFrame(() => {
      frame = 0;
      const box = root.getBoundingClientRect();
      const x = (e.clientX - box.left) / box.width - 0.5,
        y = (e.clientY - box.top) / box.height - 0.5;
      root.style.setProperty('--drift', x * 14 + 'px');
      root.style.setProperty('--lift', y * 9 + 'px');
      root.style.setProperty('--lx', e.clientX - box.left + 'px');
      root.style.setProperty('--ly', e.clientY - box.top + 'px');
    });
  });
  root.addEventListener('pointerleave', () => {
    root.style.setProperty('--drift', '0px');
    root.style.setProperty('--lift', '0px');
  });
})();
