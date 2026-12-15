# -*- coding: utf-8 -*-
"""
基于 final_exam_movies.csv 清洗后的数据绘制两张高清 PNG 图
=========================================================
图 1：各电影类型的平均评分排行（柱状图，降序）
图 2：各观看渠道的占比分布（饼图）
两张图 dpi=200，标题为结论式中文标题，保存后均调用 plt.close() 防止重影。
"""

import os

import matplotlib
# 先指定 Agg 后端：无图形界面也能正常出图，避免 mac/Windows 弹窗阻塞。
matplotlib.use("Agg")

import matplotlib.pyplot as plt
from matplotlib import font_manager
import numpy as np
import pandas as pd

# ============================================================
# 一、字体配置：Windows / macOS 自动选可用中文字体，杜绝 □□□ 小方框
# ============================================================

def setup_chinese_font():
    """
    按优先级挑一个系统里真实存在的中文字体，并设置负号正常显示。
    候选顺序：Windows 微软雅黑/黑体 -> macOS 苹方/黑体/Arial Unicode
              -> 跨平台思源黑体/文泉驿 -> 直接注册常见字体文件。
    """
    candidates = [
        "Microsoft YaHei",      # Windows 微软雅黑（首选）
        "SimHei",               # Windows 黑体
        "PingFang SC",          # macOS 苹方
        "Heiti SC",             # macOS 黑体
        "Arial Unicode MS",     # macOS 备选
        "Noto Sans CJK SC",     # Linux / 跨平台思源黑体
        "WenQuanYi Micro Hei",  # Linux 文泉驿
    ]

    installed = {f.name for f in font_manager.fontManager.ttflist}
    chosen = next((name for name in candidates if name in installed), None)

    # 若按名字没找到（例如某些精简版系统），再按常见字体文件路径注册一次。
    if chosen is None:
        font_paths = [
            r"C:\Windows\Fonts\msyh.ttc",
            r"C:\Windows\Fonts\simhei.ttf",
            "/System/Library/Fonts/PingFang.ttc",
            "/Library/Fonts/Arial Unicode.ttf",
            "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
        ]
        for path in font_paths:
            if os.path.exists(path):
                font_manager.fontManager.addfont(path)
                chosen = font_manager.FontProperties(fname=path).get_name()
                break

    # 兜底：即使一个都没找到，也把候选名全塞进去，至少不会因字体报错中断。
    plt.rcParams["font.family"] = "sans-serif"
    plt.rcParams["font.sans-serif"] = ([chosen] if chosen else []) + candidates + ["DejaVu Sans"]
    # 关键：让负号显示为 "-"，而不是被当成缺字画成小方框。
    plt.rcParams["axes.unicode_minus"] = False
    return chosen


FONT_USED = setup_chinese_font()
print(f"使用字体：{FONT_USED or '候选字体列表（未检测到系统字体）'}")

# ============================================================
# 二、配置区
# ============================================================

CSV_PATH = r"C:\Users\Admin\Desktop\教师文件\final_exam_movies.csv"
OUTPUT_DIR = r"C:\Users\Admin\WorkBuddy\2026-12-15-10-47-43"

# 图 1：按【电影类型】看【平均评分】排行；图 2：看【观看渠道】占比。
BAR_GROUP_COL = "genre"
BAR_TARGET_COL = "rating_10"
PIE_GROUP_COL = "watch_channel"

# 输出文件名（保存在工作区根目录）
BAR_PNG = os.path.join(OUTPUT_DIR, "图1_各类型平均评分排行.png")
PIE_PNG = os.path.join(OUTPUT_DIR, "图2_观看渠道占比.png")

# ============================================================
# 三、读取并清洗数据（与 clean_and_analyze_movies.py 逻辑完全一致）
# ============================================================

df = pd.read_csv(CSV_PATH, encoding="utf-8-sig")

# 数值列强制转数字，无法解析的变为 NaN，随后统一删除。
for col in ["duration_min", "rating_10", "cost_yuan"]:
    df[col] = pd.to_numeric(df[col], errors="coerce")

