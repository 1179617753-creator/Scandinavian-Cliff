# Cue、声场、混音与实机
Cue记录ID、category、触发者/听者、空间或2D、预期距离、一次/持续/频率、变体、priority、语言、许可、hash、目标。原始无损母源和导入版分开，48kHz PCM WAV仅制作约定，UE导入转换、压缩与平台流送实测；循环标loop/fade，dialogue不削波。Sound Wave源、SoundCue简单逻辑、MetaSound Source/Patch/Preset参数复用。事件GameplayTag枚举+DataAsset选择 variation，AnimNotify FootPlant→PhysicalMaterial SurfaceType→木/石/地毯声音，LOD/速度变化和跳落另验，避免timer重复。UI成功/拒绝/锁定视听，持续声进入/更新/离开而不是Tick spawn，Stop释放、随机shuffle/pitch/volume合理边界。MetaSound sample-accurate图节点不保证外部事件零延迟。
Attenuation inner/falloff曲线、空气吸收、3D单声道优先定位；StereoSpread项目确认。墙/门/孔洞遮挡trace的通道与频率，滤波渐变；Legacy Audio Volume vs Audio Gameplay Volume plugin，SoundClass需允许相应设置。室内外环境层背景+间歇局部音源，入口渐变，楼层区别，不全屋相同循环。Soundscape Palette/Color/State可选Beta，平台fallback测试。
Master下Music/Dialogue/SFX/UI/Ambience Submix共享DSP，SoundClass类别属性，ControlBus/Mix调制不是信号线。SourceEffect每源、SubmixEffect共享，发送dry/send校验避免重复；gain=10^(dB/20)和静音单独映射，独立滑条/存档重载。对白duck音量平滑attack/release，场景动态而非统一LUFS；实际耳机/扬声器与低动态范围可读、字幕。Dialogue Voice/Wave按LineID+Context+Locale，译音长度、跳过暂停、missing fallback、面部时序复测。音乐仅合法素材的状态、横段落/纵stems、loop/end/crossfade与Quartz拍/小节量化意图，时延实测，避免跨关卡重复Music组件。禁止复现或擅自下载保护音乐。
Concurrency规则作用域、MaxCount/Retrigger/Resolution/VolumeScaling/voice steal、virtualization，主角交互优先保留；多组影响实际stop。AudioInsights Sounds/Plots/Virtual Loops/Submix meter/Timeline、CPU/Audio render/active voice/streaming memory/dropouts/首播延迟。1/10/30实例逐级压力，固定设备/采样率/buffer和build，p50/p95、峰值/响度。木/石/毯各10步、开关门室内外渐变，loop无缝两轮，stop/卸载无遗留，音量保存重启、两语种fallback，无声也可识别动作。真实音频/UE尚未执行。
## 来源
- https://dev.epicgames.com/documentation/unreal-engine/audio-engine-overview-in-unreal-engine?application_version=5.9
- https://dev.epicgames.com/documentation/unreal-engine/importing-audio-files?lang=en-US
- https://dev.epicgames.com/documentation/unreal-engine/waveform-editor-quick-start-in-unreal-engine
- https://dev.epicgames.com/documentation/unreal-engine/metasounds-the-next-generation-sound-sources-in-unreal-engine?application_version=5.9
- https://dev.epicgames.com/documentation/unreal-engine/sound-cue-editor-in-unreal-engine
- https://dev.epicgames.com/documentation/unreal-engine/sound-attenuation-in-unreal-engine?lang=en-US
- https://dev.epicgames.com/documentation/unreal-engine/audio-volumes-in-unreal-engine
- https://dev.epicgames.com/documentation/en-us/unreal-engine/audio-gameplay-volumes-quick-start
- https://dev.epicgames.com/documentation/unreal-engine/soundscape-in-unreal-engine
- https://dev.epicgames.com/documentation/unreal-engine/soundscape-quick-start
- https://dev.epicgames.com/documentation/en-us/unreal-engine/artist-11-add-footstep-sounds-to-a-character
- https://dev.epicgames.com/documentation/unreal-engine/physical-materials-reference-for-unreal-engine
- https://dev.epicgames.com/documentation/unreal-engine/sound-classes-in-unreal-engine
- https://dev.epicgames.com/documentation/en-us/unreal-engine/overview-of-submixes-in-unreal-engine
- https://dev.epicgames.com/documentation/unreal-engine/audio-modulation-overview-in-unreal-engine?application_version=5.9
- https://dev.epicgames.com/documentation/unreal-engine/audio-modulation-quick-start-guide
- https://dev.epicgames.com/documentation/en-us/unreal-engine/asset-localization-in-unreal-engine
- https://dev.epicgames.com/documentation/unreal-engine/overview-of-quartz-in-unreal-engine?application_version=5.9
- https://dev.epicgames.com/documentation/unreal-engine/sound-concurrency-reference-guide
- https://dev.epicgames.com/documentation/unreal-engine/audio-insights-in-unreal-engine
- https://dev.epicgames.com/documentation/unreal-engine/connecting-to-builds-in-audio-insights-in-unreal-engine?application_version=5.9
- https://dev.epicgames.com/documentation/unreal-engine/analyzers-and-output-metering-in-audio-insights-in-unreal-engine
- https://dev.epicgames.com/documentation/unreal-engine/unreal-engine-audio-implementation-in-parrot
- https://dev.epicgames.com/documentation/unreal-engine/city-sample-project-unreal-engine-demonstration?lang=en-US
