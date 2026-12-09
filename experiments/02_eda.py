# -*- coding: utf-8 -*-
"""02 探索性数据分析（EDA）与图表"""
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import plot_style as ps

ps.setup()
OUT = '/home/xzx/data-mining-report/experiments/output'
import os
os.makedirs(OUT, exist_ok=True)

df = pd.read_parquet('/home/xzx/data-mining-report/data/user_behavior.parquet')
df['date'] = df.datetime.dt.date
B = ps.BEHAVIOR_COLOR
CN = ps.BEHAVIOR_CN

# ---------------- fig1 行为类型分布 ----------------
fig, ax = plt.subplots(figsize=(7, 4))
order = ['pv', 'cart', 'fav', 'buy']
counts = df.behavior.value_counts().reindex(order)
total = len(df)
rects = ax.bar([CN[b] for b in order], counts.values, color=[B[b] for b in order], width=0.62)
ps.style_ax(ax)
ax.set_ylabel('记录数')
ax.set_title('行为类型分布')
ps.label_above(ax, rects,
               ['{:,.0f}\n({:.1f}%)'.format(c, c / total * 100) for c in counts.values], dy=15000)
ax.set_ylim(0, counts.max() * 1.18)
fig.tight_layout()
fig.savefig(f'{OUT}/fig1_behavior_dist.png', bbox_inches='tight')

# ---------------- fig2 每周行为量趋势（小多图，不用双轴） ----------------
weekly = df.groupby([pd.Grouper(key='datetime', freq='W-MON'), 'behavior']).size().unstack().fillna(0)
fig, axes = plt.subplots(2, 1, figsize=(9, 5.5), sharex=True)
for ax, b, title in [(axes[0], 'pv', '浏览量（pv）'), (axes[1], 'buy', '购买量（buy）')]:
    ax.plot(weekly.index, weekly[b], color=B[b], lw=2)
    ps.style_ax(ax)
    ax.set_ylabel('记录数')
    ax.set_title(title, loc='left', fontsize=11, color=ps.INK2)
    ax.margins(x=0.01)
fig.suptitle('各周行为量趋势（2017-09 ~ 2018-08）', fontsize=12)
fig.tight_layout()
fig.savefig(f'{OUT}/fig2_weekly_trend.png', bbox_inches='tight')

# ---------------- fig3 Top 品类（顺序蓝阶，小多图） ----------------
buy_cat = df[df.behavior == 'buy'].groupby('category_id').size().sort_values(ascending=False).head(8)
pv_cat = df[df.behavior == 'pv'].groupby('category_id').size().sort_values(ascending=False).head(8)
ramp8 = ps.BLUE_RAMP[1:9]  # 深→浅（第1名最深）
fig, axes = plt.subplots(1, 2, figsize=(11, 3.8))
for ax, s, t in [(axes[0], buy_cat, 'Top 8 品类·购买次数'), (axes[1], pv_cat, 'Top 8 品类·浏览次数')]:
    bars = ax.barh([f'品类 {i}' for i in s.index][::-1], s.values[::-1],
                   color=list(reversed(ramp8)), height=0.66)
    ps.style_ax(ax)
    ax.set_title(t, loc='left', fontsize=11, color=ps.INK2)
    for r, v in zip(bars, s.values[::-1]):
        ax.annotate(f'{v:,.0f}', (r.get_width(), r.get_y() + r.get_height() / 2),
                    xytext=(4, 0), textcoords='offset points',
                    ha='left', va='center', fontsize=8.5, color=ps.INK2)
    ax.set_xlim(0, s.values.max() * 1.18)
    ax.grid(axis='y', alpha=0)
fig.tight_layout()
fig.savefig(f'{OUT}/fig3_top_category.png', bbox_inches='tight')

# ---------------- fig4 行为参与漏斗（顺序蓝阶） ----------------
stages = df.groupby('behavior').user_id.nunique().reindex(order)
labels = ['浏览过\n（pv）', '加购过\n（cart）', '收藏过\n（fav）', '购买过\n（buy）']
fig, ax = plt.subplots(figsize=(7, 4.2))
n = len(stages)
colors = [ps.BLUE_RAMP[0], ps.BLUE_RAMP[3], ps.BLUE_RAMP[6], ps.BLUE_RAMP[8]]
ax.barh(range(n), stages.values, color=colors, height=0.6)
for i, (v, l) in enumerate(zip(stages.values, labels)):
    ax.annotate(f'{v:,.0f}  ({v / df.user_id.nunique() * 100:.1f}%)',
                (v, i), xytext=(6, 0), textcoords='offset points',
                va='center', fontsize=9, color=ps.INK)
ax.set_yticks(range(n), labels)
ax.invert_yaxis()
ax.set_xlim(0, stages.max() * 1.22)
ps.style_ax(ax)
ax.set_title('各行为参与用户数（用户漏斗视角）')
ax.set_xlabel('用户数')
ax.annotate('注：加购与收藏为并行行为，非严格转化漏斗', (0.02, -0.16), xycoords='axes fraction',
            fontsize=8, color=ps.MUTED)
fig.tight_layout()
fig.savefig(f'{OUT}/fig4_funnel.png', bbox_inches='tight')

# ---------------- fig5 用户行为数分布 ----------------
u = df.groupby('user_id').size()
fig, ax = plt.subplots(figsize=(7, 3.8))
ax.hist(u, bins=60, color=ps.BLUE_RAMP[4], edgecolor='white', lw=0.3)
ps.style_ax(ax)
ax.set_yscale('log')
ax.set_xlabel('每用户行为记录数')
ax.set_ylabel('用户数（对数刻度）')
ax.set_title('用户行为活跃度分布')
ax.axvline(u.median(), color=ps.BASE, lw=1.2, ls='--')
ax.annotate(f'中位数 {u.median():.0f}', (u.median(), 1200), fontsize=9, color=ps.INK2)
fig.tight_layout()
fig.savefig(f'{OUT}/fig5_user_activity.png', bbox_inches='tight')

# ---------------- fig6 一天内行为活跃时段 ----------------
hours = df.groupby(df.datetime.dt.hour).size()
fig, ax = plt.subplots(figsize=(7, 3.6))
ax.plot(hours.index, hours.values, color=ps.CAT[0], lw=2)
ps.style_ax(ax)
ax.set_xticks(range(0, 24, 2))
ax.set_xlabel('小时')
ax.set_ylabel('记录数')
ax.set_title('一天内的行为活跃时段')
fig.tight_layout()
fig.savefig(f'{OUT}/fig6_hourly.png', bbox_inches='tight')

print('figs done:', sorted(os.listdir(OUT)))
