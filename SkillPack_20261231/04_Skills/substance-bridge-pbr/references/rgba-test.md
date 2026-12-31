# RGBA independent-channel integrity fixture
RGBA 四个数据遮罩不是透明 PNG 视觉合成。PNG 保存 unassociated alpha，而 Canvas 在绘制/readback 可能 premultiply、量化、变色，导致 A=0 或1时 RGB 数据损失。保留 raw samples；显示仅用 canvas，数据 decode/encode 独立。禁止将 A 强制255来掩盖问题。
合成 4x1 RGBA8 原图在 assets/rgba-mask-fixture.png。预期从左到右：
(64,128,192,0),(63,127,191,1),(61,126,193,127),(64,128,192,255)。
步骤：
1. `python scripts/check_pixels.py assets/rgba-mask-fixture.png`（从 Skill 目录或给绝对路径）验证源图，随后传入生产导出后的4×1 PNG 检查 exact raw RGBA。
2. 网页 import/四独立灰度数组 pack/export，改变仅 A 时 RGB 应恒定。区分 canvas预览与 raw export；若需要支持复杂PNG格式，使用经过验证的 decoder/encoder。
3. Designer/Painter export 同样用四独立遮罩测试 raw 文件。UE Editor import masks/sRGB off，源 bytes 另验，GPU压缩采样再按目标平台精度容差比较。
4. ORM 单独三通道（不含视觉 alpha）。把每一级的通过状态独立记录。当前仅合成 PNG 和离线解码数值，不是目标网页/SD/UE 实测。
- https://html.spec.whatwg.org/multipage/canvas.html
- https://www.w3.org/TR/png-3/

GitHub 文本版先运行 `python scripts/make_fixture.py` 从原始 Base64 数据重建，无网络/第三方依赖。ZIP 本地版可以直接使用已有 PNG。
