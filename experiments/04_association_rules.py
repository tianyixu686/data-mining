# -*- coding: utf-8 -*-
"""04 实验二：购物篮关联规则挖掘
   4a 纯购买篮（商品级+品类级）：报告稀疏性发现
   4b 购买∪加购扩展篮（品类级）：主规则集
"""
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from mlxtend.frequent_patterns import apriori, association_rules
import plot_style as ps

ps.setup()
OUT = '/home/xzx/data-mining-report/experiments/output'
import os
os.makedirs(OUT, exist_ok=True)

df = pd.read_parquet('/home/xzx/data-mining-report/data/user_behavior.parquet')


def make_baskets(events, col):
    """events: 用于构造购物篮的行为子集；col: item_id 或 category_id"""
    b = events.groupby('user_id')[col].apply(lambda s: set(s.unique()))
    items = sorted(set().union(*b))
    onehot = pd.DataFrame(False, index=b.index, columns=[str(i) for i in items])
    for uid, s in b.items():
        onehot.loc[uid, [str(i) for i in s]] = True
    return onehot.astype('bool')


def auto_support(onehot, supports, target_range=(40, 1500)):
    for ms in supports:
        freq = apriori(onehot, min_support=ms, use_colnames=True, low_memory=True)
        if target_range[0] <= len(freq) <= target_range[1]:
            return ms, freq
    return ms, freq


def fmt(rules, n=15):
    t = rules.head(n).copy()
    t['规则'] = (t.antecedents.apply(lambda s: ','.join(map(str, sorted(s)))) + ' → ' +
                 t.consequents.apply(lambda s: ','.join(map(str, sorted(s)))))
    return t[['规则', 'support', 'confidence', 'lift']].round(4)


# ================= 4a 纯购买篮 =================
buy = df[df.behavior == 'buy']
n_baskets = buy.user_id.nunique()
print('纯购买篮数:', n_baskets, '| 购买记录:', len(buy), '| 平均篮内商品: %.2f' % (len(buy) / n_baskets))

oh_items = make_baskets(buy, 'item_id')
print('商品级: 篮数 %d × 商品数 %d' % oh_items.shape)
ms_i, freq_i = auto_support(oh_items, [0.0005, 0.0008, 0.001, 0.0015, 0.002, 0.003])
len_i = freq_i['itemsets'].apply(len)
print('min_support=%.4f -> 频繁项集 %d（其中≥2元的 %d 个）' % (ms_i, len(freq_i), (len_i >= 2).sum()))
rules_i = association_rules(freq_i, metric='lift', min_threshold=1.0)
rules_i = rules_i[rules_i.confidence >= 0.05].sort_values('lift', ascending=False)
print('商品级规则数(conf≥0.05):', len(rules_i))
if len(rules_i):
    print(fmt(rules_i, 8).to_string())

oh_cat = make_baskets(buy, 'category_id')
print('\n品类级(纯购买): 篮数 %d × 品类数 %d' % oh_cat.shape)
ms_c0, freq_c0 = auto_support(oh_cat, [0.002, 0.003, 0.004, 0.006, 0.008], target_range=(60, 2000))
rules_c0 = association_rules(freq_c0, metric='lift', min_threshold=1.0)
rules_c0 = rules_c0[rules_c0.confidence >= 0.05].sort_values('lift', ascending=False)
print('min_support=%.4f -> 频繁项集 %d, 规则数: %d' % (ms_c0, len(freq_c0), len(rules_c0)))
print(fmt(rules_c0, 6).to_string())

# ================= 4b 购买∪加购扩展篮（品类级） =================
buycart = df[df.behavior.isin(['buy', 'cart'])]
n_b2 = buycart.user_id.nunique()
print('\n购买∪加购篮数:', n_b2, '| 记录:', len(buycart), '| 平均篮内品类: %.2f' % (len(buycart) / n_b2))
oh_cat2 = make_baskets(buycart, 'category_id')
print('品类级(购买∪加购): 篮数 %d × 品类数 %d' % oh_cat2.shape)
ms_c2, freq_c2 = auto_support(oh_cat2, [0.004, 0.006, 0.008, 0.01, 0.015, 0.02], target_range=(60, 2000))
rules_c2 = association_rules(freq_c2, metric='lift', min_threshold=1.0)
rules_c2 = rules_c2[rules_c2.confidence >= 0.05].sort_values('lift', ascending=False)
print('min_support=%.4f -> 频繁项集 %d, 规则数: %d' % (ms_c2, len(freq_c2), len(rules_c2)))
print(fmt(rules_c2, 10).to_string())

