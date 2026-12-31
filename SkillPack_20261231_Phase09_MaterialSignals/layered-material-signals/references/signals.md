# 图层协议与材质信号

## 一张图只承载一套约定

本例正面宽 450 mm、高 300 mm，单独的 768 × 512 UV 图像，原始扫描行从上往下，着色切线坐标采用 GL +Y。所有图像均由脚本原创。下表中的四个效果可重叠。生产项目若已有不同约定，先明确通道对应关系，再按项目契约适配。

| 输入 | R | G | B | A | 读取 |
|---|---|---|---|---|---|
| effects | 釉漆覆盖意图 p | 磨损笔刷 | 氧化污斑 | 湿润 | RGBA8 线性，四路独立 |
| limits | 边缘可磨 | 接触历史 | 可污染区 | 可湿润区 | RGBA8 线性，笔刷不写 |
| surface | 钢底高度 h0 | 釉漆高度 h1 | 钢底粗糙度 | 釉漆粗糙度 | RGBA8 线性，A 不是透明度 |
| steel、enamel | 三通道底色 | 同左 | 同左 | 无 | sRGB 转线性后再混合 |
| steel_n、enamel_n、detail_n | 切线 X | 切线 Y | 切线 Z | 无 | Non-Color，解码后归一化 |

A=0、1/255 时 RGB 可以很大。Blender 的数据图设为 Non-Color 和 CHANNEL_PACKED，颜色图按 sRGB 读入。Alpha 输出单独接到第四路。遮罩 128/255 的线性读值约 0.50196，错误地套用 sRGB 后是 0.21586。不要以「视觉上灰度差不多」来判断。

## 釉漆与钢底的边界

把高度统一到同一方向与量纲。以下是这个小样的自定义式，输入高度变化范围均假设为 0.20 mm，釉漆层另加 0.06 mm 名义厚度。高度仅控制覆盖与可导出的相对起伏，没有位移网格，也没有实物厚度测量。0.30 的分母是归一化高度差，换算后约 0.06 mm。

```text
s     = clamp((h1 - h0) / 0.30, -1, 1)
center = 0.50 - 0.26 * s
q     = saturate(0.5 + (p - center) / 0.40)
cover = q*q*(3 - 2*q)
chip  = G * edge * contact
coat  = cover * (1 - chip)
stain = B * stainScope
wet   = A * wetScope
```

中心只在 0.24 到 0.76 之间移动，过渡半宽为 0.20。所以 p=0 和 p=1 的端点保持正确。G 可以在之后有条件地露出钢底。改参数时让阈值偏移幅度与半宽之和小于等于 0.5，否则即使没有笔触也可能产生新覆盖。层高增加只偏移过渡中心，另存输出的高度仍按最终覆盖率求值。

```text
bc     = mix(mix(steelRGB, enamelRGB, coat), [0.075,0.031,0.012], stain)
metal  = (1-coat) * (1-stain)
rough0 = mix(mix(steelR, enamelR, coat), 0.84, stain)
h_mm   = mix(0.20*h0, 0.20*h1 + 0.06, coat)
rough  = mix(rough0, 0.125, wet)
```

釉漆和氧化物按电介质处理。金属度中间值用于表现有限像素覆盖。底材大面积没有物理依据时不要随意设置半金属。这里的污斑按薄沉积物处理，保留原高度和法线。若需要厚锈、起皮或泥团，要另立厚度和法线分支。方向性流痕应追随重力、上方渗水点和接缝。样本的边缘来自到牌边、垫圈轮廓的解析距离，加上程序生成的接触破碎度。它不代表通用网格曲率烘焙。

## 法线分两次处理

1. 切换不同表面时，将钢底和釉漆的法线从纹理 RGB 解码到同一个切线空间，分别归一化。按 coat 插值并归一化。若两向量几乎反向需单独处理退化，本例全部朝上。
2. 同一表面的划痕、细纹应跟随已倾斜的底面。用 RNM 重定向后叠加。然后让湿润区的细起伏趋于平坦。本例使用伪代码中的比例式，输入为单位向量。向量归一化用安全长度，检查基底不接近负 Z 极点。
3. Blender 中把结果编码回 0 到 1，交给使用同一 UV 的 Normal Map 节点。切线到世界的变换只能做一次。使用 UE 已解包的 Normal 采样结果时，先确认其数值域，避免再做一次 2x−1。
 
```text
up = (0,0,1)
base = normalize(mix(nSteel,nCoat,coat))
axis = base + up
reflected = detail * (-1,-1,1)
dryN = normalize(axis * dot(axis,reflected) - reflected * axis.z)
n = normalize(mix(dryN,up,0.84*wet))
```

独立核验用从 up 到 base 的最短弧四元数旋转 detail。还要分别把基础法线和细节法线替换成精确的 up 验证恒等性。8 位中性纹理 128,128,255 解码后仍有量化偏差，不能拿它做严格的零向量测试。RNM 可能产生负 Z，导出只存 XY 的法线之前要核查半球、压缩与重建方式。本例全部 Z>0，未覆盖镜像切线和背面。

## 改一笔前约定不变量

| 变化 | 应变化的内容 | 必须保护的内容 |
|---|---|---|
| 擦除 R 釉漆 | 最终覆盖、底色、金属度、粗糙度、高度、基础法线可变化 | 原 G/B/A 与写入范围外的值 |
| 改 G | 接触且可磨损处允许露钢 | 其余通道，板材平面和不接触的边 |
| 改 B | 只有允许区内的颜色、金属度、粗糙度 | 本例高度与法线 |
| 改 A | 允许区内粗糙度、法线和对应受光结果 | 全图底色、金属度、高度和原 RGB |
| 整板湿润预览 | 单独覆盖湿润因子 | 手绘数据、其他实例、导出文件 |
| 雨水误接到底色 | 可能得到「更暗」图像 | 直接判定越权写入，不接受视觉相似替代检查 |

### 依据

[Blender 图像 Alpha 模式](https://docs.blender.org/api/4.3/bpy.types.Image.html) 和 [Normal Map 节点](https://docs.blender.org/manual/en/4.3/render/shader_nodes/vector/normal_map.html) 约束数据读取与切线变换。RNM 的来源与适用条件见 [Barré-Brisebois 与 Hill 的 Blending in Detail](https://blog.selfshadow.com/publications/blending-in-detail/index.html)。[Adobe Height Blend](https://experienceleague.adobe.com/en/docs/substance-3d-designer/using/substance-graphs/nodes-reference-for-substance-graphs/node-library/material-filters/effects-material/height-blend) 提供高度与黑白遮罩两类输出的设计参考。以上数值与过渡函数属于本实验。
