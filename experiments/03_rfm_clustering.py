# -*- coding: utf-8 -*-
"""03 实验一：基于 RFM 的用户价值分群（K-means 聚类）"""
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from sklearn.preprocessing import StandardScaler
from sklearn.cluster import KMeans
from sklearn.metrics import silhouette_score
import plot_style as ps

ps.setup()
OUT = '/home/xzx/data-mining-report/experiments/output'
import os
os.makedirs(OUT, exist_ok=True)

df = pd.read_parquet('/home/xzx/data-mining-report/data/user_behavior.parquet')

# ---------- RFM 特征构造（仅购买行为） ----------
buy = df[df.behavior == 'buy']
ref_time = buy.datetime.max()
print('购买记录:', len(buy), '| 参考时间(now):', ref_time)
u = buy.groupby('user_id').agg(
    last=('datetime', 'max'),
    F=('item_id', 'count'),          # 购买频率
    M=('item_id', 'nunique'),        # 购买商品种类数
).reset_index()
u['R'] = (ref_time - u['last']).dt.days
buyers = u.copy()
print('有购买行为的用户:', len(buyers), '/ 总用户:', df.user_id.nunique())
print('RFM 描述:\n', buyers[['R', 'F', 'M']].describe().round(2).T[['mean', 'min', '50%', 'max']])

# ---------- 标准化 + 最优 K 选择 ----------
X = np.log1p(buyers[['R', 'F', 'M']].values)
X = StandardScaler().fit_transform(X)

ks = range(2, 8)
inertias, sils = [], []
for k in ks:
    km = KMeans(n_clusters=k, n_init=10, random_state=42)
    lab = km.fit_predict(X)
    inertias.append(km.inertia_)
    sils.append(silhouette_score(X, lab))
print('\nK=2..7 轮廓系数:', {k: round(s, 3) for k, s in zip(ks, sils)})

k_best = 4  # 兼顾轮廓系数（4:0.426 与 5:0.439 接近）与业务可解释性
print('选定 K =', k_best, '（K≥5 时仅对中价值簇进一步细分）')

# fig7: 肘部法则 + 轮廓系数
fig, axes = plt.subplots(1, 2, figsize=(9.5, 3.6))
axes[0].plot(list(ks), inertias, marker='o', ms=5, color=ps.CAT[0], lw=2)
ps.style_ax(axes[0]); axes[0].set_xlabel('K'); axes[0].set_ylabel('簇内平方和（SSE）')
axes[0].set_title('肘部法则', loc='left', fontsize=11, color=ps.INK2)
axes[1].plot(list(ks), sils, marker='o', ms=5, color=ps.CAT[1], lw=2)
ps.style_ax(axes[1]); axes[1].set_xlabel('K'); axes[1].set_ylabel('轮廓系数')
axes[1].set_title('轮廓系数（越大越好）', loc='left', fontsize=11, color=ps.INK2)
axes[1].axvline(k_best, color=ps.BASE, ls='--', lw=1.2)
axes[1].annotate(f'K={k_best}', (k_best, min(sils)), xytext=(4, 8),
                 textcoords='offset points', fontsize=9, color=ps.INK2)
fig.suptitle('聚类个数 K 的选择', fontsize=12)
fig.tight_layout()
fig.savefig(f'{OUT}/fig7_k_selection.png', bbox_inches='tight')

# ---------- 最终聚类 + 簇命名（按 F/M 价值分层，R 作辅助说明） ----------
km = KMeans(n_clusters=k_best, n_init=10, random_state=42)
buyers['cluster'] = km.fit_predict(X)

means = buyers.groupby('cluster')[['R', 'F', 'M']].mean()
tier = means.sort_values(['F', 'M']).index
tier_names = {tier[0]: '低活跃/流失风险买家', tier[1]: '尝试型买家',
              tier[2]: '活跃买家', tier[3]: '高价值客户（重度买家）'}
cluster_names = {int(c): tier_names[c] for c in means.index}
print('\n簇命名:', cluster_names)

