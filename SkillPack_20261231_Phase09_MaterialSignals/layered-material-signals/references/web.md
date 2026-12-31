# 网页笔刷与跨端回读

## 直接试用

解压后在支持 WebGL2 和 Compression Streams 的现代浏览器中打开 `Results/NorthQuay_07.html`。资源都在单个 HTML 内，不需要联网。实测 Chromium 158 的 ANGLE / Vulkan SwiftShader 软件路径。实际设备名称显示在页脚。PBR 导出另需 EXT_color_buffer_float。

1. 选择「实例 01 → A 湿润 → 原始通道」。左侧灯塔下有一块故意越过允许范围的灰斑。改看「生效权重」，它应消失。选择「误用 · 湿润越界」，它又会出现。恢复标准分层。
2. 选择「受光预览」，切到「框选」。在 07 下沿拖出小框，再选「擦除」，让笔触横跨框边。框外已有雨痕应完整保留。拖动主光与左侧干燥对照，观察高光，再分别查看粗糙度、法线和底色。
3. 切换到实例 02。它从同一张干板开始，撤销历史和选区独立。回到 01，取消框选不会清除笔触。撤销和重做仅回滚当前实例的遮罩。每个实例保留最近 12 次修改，刷新前导出。
4. 「导出 RGBA」保存当前实例原始四通道。「载入遮罩」会替换当前实例的**整张**图，不受框选限制，可撤销。仅接收 768 × 512、非交错、RGBA8、最多 3 MiB 的普通 PNG。先验证头部、CRC、解压长度、扫描行滤波，再一次性提交。损坏或尺寸不匹配应保留原图。
5. 选择标准算法、局部湿润、左侧对照 0%，再点「导出 PBR 贴图包」。整板、干燥、算法负例和分屏都只是预览。恢复标准状态后才允许导出解算贴图，避免把调试画面误交给下游。

### 导出文件

| 名称 | 读取和约定 |
|---|---|
| BaseColor_sRGB.png | RGB8，仅底色按 sRGB 编码 |
| ORM_linear.png | RGB8，R 为常量白占位，G 粗糙度，B 金属度 |
| Normal_GL.png | 切线 +Y，非颜色数据 |
| Normal_DX.png | 与 GL 版仅差 `G8 = 255 - GL.G8`，导入端二选一 |
| Relief_U16.png | 单通道 16 位，0 到 65535 对应 0 到 0.26 mm 名义范围 |
| Effects_RGBA8.png | 原始效果图，A 与不透明度无关 |
| material.json | 版本、实例、尺寸、通道、单位、作用域 |

初始 PBR 包是**正面**在局部雨痕状态的贴图。背板和紧固件保留在场景材质里。ORM 通道排列与 [Khronos glTF 材质约定](https://registry.khronos.org/glTF/specs/2.0/glTF-2.0.html) 中的 G/B 一致。此包没有写 glTF 材质索引、切线或 AO 绑定。不能拿 A 充当 glTF BaseColor Alpha。

## 把这套规则移到工作台

- 原始字节按实例隔离，存储键至少含目标实例、槽位、UV 集、尺寸、修订号和效果协议。滚动视图、灯光或算法切换只重绘。撤销按一次连续笔触提交。取消指针捕获时恢复笔触前的完整状态。实际大型项目优先只记录变更瓦片和旧值。
- 把浏览器坐标转到唯一 UV，明确图像原点与纵向翻转。本例输入行从上至下，着色器对 gl_FragCoord 做一次反向取行，readPixels 结果再次按目标文件的顺序写回。射线命中三维网格还要检查三角形、UV 集、背面、重叠岛、镜像与接缝，本演示只画平面。
- 写入区取笔刷足迹、框选和允许区的交集。门控为零则不写。对柔和门控，只在最终着色乘一次权重。把软权重既乘进写入值又乘进解算会让边缘衰减两次。无选区表示允许在该通道的合法区域绘制，不等于整图替换。
- 数据纹理通过 Uint8Array → RGBA8 上传。显式设置像素存储状态，关闭预乘和色彩转换。底色以同样的原始字节装载后在着色器中做一次 sRGB 解码。生产端若使用 SRGB8_ALPHA8 自动解码，就移除手动解码。预览允许显示伪色，导出禁止经网页截图或 Canvas 2D 往返。
- 浏览器的 [putImageData 警告](https://developer.mozilla.org/en-US/docs/Web/API/CanvasRenderingContext2D/putImageData) 列出了预乘往返的精度问题。在本例把整张原始图做一次 putImageData / getImageData 已导致 335,517 个像素的 RGB 变化，A 值依然完全相同。故须用 A=0 与 1/255 逐像素检查 RGB，检查 Alpha 通道本身不足以发现问题。
- 采样与量化分开检查。先将 BC、RMH、NTS、权重写到 [RGBA32F 帧缓冲](https://registry.khronos.org/webgl/extensions/EXT_color_buffer_float/)，与 Cycles 同分辨率 AOV 比较。再读回磁盘 PNG，检查 8 位或 16 位的量化误差。网页是两盏近似 GGX 光，工作台与 Cycles 的最终受光图不能直接求一致性误差。

## mip 探针解释

原始写入受限，不保证过滤后也受限。脚本用实际 WebGL2 `generateMipmap` 分别处理修改前、修改后两张图，以同一个原图像素中心网格查询 LOD 0–4。最近点列直接用对应层 texelFetch，双线性列用 textureLod。比较 A 通道的 RGBA8 读回值。

| LOD | 最近点越界 | 双线性越界 | 采样后限制到精确矩形 |
|---|---:|---:|---:|
| 0 | 0 | 0 | 0 |
| 1 | 218 | 505 | 0 |
| 2 | 614 | 1,235 | 0 |
| 3 | 1,534 | 2,904 | 0 |
| 4 | 1,764 | 4,764 | 0 |

这是 87 × 68 的特定选区、特定笔触、固定渲染器上的**原图位置数量**，并非低级 mip 里的独立纹素数。守护方案按精确区域选择同层的新旧样本，框外保留旧值，不把原有雨痕清成零。这样会多保留旧图和高精度范围数据。仅在确需硬边界时使用，并重新测采样、内存和远景闪烁。需要自然渗透时可允许受控滤波，记录容许的边缘宽度。不要用强制所有纹理采 mip0 掩盖问题。工作台正常预览使用逐点读取，守护方案在独立探针中实测。

可查 [WebGL 2.0 规范](https://registry.khronos.org/webgl/specs/latest/2.0/)、[像素存储状态](https://developer.mozilla.org/en-US/docs/Web/API/WebGLRenderingContext/pixelStorei)、[生成 mip 链](https://developer.mozilla.org/en-US/docs/Web/API/WebGLRenderingContext/generateMipmap) 和 [PNG 规范](https://www.w3.org/TR/png/)。
