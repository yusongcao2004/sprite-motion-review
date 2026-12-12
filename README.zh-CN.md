# Sprite motion review

[English](README.md) · 简体中文 · [Deutsch](README.de.md)

我用一段六帧的机器人行走动画来检查四件肉眼容易漏掉的事。机器人朝向对吗？姿势是否按顺序播放，循环重新开始时也一样？向左走是不是向右走的镜像？踩在地上的那只脚是否保持不动？

![The three robot walks, facing right and left, at native size and 3× zoom](contact-sheet.png)

我用 `steady` 作为参考。在 `reversed` 的向左那一行里，鼻子仍然朝左，但姿势是倒着播放的。在 `slide` 里，我把第 1 帧中着地的青色脚尖挪了位置。橙色鼻子、黄铜铆钉和两种脚尖颜色是检查器读取的标记点。[姿势表和脚部测量数据在 answers.md 里。](answers.md)

## 检查一段行走

我在 macOS 上从仓库根目录运行这些命令，用的是 Python 3.9.6 和 Pillow 11.3.0。它们默认使用 `/usr/bin/python3`。如果我的 Pillow 装在另一个 Python 环境里，我会先把 `PYTHON` 环境变量设成那个解释器。

```sh
"${PYTHON:-/usr/bin/python3}" -B contact-sheet.py check frames/steady
```

对这 12 帧，我得到 `PASS steady`，退出码为 0。为了看检查器能不能抓到放错位置的脚尖，我对 `slide` 运行同样的检查。

```sh
"${PYTHON:-/usr/bin/python3}" -B contact-sheet.py check frames/slide
```

我得到四条发现，退出码为 1。第一条是 `SLIDE right 0->1 near 2 px`。在帧内，脚尖从第 12 列移到第 13 列，同时机器人向右前进了一个像素。在地面上，脚尖从第 12 列移到了第 14 列。无法读取或无效的帧会给出退出码 2。

## 重新绘制示例

我为这 36 帧和联系表（contact sheet）新建一个临时目录。这几行我在同一个 shell 里运行。

```sh
work=$(mktemp -d)
"${PYTHON:-/usr/bin/python3}" -B draw-frames.py "$work/frames"
"${PYTHON:-/usr/bin/python3}" -B contact-sheet.py sheet "$work/frames" "$work/review.png"
```

## 运行测试

```sh
tests/run.sh
```

这些测量数据我只用于这套调色板、这六个侧视姿势，以及每帧前进一个像素的情况。我没有测试过人在没有辅助的情况下能否发现这两种错误。
