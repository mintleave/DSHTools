# 产品规格、技术参数与数字格式（离线查阅）

翻译规格时的优先级：**准确 > 一致 > 简洁 > 好看**。不增加原文没有的参数，不把“可定制”写成“会定制”，不把“约”去掉，不把测试条件省略。

## 1. 数字、单位与格式

### 1.1 中英文大数换算

| 中文 | English | 数字 |
|---|---|---|
| 一 | one | 1 |
| 十 | ten | 10 |
| 一百 | one hundred | 100 |
| 一千 | one thousand | 1,000 |
| 一万 | ten thousand | 10,000 |
| 十万 | one hundred thousand | 100,000 |
| 一百万、百万 | one million | 1,000,000 |
| 一千万 | ten million | 10,000,000 |
| 一亿 | one hundred million | 100,000,000 |
| 十亿 | one billion | 1,000,000,000 |

- 1.2 万 = 12,000；35 万 = 350,000；2,500 万 = 25,000,000；3.5 亿 = 350,000,000。
- 英文里 `万`、`亿` 没有对应单词，必须换算成 `thousand / million / billion` 再检查一次。
- 百分之五 = 5%；千分之三 = 0.3% 或 3‰；一成 = 10%；三成五 = 35%；一打 = a dozen（12）。
- 中文“降价 5 个点”可能指 5 个百分点（5 percentage points）或价格降低 5%，需向用户确认。

### 1.2 单位与换算

| 单位 | 英文 | 换算 |
|---|---|---|
| 毫米 | millimeter (mm) | 1 mm = 0.03937 in |
| 厘米 | centimeter (cm) | 1 cm = 0.3937 in |
| 米 | meter (m) | 1 m = 3.281 ft |
| 英寸 | inch (in) | 1 in = 25.4 mm |
| 英尺 | foot (ft) | 1 ft = 0.3048 m |
| 码 | yard (yd) | 1 yd = 0.9144 m |
| 英里 | mile | 1 mile = 1.609 km |
| 克 | gram (g) | 1 oz = 28.35 g |
| 千克、公斤 | kilogram (kg) | 1 kg = 2.205 lb |
| 斤（中国市斤） | 500 g | \*中文“斤”= 500 克，不能直接译成 pound |
| 两（中国市两） | 50 g | 需确认是市两还是其他语境 |
| 磅 | pound (lb) | 1 lb = 0.4536 kg |
| 盎司 | ounce (oz) | 液体盎司与重量盎司不同，需看语境 |
| 公吨、吨 | metric ton (tonne, t) | 1 t = 1,000 kg |
| 短吨 | short ton (US) | 907.185 kg |
| 长吨 | long ton (UK) | 1,016.05 kg |
| 升 | liter (L) | 1 L = 1,000 mL |
| 美制加仑 | US gallon | 3.785 L |
| 英制加仑 | imperial gallon | 4.546 L |
| 平方米 | square meter (m²) | 1 m² = 10.764 sq ft |
| 平方英尺 | square foot (sq ft) | 0.0929 m² |
| 立方米、方 | cubic meter (m³ / CBM) | 1 m³ = 35.315 cu ft |
| 立方英尺 | cubic foot (cu ft) | 0.02832 m³ |
| 摄氏度 | degree Celsius (°C) | °F = °C × 9/5 + 32 |
| 华氏度 | degree Fahrenheit (°F) | °C = (°F − 32) × 5/9 |
| 马力 | horsepower (hp) | 1 metric hp ≈ 0.7355 kW；美制/英制不同，先问清 |
| 千瓦时、度电 | kilowatt-hour (kWh) | 1 kWh = 1,000 Wh |
| 转/分钟 | revolutions per minute (rpm) | 保持数值不变 |
| 分贝 | decibel (dB) | 噪音常用 dB(A) |
| 帕、千帕、兆帕 | Pa / kPa / MPa | 1 MPa = 1,000 kPa = 1,000,000 Pa |

