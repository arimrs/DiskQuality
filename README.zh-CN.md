[English](README.md) | **简体中文**

<h1 align="center"><img src="assets/hero-banner.svg" alt="DiskQuality" width="1200"></h1>

<p align="center">
  <a href="https://github.com/arimrs/DiskQuality/releases/tag/v1.2.0"><kbd>v1.2.0</kbd></a>
  <a href="LICENSE"><kbd>GNU AGPL-3.0-only</kbd></a>
  <kbd>Python 3</kbd>
  <kbd>Linux Multi-Arch</kbd>
  <kbd>EN/ZH CLI</kbd>
</p>

DiskQuality 测量 Linux 服务器的顺序读写、随机 IOPS、延迟和持续写入表现，也可选测 CPU、网络和 IP 质量。终端支持中英文，网页报告使用中文。

[快速开始](#快速开始) · [下载离线交互示例](https://github.com/arimrs/DiskQuality/releases/download/v1.2.0/DiskQuality-v1.2.0-demo.html) · [自建报告服务](#自建在线报告服务端) · [更新日志](CHANGELOG.md)

## 快速开始

在已获授权的 Linux 主机上用 Bash 运行，需要 Python 3 和 curl。

```bash
bash <(curl -fsSL https://test.sakurado.top/run.sh) --lang zh
```

持久压测会实际写盘。默认 10 分钟是磁盘测试预算，整次运行可能更久。脚本会上传脱敏报告。支持的主机默认运行 Geekbench 6 并公开提交成绩，追加 `--gb skip` 可跳过该项。

<details>
<summary>命令行参数</summary>

- `-l, --lang <zh|en>`：预设简体中文或英文
- `-d, --dir <path>`：指定测评路径（root 默认 `/`，非 Root / 共享主机模式自动选取可写路径）
- `-m, --minutes <N>`：磁盘测评预算（分钟，默认 `10`）
- `-p, --profile <auto|dedicated|vds|vps|container>`：服务器架构调度模式（默认 `auto`，自动兼容独立服务器、VDS、KVM/Xen/VMware、LXC/OpenVZ/Docker 与多架构）
- `--gb <gb5|gb6|skip>`：指定 CPU 跑分版本（默认 `gb6` 完整单核/多核）
- `--skip-mount-prompt`：显示磁盘清单并保留默认目标
- `-y, --yes`：使用默认选项并跳过挂载提示
- `-h, --help`：查看命令帮助

</details>

## 网页报告

[下载示例 HTML](https://github.com/arimrs/DiskQuality/releases/download/v1.2.0/DiskQuality-v1.2.0-demo.html)，用浏览器离线打开即可体验完整和精简视图。下图使用模拟数据。选择「持久压测」中的「写入等待」，就能对照同一分钟的写入速度和等待时间。

![完整视图，显示顺序读写、随机 IOPS、六项评分和逐分钟写入速度](assets/report-v120.png)

<details>
<summary>查看深色精简视图</summary>

![深色精简视图，显示关键读写数据和稳态写入保留率](assets/compact-v120.png)

</details>

原网页和 SVG 地址继续有效。服务端读取原始记录生成新版报告，保留历史分数。旧版未记录的指标显示为「—」。稳态写入保留率至少需要两段完整的顺序写入分钟样本。

### 导出报告

| 需要 | 在「导出」中选择 | 结果 |
| --- | --- | --- |
| 保留交互 | 保存网页 | 单个 HTML 文件，离线可切换图表和明细 |
| 分享单项测试 | 预览图卡 → 下载本页 PNG | 按已测项目选择图卡，最多六张 |
| 嵌入文章 | 复制为通用 Markdown | 在线报告纵向排列图卡 |
| 分栏展示 | 复制为 NodeSeek 格式 | 在线报告按测试项目分栏 |
| 记录数值 | 复制文本 | 粘贴到工单或日志 |

读者需要有权访问图卡地址。没有关联公开图卡的离线报告会在两种排版格式中使用表格。

<details>
<summary>测试预算、磁盘选择和运行环境</summary>

- **10 分钟自适应磁盘预算**：持久压测最高按目标盘容量的 50% 规划，工作集受可用空间和实测写速约束。可用空间低于 1.5 GiB，或占用超过 90% 且可用空间低于 10 GiB 时终止。占用超过 65% 且可用空间至少 5 GiB 时，持久压测文件最多使用可用空间的 35%。
- **Hybrid (SSD+HDD) 与磁盘清单**：识别 SSD、NVMe、HDD、混合介质、分层缓存、可写数据卷和未挂载磁盘。默认保留可写目标。root 可在交互提示中选择临时挂载已有文件系统，运行结束或收到 Ctrl+C、SIGTERM 时自动卸载。
- **通用 Linux**：使用 Bash 和 Python 3 即可在 Debian、Alpine 与 BusyBox 等精简环境运行。非 Root / 共享主机模式依次检查 HOME、当前目录与 /tmp，选用有至少 1 GiB 可用空间的可写路径。该模式下持久文件上限为可用空间的 25% 且不超过 16 GiB，矩阵文件不超过 1 GiB。可使用 Python 完成 I/O、延迟、磁盘统计与 HTTP 请求。受支持架构默认使用 Geekbench 6.7.2。
- **不可压缩数据预测速与 ETA 校准**：以 64 MiB 读写预测速和阶段实测时间校准实时 ETA。结合 Direct I/O 实测校验虚拟磁盘旋转标志，并显式标记缓冲 I/O。
- **客观量化评分与纯数据呈现**：内置 **硬盘综合评分（`0–100` / `S+`–`D`）**、独立服务器基准 **超售指数（`0–100`，越低越好）** 与 **多源 IP 综合风控值（`0–100`，完整透明展示各 API 原始构成）**。
- **NAT 与 IPv6**：报告识别公网 IPv4、双栈、IPv6-Only 与 NAT 共用出口。IP 质量锁定单一地址族，并以可用、受限、拒绝三态展示平台访问结果。TCP RTT 在 DNS 解析完成后计时。
- **交互选测与独立清理**：4 组模块选测及 Geekbench 6、5 或跳过选项。每次运行使用独立临时目录。可在具备权限时安装可选工具，也可直接使用内置 Python 方案。
- **交互式一键命令生成器**：在双语首页选择终端语言、时间预算、平台、Geekbench 模式和自动确认，即可复制命令。

</details>

## 测评维度

1. **系统与块设备拓扑**：自动识别平台类型（`DEDICATED` / `VDS` / `VPS` / `CONTAINER`）、虚拟化与架构、OS/内核、CPU/内存/Swap、磁盘型号、容量、`ROTA`、I/O 调度器、`write_cache`、`read_ahead_kb`、扇区规格、TRIM/Discard 支持与 FIO 自动探测引擎。
2. **综合量化评估与 CPU 跑分**：
   - **硬盘综合评分（`0–100` / `S+`–`D`）**：综合顺序吞吐、4K 随机、延迟/`fsync`、高并发、持久稳态与元数据加权评分。
   - **超售指数（`0–100`，越低越好）**：锚定标准独立服务器 NVMe / SATA SSD / Hybrid (SSD+HDD) / 企业级 HDD 基准（`0` = 独服水平）。
   - **Geekbench 5 / Geekbench 6 CPU 跑分**：完整单核与多核分数及官方详情链接（支持 `x86_64` 与 `aarch64`）。
3. **底层延迟基线（`ioping`）**：Direct I/O 原生随机寻道、Page Cache 缓存读、`fsync` 持久化同步写（`min / avg / max / mdev`，不支持 `-D` 时自动安全降级）。
4. **FIO 14 项合成性能矩阵（分块归类：顺序大块 vs 随机小块）**：顺序 1MB 读/写（`QD=1`, `QD=32×4`）、顺序 128K 50/50、Buffered 1M 50/50（`direct=0`）、随机 4KB 读/写（`QD=1`, `QD=16`, `QD=64×4`）、随机 8K/16K 70/30，输出吞吐、IOPS、p95 与 p99。
5. **生产场景模型与 `fsync` 事务刷盘**：OLTP 8K（`QD=32`）、Web 16K（`QD=8`）、WAL 4K（`fsync=1`, `QD=1`）、高并发拥塞 `fsync=4`（`QD=32`）。
6. **小量多并发 I/O（PT / 备份机核心）**：
   - `PT_SEED_16K_32T`（16KB 随机读，32 并发线程，`QD=4`）— 多 Peer PT 做种读取模型
   - `PT_HASH_256K_16T`（256KB 顺序读，16 并发线程，`QD=4`）— 多任务种子分片 Hash 校验
   - `BACKUP_64K_16T`（64KB 50/50 随机读写，16 并发线程，`QD=4`）— rsync / borg / restic 多流备份
   - `BURST_4K_32T`（4KB 70/30 随机读写，32 并发线程，`QD=1`）— 高并发小文件突发压力
7. **自适应持久压测与逐分钟设备统计**：在受写入速度和容量限制的工作集上先顺序写入，再执行随机混合 I/O。通过 `iostat` 或 `/proc/diskstats` 每 5 秒采样，按分钟汇总吞吐、IOPS、写入等待时间与设备利用率。稳态写入保留率仅使用完整的顺写分钟，至少需要两段才能比较初始与稳态速度。
8. **国际互联能力与大文件下行吞吐（按亚太/美洲/欧洲分区）**：全球 8 大单播枢纽（亚太：东京、新加坡、香港；美洲：洛杉矶、纽约；欧洲：法兰克福、伦敦、阿姆斯特丹）TCP 握手延迟与丢包率 + Cloudflare 50MB / CacheFly 100MB 实测速度。
9. **多源 IP 质量、综合风控值与平台可达性**：
   - **IP 基础画像**：ASN/组织/归属地、机房/住宅与原生/广播判定、`ping0.cc` 归属交叉校验、出站 SMTP 25 端口检测、3 库 DNSBL 黑名单（`Spamhaus` / `Barracuda` / `SpamCop`）。
   - **综合风控值（`0–100`，越低越干净）与各 API 构成明细**：综合对接 **IPPure**、**IP2Location.io**、**ping0.cc**、**ProxyCheck.io**、**Scamalytics**、**ip-api.com** 与 **DNSBL**，并将每个接口的原始分值清晰列出。
   - **14 个平台的可达性**。TikTok, Disney+, Netflix, YouTube, Amazon Prime Video, Reddit, ChatGPT, Spotify, Quora, Claude, Gemini, Max, DAZN, Twitch。
10. **文件系统元数据与介质通电寿命溯源**：10,000 × 4KB 小文件创建/Stat/读/删速率、`smartctl` SATA/NVMe 通电小时读取及 Ext4 超级块创建时间/挂载次数/累计写入量。

---

## 自建在线报告服务端

```bash
git clone https://github.com/arimrs/DiskQuality.git /opt/diskquality-server
cp /opt/diskquality-server/deploy/diskquality-web.service /etc/systemd/system/
# 修改 /etc/systemd/system/diskquality-web.service 中的 DQ_SITE_URL、DQ_DATA_DIR 及可选 DQ_TTL_SECONDS（0=永久保存）
systemctl daemon-reload && systemctl enable --now diskquality-web.service
```

使用 Nginx / Caddy 反向代理本地 `8765` 端口即可。服务端内置防存储型 XSS 转义、服务端强制 IP 二次打码与主机名剥离、`CSP` / `X-Robots-Tag: noindex, nofollow, noarchive` / `Referrer-Policy: no-referrer` / `X-Frame-Options: DENY` 安全隐私头及 `/robots.txt` 防收录策略。

升级时保留原有数据目录和挂载，更新服务端代码（包括 `glass_export.py` 和完整的 `web/` 目录）后重启服务。报告默认长期保存（`DQ_TTL_SECONDS=0`）。

报告数量默认不再受 1 万份限制（`DQ_STORE_LIMIT=0`）。设为正整数可分别限制两类报告的数量。服务端预留文件系统容量的 10%（最低 256 MiB，最高 5 GiB）和 5% 的 inode。触及限制时，新上传返回 HTTP 507，已有报告仍可读取。日志和备份需要另留空间。

在线 PNG 图卡需要 `rsvg-convert`，可选用 `pngquant` 压缩。缺少渲染器时，嵌入链接使用 SVG。

在项目根目录运行以下命令，可从已保存的 JSON 生成离线网页。

```bash
python3 server.py --render-report report.json > report.html
```

私有报告如需引用单独托管的公开图卡，在重定向符号 `>` 前添加 `--public-card-base https://example.org/cards`。按已测分组在该目录提供 `overview.png`、`fio.png`、`sustained.png`、`device.png`、`network.png` 和 `ip.png`。此选项只引用已有图片，不上传文件。

---

## Star 增长曲线

<a href="https://github.com/arimrs/DiskQuality/stargazers">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/star-history-dark.svg" />
    <source media="(prefers-color-scheme: light)" srcset="assets/star-history-light.svg" />
    <img alt="Star History Chart" src="assets/star-history-light.svg" />
  </picture>
</a>

---

## 致谢与底层检测工具原站

本项目基于以下优秀开源项目与公共检测服务构建，并致敬其设计理念：

- **fio** — https://github.com/axboe/fio *（Direct I/O 与高并发存储压测引擎）*
- **ioping** — https://github.com/koct9i/ioping *（底层磁盘延迟基准探测）*
- **Geekbench 5 / 6** — https://www.geekbench.com *（CPU 单核与多核基准跑分）*
- **sysstat / iostat** — https://github.com/sysstat/sysstat *（逐分钟块设备时序采样）*
- **smartmontools** — https://www.smartmontools.org *（SMART 健康与通电寿命读取）*
- **e2fsprogs / tune2fs** — https://e2fsprogs.sourceforge.net *（Ext4 超级块寿命与写入量溯源）*
- **curl** — https://curl.se *（HTTP 平台可达性与大文件下载探测）*
- **IPPure** — https://ippure.com *（欺诈风控分、住宅与原生/广播判定）*
- **IP2Location.io** — https://www.ip2location.io *（代理与归属地检测）*
- **ping0.cc** — https://ping0.cc *（中文归属地与 ASN 交叉校验）*
- **ProxyCheck.io / Scamalytics** — https://proxycheck.io / https://scamalytics.com *（多源风险评分接口）*
- **ip-api / ipinfo** — https://ip-api.com / https://ipinfo.io *（ASN 与机房属性元数据查询）*
- **Cloudflare Speed** — https://speed.cloudflare.com *（全球 CDN 下载吞吐测速节点）*
- **CacheFly CDN** — https://www.cachefly.com *（国际大文件下载吞吐节点）*
- **NodeQuality** — https://github.com/LloydAsp/NodeQuality *（致敬交互流程与哑光网页报告体验）*
- **HardwareQuality** — https://github.com/xykt/HardwareQuality *（致敬终端 ANSI 与高亮条排版风格）*
- **IPQuality** — https://github.com/xykt/IPQuality *（致敬 IP 质量与平台可达性检测理念）*

---

## 开源声明、使用规范与免责声明

### 一、完全免费与二次开发（二改）声明
- 本项目**完全免费**开源，欢迎个人学习、测试与社区免费分享。
- **允许二次修改（二改）**：允许在保留原作者署名与本声明的前提下，对本项目进行二次开发、定制与免费分发。
- **严禁收费二改与商业倒卖**：**严禁将本项目或基于本项目的任何二次修改版本用于收费售卖、付费二改、付费授权、付费代测、闭源倒卖或任何形式的商业盈利行为**。

### 二、严禁违法违规使用声明
- **严禁借此项目违反法律法规**：严禁利用本项目或其任何二次修改版本从事任何违反所在地及相关国家/地区法律法规的行为，包括但不限于未经授权的压力测试、恶意耗尽他人服务器磁盘/带宽/计算资源、发起 DoS/DDoS 攻击、破坏计算机信息系统等。
- 使用者必须确保仅在拥有合法所有权或明确书面授权的设备上运行本工具；任何因违规或非法使用所引发的一切法律责任与后果均由使用者本人自行承担，与本项目作者无关。

### 三、常见免责声明
1. **磁盘写入损耗与服务商 ToS 风险**：持久压测会反复写入工作集，工作集最高可达硬盘容量的 50%，具体受前述限制约束。请自行评估 SSD 写入寿命、硬件损耗及云服务商 ToS 条款。压测导致的限速、停机、封号或数据损失风险由使用者承担。
2. **数据留存与按“现状（AS-IS）”提供**：服务端仅保存脱敏后的 JSON 客观测评指标（不存原始 IP 与主机名），默认持久化保存（`DQ_TTL_SECONDS=0`，自建部署可按需配置定时销毁 TTL）。本软件按“现状（AS IS）”提供，不附带任何明示或暗示的担保（包括但不限于适销性、特定用途适用性及不侵权担保），作者不对任何直接、间接、偶然、特殊或衍生损失承担任何赔偿责任。
3. **客观数据与第三方工具声明**：本工具仅输出原始客观数据，不构成任何主机选购建议或性能承诺；所调用的第三方开源检测工具与公共接口均归各自原站所有，其可用性、稳定性与结果准确性由对应上游提供方负责。
4. **隐私保护**：测评报告中的公网 IPv4 / IPv6 默认自动打码（`x.x.*.*` / `xxxx:xxxx:*:*`）、不上报主机名，且报告页默认配置 `noindex, nofollow, noarchive` 与 `Referrer-Policy: no-referrer`，请勿在报告中主动附加任何敏感个人或业务信息。
