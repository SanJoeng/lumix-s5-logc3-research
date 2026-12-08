# 初代 LUMIX S5 机内 LogC3 与 AWG3 研究

实验对象为 Panasonic LUMIX DC-S5，固件 V2.90。目标是让 SD 卡录下的 MOV 可以直接按 **ARRI LogC3 EI 800 / ARRI Wide Gamut 3（AWG3）** 解读。LogC3 决定如何编码曝光，AWG3 决定 RGB 数值对应的颜色。两项可以分别验证。

**目前，实验版的 48 段 Gamma 曲线已确认进入 C4K 内录。全链路机内 AWG3 仍未通过彩色实拍验收。** 已有机内色度处理会改变画面；对两组六参数组合的原片测量显示，实际颜色偏移均偏离目标。此仓库发布研究数据、复算工具和后期色域转换参考。

| 问题 | 结果 | 证据 |
| --- | --- | --- |
| 机内改动能否影响录制 Gamma？ | 普通 Gamma 开启时，把曲线段增量乘以 7/8，记录亮度的分块 RMS 变化为 46.925 码。旁路该级后，同样扰动只差 0.016 码。 | [五条实拍数据](data/gamma.csv) · [配对差值](data/gamma-differences.csv) |
| 菜单标记 AWG3，成片颜色就准确吗？ | v9 近似仅调色度。按两家原色复算，饱和红、蓝样本的正确换算还要求编码亮度分别变化约 −94 和 +40 码。 | [标准换算与示例](docs/colour.md) |
| LIMAT 能否控制内录颜色？ | 干预该颜色处理级，原片的 RGB′ 确实变化。两次六参数实验的系数相对误差约为 2.57 和 2.14。输入色域和处理顺序仍待识别。 | [实验条件与误差定义](docs/experiments.md) |
| ISO 和 EI 能否互相代替？ | EI 800 指参考曲线。ISO 500/3200 是实验档的低、高基准设计目标，模拟增益和实际切换点需要独立证据。 | [黑场测量](data/dark-field.csv) |
| 从录像端倒查有什么进展？ | 已离线回放原厂录像描述信息的传递，八个字段核对通过。它是否指向 C4K 主画面、位于色度抽样之前，仍待实机验证。 | [验证设计](docs/experiments.md#录像输入与验收) |

## LIMAT 实验与错误路线

[按轮次阅读实验与撤回记录](docs/limat-history.md)。其中保留了 Gamma 顺序实验的相反排序、能重复的单字段和两字段结果，以及两次六字段装片失败的证据。可下载[六字段配对数据](data/limat-paired-fields.csv)和[四组 Gamma 顺序对照](data/limat-order.csv)。

## 复算结果

在仓库根目录运行，无需相机或原厂固件。脚本仅使用 Python 3 标准库。

```sh
python3 tools/verify.py
```

脚本从两家公开的原色坐标计算 3×3 矩阵，再从去除空间坐标后的统计量重新拟合第一组录像结果。第二组可从公开的六项舍入值重算相对误差。[数据字典与脱敏范围](docs/data.md)

## 在后期使用

对已确认采用 **LogC3 EI 800 曲线、V-Gamut 原色** 的源素材，可用仓库内的 DCTL 转成 LogC3 / AWG3，再按常规 ARRI 色彩管理流程处理。源素材须关闭 v9 的 AWG3 色度近似。针对原厂 V-Log 素材应先正确识别其传递函数。[DCTL 文件](color/LogC3_VGamut_to_AWG3.dctl) · [节点位置与适用范围](docs/colour.md)

研究主体是初代 S5。原厂支持 LogC3 的 S1II 仅提供曲线族的对照。这里的资料用于独立影像研究，公开快照整理于 2026 年 12 月。

**English summary.** The modified recording gamma stage affects internal C4K footage on the first-generation LUMIX S5. Accurate in-camera AWG3 remains unverified. The repository includes anonymized measurements, a reproducible numerical comparison and a reference DCTL for confirmed LogC3 / V-Gamut inputs.