换算规则：
- 只换算用户在改稿时要求或译文确实需要的内容；技术参数优先保留原单位，同时括注换算值，例如 `25.4 mm (1 inch)`。
- 换算后四舍五入要注明，例如 `≈ 0.45 kg (rounded)`；不要在合同/规格书里把近似值当作精确值。
- 尺寸写法：`200 × 150 × 80 mm (L × W × H)`；长宽高顺序要跟原文一致，原文没说明顺序就保留原顺序并提示。
- 数字与单位之间加空格：`12 mm`、`5 kg`、`30 °C`、`50 Hz`；百分号通常不加空格：`5%`。温度范围：`−20 °C to 60 °C`（或 `from −20 °C to 60 °C`）。
- 公差：`±0.2 mm`；范围：`10–20 mm`；上下限：`0/+0.1 mm`；英文里也可写 `0.2 mm tolerance`。
- 千分位用逗号，小数用点：`1,250.5`；中英文不要混用。
- 尺寸和重量注清楚是单件、整套还是包装：`Product weight: 0.8 kg`；`Gross weight: 10 kg/carton`。
- 使用 `approx.` / `approximately` / `up to` / `not exceeding` / `at least` 保留原文的限定，不省略。

### 1.3 高风险歧义单位（不确定就问）

| 中文 | 可能的含义 | 处理 |
|---|---|---|
| 斤 | 中国市斤 500 g；也可能指 pound（港台/口语） | 问清楚，不默认 |
| 两 | 市两 50 g；重量单位 ounce 也译“盎司” | 问清楚 |
| 度 | 温度 °C、电量 kWh、角度、酒精度等 | 按上下文，必要时问 |
| 方 | 物流中常指立方米 CBM；也可能指平方米 | 问清楚 |
| 匹 | 空调“匹”是制冷量口语单位，不同标准不一 | 不换算，保留并询问 |
| 寸 | 英寸（常指）还是市寸（≈3.33 cm） | 问清楚 |
| 分 | 货币分、长度（1/10 寸）、时间分、分数 | 按上下文 |
| 丝 | 机械加工 1 丝 = 0.01 mm = 10 μm；纺织等另有含义 | 问清语境 |
| mil | 千分之一英寸 = 0.0254 mm；也作毫米的误写 | 看行业与原文，别直接当 mm |
| 码 | yard 或“编码/货码” | 按上下文 |
| 吨 | 公吨、短吨、长吨 | 默认公吨但应确认 |
| M / K | 百万、千、米、开尔文等缩写冲突 | 写全或保留原单位 |
| 尺、丈 | 市制、英制（foot 译英尺）不同 | 不默认换算 |
| 克重 | 面料常指 g/m² (GSM) | 结合语境写 `GSM` |

## 2. 规格表述速查