# ---------- 保存 ----------
fmt(rules_c2).to_csv(f'{OUT}/rules_categories_top15.csv', index=False)
fmt(rules_c0, 15).to_csv(f'{OUT}/rules_buy_only_top15.csv', index=False)
with open(f'{OUT}/rules_categories_top15.md', 'w') as f:
    f.write('# 品类级 Top 15 关联规则（购买∪加购扩展篮）\n\n')
    f.write(fmt(rules_c2).to_markdown(index=False))
with open(f'{OUT}/rules_buy_only_top15.md', 'w') as f:
    f.write('# 品类级关联规则（纯购买篮）\n\n')
    f.write(fmt(rules_c0).to_markdown(index=False))

# ---------- 图表 ----------
# fig10: 扩展篮规则分布 支持度×置信度×提升度
top_c = rules_c2.head(60)
fig, ax = plt.subplots(figsize=(7.5, 4.6))
sc = ax.scatter(top_c.support, top_c.confidence, s=22, c=top_c.lift,
                cmap='Blues', vmin=1, vmax=top_c.lift.quantile(0.98), edgecolors='white', lw=0.5)
ps.style_ax(ax)
ax.set_xlabel('支持度 support'); ax.set_ylabel('置信度 confidence')
ax.set_title('品类级关联规则分布（购买∪加购，颜色=提升度）')
cb = fig.colorbar(sc, ax=ax, pad=0.02); cb.set_label('提升度 lift')
for _, r in top_c.nlargest(2, 'lift').iterrows():
    ant = ','.join(map(str, sorted(r.antecedents)))
    con = ','.join(map(str, sorted(r.consequents)))
    ax.annotate(f'{ant}→{con}', (r.support, r.confidence), xytext=(6, 6),
                textcoords='offset points', fontsize=7.5, color=ps.INK2)
fig.tight_layout()
fig.savefig(f'{OUT}/fig10_rules_scatter.png', bbox_inches='tight')

# fig11: Top 10 规则提升度条形图
top10 = fmt(rules_c2, 10).iloc[::-1]
fig, ax = plt.subplots(figsize=(8.5, 4.4))
bars = ax.barh(top10['规则'], top10['lift'], color=ps.BLUE_RAMP[4], height=0.62)
ps.style_ax(ax)
ax.set_xlabel('提升度 lift')
ax.set_title('品类级 Top 10 强关联规则（购买∪加购扩展篮）')
for r, v in zip(bars, top10['lift']):
    ax.annotate(f'{v:.2f}', (v, r.get_y() + r.get_height() / 2),
                xytext=(4, 0), textcoords='offset points', va='center', fontsize=8.5, color=ps.INK2)
fig.tight_layout()
fig.savefig(f'{OUT}/fig11_rules_top10.png', bbox_inches='tight')

# fig12: 两种篮构造的规则数量对比（小多图：频繁项集数、规则数）
fig, axes = plt.subplots(1, 2, figsize=(8.5, 3.4))
labels = ['纯购买篮', '购买∪加购篮']
for ax, vals, t in [(axes[0], [len(freq_c0), len(freq_c2)], '频繁项集数'),
                    (axes[1], [len(rules_c0), len(rules_c2)], '强关联规则数')]:
    bars = ax.bar(labels, vals, color=[ps.CAT[0], ps.CAT[2]], width=0.5)
    ps.style_ax(ax)
    ax.set_title(t, loc='left', fontsize=11, color=ps.INK2)
    ps.label_above(ax, bars, [f'{v}' for v in vals], dy=12)
    ax.set_ylim(0, max(vals) * 1.25)
fig.suptitle('篮构造方式对规则挖掘的影响（品类级）', fontsize=12)
fig.tight_layout()
fig.savefig(f'{OUT}/fig12_basket_compare.png', bbox_inches='tight')

print('\n实验二完成。')