# 1) 按 record_id 去重；2) 删关键列空值；3) 剔除评分越界与时长为负的异常行。
KEY_COLS = ["genre", "duration_min", "rating_10", "cost_yuan", "would_recommend"]
df = df.drop_duplicates(subset=["record_id"], keep="first")
df = df.dropna(subset=KEY_COLS, how="any")
df = df[df["rating_10"].between(0, 10) & (df["duration_min"] > 0)].reset_index(drop=True)
print(f"清洗后有效数据：{len(df)} 条")

# ============================================================
# 四、图 1：柱状图 —— 各类型平均评分从高到低
# ============================================================

# groupby 聚合出每组的均值，再降序排序。
bar_data = (
    df.groupby(BAR_GROUP_COL)[BAR_TARGET_COL]
      .mean()
      .sort_values(ascending=False)
      .round(2)
)

labels = bar_data.index.tolist()
values = bar_data.values

fig, ax = plt.subplots(figsize=(10, 6))

# 用渐变色区分高低：评分越高颜色越暖（红橙），越低越冷（蓝灰）。
colors = plt.cm.coolwarm(np.linspace(0.85, 0.05, len(values)))
bars = ax.bar(labels, values, color=colors, edgecolor="white", linewidth=0.8, width=0.62)

# 柱顶标注精确数字（保留两位小数），自动略高于柱顶避免重叠。
for bar, val in zip(bars, values):
    ax.text(
        bar.get_x() + bar.get_width() / 2,
        val + 0.08,
        f"{val:.2f}",
        ha="center", va="bottom", fontsize=11, fontweight="bold", color="#333333",
    )

# 纵轴从 0 起步，并预留顶部空间给数字标签；明确写出单位「分」。
ax.set_ylim(0, values.max() * 1.18)
ax.set_ylabel("平均评分（分，满分10分）", fontsize=12)
ax.set_xlabel("电影类型", fontsize=12)

# 结论式标题：把最高和最低直接写进标题，一眼看到结论。
title_1 = f"{labels[0]}评分最高（{values[0]:.2f}分），{labels[-1]}最低（{values[-1]:.2f}分）"
ax.set_title(title_1, fontsize=16, fontweight="bold", pad=16)

ax.grid(axis="y", linestyle="--", alpha=0.35)
ax.set_axisbelow(True)  # 网格线置于柱形下方
for side in ["top", "right"]:
    ax.spines[side].set_visible(False)

fig.tight_layout()
fig.savefig(BAR_PNG, dpi=200, bbox_inches="tight", facecolor="white")
plt.close(fig)  # 关闭当前图，防止与下一张图重影
print(f"已保存：{BAR_PNG}")

# ============================================================
# 五、图 2：饼图 —— 各观看渠道占比
# ============================================================

pie_counts = df[PIE_GROUP_COL].value_counts()
pie_labels = pie_counts.index.tolist()
pie_pct = (pie_counts / pie_counts.sum() * 100).round(1)

fig, ax = plt.subplots(figsize=(8, 8))

# autopct="%1.1f%%" 自动在扇区上标出保留 1 位小数的百分比。
# 只突出占比最大的那块（explode），其余保持原位。
explode = [0.06 if i == 0 else 0 for i in range(len(pie_counts))]

ax.pie(
    pie_counts,
    labels=pie_labels,
    autopct="%1.1f%%",
    startangle=90,
    counterclock=False,      # 顺时针排列，视觉上从大到小
    explode=explode,
    shadow=False,
    textprops={"fontsize": 12},
    pctdistance=0.75,
    wedgeprops={"edgecolor": "white", "linewidth": 2},
)

ax.axis("equal")  # 保证是正圆而不是椭圆

# 结论式标题：最高与最低占比直接写进标题。
title_2 = (
    f"{pie_labels[0]}占比最高（{pie_pct.iloc[0]:.1f}%），"
    f"{pie_labels[-1]}最低（{pie_pct.iloc[-1]:.1f}%）"
)
ax.set_title(title_2, fontsize=16, fontweight="bold", pad=20)

fig.tight_layout()
fig.savefig(PIE_PNG, dpi=200, bbox_inches="tight", facecolor="white")
plt.close(fig)  # 关闭当前图，释放内存
print(f"已保存：{PIE_PNG}")

print("两张图均已生成完毕。")