| 中文 | English |
|---|---|
| 产品规格 | product specifications |
| 规格书 | specification sheet / datasheet |
| 技术参数 | technical parameters / technical specifications |
| 型号 | model / model number (Model No.) |
| 序号 | item number / No. |
| 外形尺寸 | overall dimensions |
| 产品尺寸 | product dimensions |
| 包装尺寸 | packaging dimensions / packing dimensions |
| 外箱尺寸 | master carton dimensions |
| 长 × 宽 × 高 | L × W × H / length × width × height |
| 内径 / 外径 | inner diameter (ID) / outer diameter (OD) |
| 厚度 / 壁厚 | thickness / wall thickness |
| 承重、最大负载 | load capacity / max. load |
| 净重 / 毛重 | net weight / gross weight |
| 装箱数 | quantity per carton (pcs/carton) |
| 材质 | material |
| 表面处理 | surface finish / surface treatment |
| 颜色 | color |
| 可选颜色 | available colors |
| 定制颜色 | custom colors available |
| 额定电压 | rated voltage |
| 额定功率 | rated power |
| 输入 / 输出 | input / output |
| 电源 | power supply |
| 电池 | battery |
| 电池容量 | battery capacity |
| 充电时间 | charging time |
| 续航时间 | runtime / battery life |
| 待机时间 | standby time |
| 工作温度 | operating temperature |
| 存储温度 | storage temperature |
| 工作湿度 | operating humidity |
| 精度 | accuracy |
| 公差 | tolerance |
| 噪音、噪声 | noise level |
| 防护等级、防水等级 | IP rating / ingress protection rating |
| 绝缘等级 | insulation class |
| 使用寿命 | service life / lifespan |
| 保质期 | shelf life |
| 生产日期 | production date |
| 批次、批号 | batch / lot number |
| 材质证明 | material certificate |
| 检测报告 | test report |
| 认证 | certification |
| 符合……标准 | comply with / conform to [standard] |
| 适用 | suitable for / applicable to |
| 适用范围 | scope of application |
| 应用场景 | applications / use cases |
| 可定制 | customizable / can be customized |
| 支持 OEM/ODM | OEM/ODM accepted |
| 支持 logo 印刷 | logo printing available |
| 支持定制包装 | custom packaging available |
| 颜色可选 | available in multiple colors |
| 以实物为准 | the actual product prevails（商务表达可用 `please refer to the actual product`） |
| 图片仅供参考 | images are for reference only |

### 常用句式（中→英）

- 本产品采用 304 不锈钢制成，表面拉丝处理。
  → `Made of 304 stainless steel with a brushed finish.`
- 额定电压 220 V，频率 50 Hz，额定功率 1,500 W。
  → `Rated voltage: 220 V; frequency: 50 Hz; rated power: 1,500 W.`
- 尺寸可定制，公差 ±0.2 mm。
  → `Custom sizes are available; tolerance: ±0.2 mm.`
- 起订量 500 件，交期收到定金后 25 天。
  → `MOQ: 500 pcs. Lead time: 25 days after receipt of deposit.`
- 通过 CE 和 RoHS 认证。
  → `CE marked and RoHS compliant.` / `Compliant with CE and RoHS requirements.`
- 包装：每件入 PE 袋，每箱 50 件，外箱尺寸 500 × 400 × 300 mm。
  → `Packing: one piece per PE bag; 50 pcs per carton. Master carton size: 500 × 400 × 300 mm.`
- 图片仅供参考，颜色以实物为准。
  → `Images are for reference only; the actual color may vary slightly.`
- 手工测量可能存在误差。
  → `All dimensions are measured manually and may have a slight tolerance.`
- 质保 12 个月。
  → `Warranty: 12 months.`（原文没写起算时间就不要加 `from the date of delivery`，除非用户确认）
- 不含电池。
  → `Batteries not included.`
- 价格不含税、不含运费。
  → `Price excludes VAT and freight.`

## 3. 材料术语

| 中文 | English |
|---|---|
| 不锈钢 | stainless steel |
| 304 不锈钢 | 304 stainless steel (AISI 304) |
| 316 不锈钢 | 316 stainless steel (AISI 316) |
| 碳钢 | carbon steel |
| 合金钢 | alloy steel |
| 冷轧钢 | cold-rolled steel |
| 热轧钢 | hot-rolled steel |
| 镀锌钢 | galvanized steel |
| 铝合金 | aluminum alloy（英式 aluminium alloy） |
| 铸铝 | cast aluminum |
| 黄铜 | brass |
| 紫铜、铜 | copper |
| 青铜 | bronze |
| 铸铁 | cast iron |
| 铁 | iron |
| 塑料 | plastic |
| ABS 塑料 | ABS plastic |
| PVC | PVC (polyvinyl chloride) |
| PP | PP (polypropylene) |
| PE | PE (polyethylene) |
| PC | PC (polycarbonate) |
| PU | PU (polyurethane) |
| 硅胶 | silicone rubber |
| 橡胶 | rubber |
| 天然橡胶 | natural rubber |
| EVA | EVA (ethylene-vinyl acetate) |
| TPU | TPU (thermoplastic polyurethane) |
| 玻璃 | glass |
| 钢化玻璃 | tempered glass |
| 亚克力 | acrylic (PMMA) |
| 陶瓷 | ceramic |
| 木材 | wood |
| 实木 | solid wood |
| 竹 | bamboo |
| 皮革 | leather / genuine leather |
| PU 皮 | PU leather |
| 布料 | fabric |
| 棉 | cotton |
| 涤纶 | polyester |
| 尼龙 | nylon |
| 帆布 | canvas |
| 无纺布 | non-woven fabric |
| 硅藻泥 | diatom mud（按产品语境确认） |