# ---------- 簇画像（含行为特征） ----------
eng = df.groupby('user_id').agg(
    pv=('behavior', lambda s: (s == 'pv').sum()),
    cart=('behavior', lambda s: (s == 'cart').sum()),
    fav=('behavior', lambda s: (s == 'fav').sum()),
    active_days=('datetime', 'nunique'),
    n_cat=('category_id', 'nunique'),
).reset_index()
prof = buyers.merge(eng, on='user_id')
prof_summary = prof.groupby('cluster').agg(
    用户数=('user_id', 'size'),
    R_均值天=('R', 'mean'), F_均值=('F', 'mean'), M_均值=('M', 'mean'),
    pv均值=('pv', 'mean'), 加购均值=('cart', 'mean'), 收藏均值=('fav', 'mean'),
    活跃天数=('active_days', 'mean'), 购买品类数=('n_cat', 'mean'),
).round(2)
prof_summary['转化率%'] = (prof_summary['F_均值'] / prof_summary['pv均值'] * 100).round(2)
prof_summary['客户类型'] = prof_summary.index.map(cluster_names)
prof_summary = prof_summary.sort_values('用户数', ascending=False)
prof_summary.to_csv(f'{OUT}/rfm_cluster_summary.csv')
print('\n簇画像:\n', prof_summary)

# fig8: 簇画像雷达图（pv/加购/收藏/F/M 的 z 分数）
from math import pi
dims = ['pv均值', '加购均值', '收藏均值', 'F_均值', 'M_均值']
z = (prof_summary[dims] - prof_summary[dims].mean()) / prof_summary[dims].std()
angles = np.linspace(0, 2 * pi, len(dims), endpoint=False).tolist()
angles += angles[:1]
fig, ax = plt.subplots(figsize=(7, 6), subplot_kw=dict(polar=True))
ax.set_facecolor(ps.SURFACE)
for i, (ci, row) in enumerate(z.iterrows()):
    vals = row.values.tolist() + [row.values[0]]
    ax.plot(angles, vals, color=ps.CAT[i % 8], lw=2, label=f'{prof_summary.loc[ci, "客户类型"]}（{prof_summary.loc[ci, "用户数"]}人）')
    ax.fill(angles, vals, color=ps.CAT[i % 8], alpha=0.08)
ax.set_xticks(angles[:-1], [d.replace('均值', '') for d in dims], fontsize=10, color=ps.INK2)
ax.set_yticklabels([])
ax.grid(color=ps.GRID, lw=0.8)
ax.spines['polar'].set_color(ps.BASE)
ax.legend(loc='lower center', bbox_to_anchor=(0.5, -0.18), ncol=2, fontsize=9, frameon=False)
ax.set_title('各客户分群行为画像（标准化 z 分数）', pad=22)
fig.tight_layout()
fig.savefig(f'{OUT}/fig8_cluster_radar.png', bbox_inches='tight')

# fig9: 分群规模与价值对比（每簇 F、M 均值条形）
fig, ax = plt.subplots(figsize=(8, 4))
order = prof_summary.sort_values('F_均值').index
labels = [f'{prof_summary.loc[c, "客户类型"]}\n{prof_summary.loc[c, "用户数"]:,.0f} 人' for c in order]
x = np.arange(len(order))
w = 0.36
b1 = ax.bar(x - w/2, [prof_summary.loc[c, 'F_均值'] for c in order], w, color=ps.CAT[0], label='购买次数均值 F')
b2 = ax.bar(x + w/2, [prof_summary.loc[c, 'M_均值'] for c in order], w, color=ps.CAT[2], label='购买商品数均值 M')
ps.style_ax(ax)
ax.set_xticks(x, labels, fontsize=9)
ax.set_ylabel('均值')
ax.legend(frameon=False, fontsize=9)
ax.set_title('各分群购买频率与购买广度对比')
fig.tight_layout()
fig.savefig(f'{OUT}/fig9_cluster_fm.png', bbox_inches='tight')

print('\n实验一完成。')
