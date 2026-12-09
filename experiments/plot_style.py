# -*- coding: utf-8 -*-
"""共享图表样式：按 dataviz 规范（参考调色板 + 单轴 + 中性墨色 + 隐性网格）"""
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager

# 参考调色板（浅色表面 #fcfcfb）
SURFACE = '#fcfcfb'
INK, INK2, MUTED = '#0b0b0b', '#52514e', '#898781'
GRID, BASE = '#e1e0d9', '#c3c2b7'
# 分类色槽（固定顺序：蓝/橙/青/黄/品红/绿/紫/红）
CAT = ['#2a78d6', '#eb6834', '#1baf7a', '#eda100',
       '#e87ba4', '#008300', '#6250d6', '#e34948']
# 顺序蓝阶（从浅到深）
BLUE_RAMP = ['#86b6ef', '#6da7ec', '#5598e7', '#3987e5',
             '#2a78d6', '#256abf', '#1c5cab', '#184f95', '#104281']
# 行为色固定映射（实体→色，不随排序变化）
BEHAVIOR_COLOR = {'pv': CAT[0], 'cart': CAT[1], 'fav': CAT[2], 'buy': CAT[3]}
BEHAVIOR_CN = {'pv': '浏览 pv', 'cart': '加购 cart', 'fav': '收藏 fav', 'buy': '购买 buy'}


def setup():
    f = 'DejaVu Sans'
    for cand in ('Noto Sans CJK SC', 'Noto Sans CJK JP', 'Noto Serif CJK SC', 'Noto Serif CJK JP'):
        if any(cand in x.name for x in font_manager.fontManager.ttflist):
            f = cand
            break
    plt.rcParams.update({
        'font.sans-serif': [f, 'DejaVu Sans'],
        'axes.unicode_minus': False,
        'figure.facecolor': 'white',
        'axes.facecolor': SURFACE,
        'text.color': INK, 'axes.labelcolor': INK2,
        'xtick.color': MUTED, 'ytick.color': MUTED,
        'axes.edgecolor': BASE, 'grid.color': GRID, 'grid.linewidth': 0.8,
        'axes.spines.top': False, 'axes.spines.right': False,
        'figure.dpi': 150, 'savefig.dpi': 150,
    })


def style_ax(ax):
    ax.grid(axis='y', alpha=0.6)
    ax.set_axisbelow(True)


def label_above(ax, rects, texts, dy=2, size=8.5, color=INK2):
    """柱顶直接标注（中性墨色，不用系列色）"""
    for r, t in zip(rects, texts):
        ax.annotate(t, (r.get_x() + r.get_width() / 2, r.get_height() + dy),
                    ha='center', va='bottom', fontsize=size, color=color)