## 4. 工艺与表面处理术语

| 中文 | English |
|---|---|
| 注塑 | injection molding |
| 挤出 | extrusion |
| 吹塑 | blow molding |
| 压铸 | die casting |
| CNC 加工 | CNC machining |
| 冲压 | stamping |
| 折弯 | bending |
| 焊接 | welding |
| 组装、装配 | assembly |
| 喷漆 | spray painting |
| 喷粉、粉末喷涂 | powder coating |
| 电镀 | electroplating |
| 镀锌 | galvanizing / zinc plating |
| 镀铬 | chrome plating |
| 镀镍 | nickel plating |
| 阳极氧化 | anodizing |
| 抛光 | polishing |
| 拉丝 | brushing |
| 喷砂 | sandblasting |
| 丝印 | screen printing |
| 移印 | pad printing |
| UV 打印 | UV printing |
| 激光雕刻 | laser engraving |
| 激光切割 | laser cutting |
| 模切 | die cutting |
| 热处理 | heat treatment |
| 淬火 | quenching |
| 回火 | tempering |
| 表面处理 | surface treatment / surface finish |
| 哑光 | matte |
| 亮光 | glossy |
| 磨砂 | frosted |
| 防水 | waterproof / water-resistant（按原文等级，不随意升级） |
| 防尘 | dustproof |
| 防摔 | drop-resistant / shockproof |
| 防锈 | rust-resistant / anti-rust |
| 耐磨 | wear-resistant |
| 耐高温 | heat-resistant / high-temperature resistant |

## 5. 防护等级（IP）与认证写法

- `IP65` = dust-tight (6) and protected against water jets (5)。不要只译成“防水防尘”，建议保留 `IP65` 并括注：`IP65-rated (dust-tight and protected against water jets)`。
- IP 第一位表示固体防护（0–6），第二位表示液体防护（0–8）；`X` 表示该项未规定。常见：`IPX4` 防溅水；`IP44` 防固体异物 ≥1 mm 且防溅水；`IP54` 防尘（不完全防尘）且防溅水；`IP65` 尘密且防喷水；`IP67` 尘密且防短时浸水；`IP68` 尘密且防持续浸水（具体条件由厂家规定）。只译原文写明的等级，不要自行推断。
- 认证既有强制也有自愿，翻译时保留原文的声称力度：`CE marked`、`RoHS compliant`、`UL listed`、`FCC certified`、`FDA registered`。原文只说“符合标准”就不要写成“已获认证”；原文只说“可提供测试报告”就不要写成“已通过认证”。
- 标准号与版本不要翻译或改写：`ISO 9001:2015`、`IEC 60598-1`、`EN 71-3`、`ASTM D4236`、`GB/T 19001`。

## 6. 规格翻译自查

- [ ] 参数名称、数值、单位、公差、测试条件逐一对上
- [ ] 百分数、温度、功率、电压没有漏掉符号或量级
- [ ] “约/最大/最小/不低于”等限定词保留
- [ ] 单位顺序（长宽高）、单件/整箱口径一致
- [ ] 标准号、认证名、材料牌号原样保留
- [ ] 不把“符合”写成“认证”，不把“可定制”写成“已包含”
- [ ] 不擅自换算；换算时原值 + 换算值 + 取整说明齐全
