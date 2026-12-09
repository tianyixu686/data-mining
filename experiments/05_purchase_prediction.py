# -*- coding: utf-8 -*-
"""05 实验三：用户购买行为预测（用户-商品级：预测用户是否购买所浏览商品）
   正例：(用户,商品) 购买对；负例：浏览但未购买对（负采样）
   特征：用户-商品交互（pv/加购/收藏次数）、商品热度、品类热度、用户活跃度
   模型对比：逻辑回归 / 决策树 / 随机森林 / XGBoost（类别不平衡处理）
"""
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from sklearn.model_selection import train_test_split, StratifiedKFold, cross_val_score
from sklearn.linear_model import LogisticRegression
from sklearn.tree import DecisionTreeClassifier
from sklearn.ensemble import RandomForestClassifier
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import (accuracy_score, precision_score, recall_score,
                             f1_score, roc_auc_score, roc_curve)
from xgboost import XGBClassifier
import plot_style as ps

ps.setup()
OUT = '/home/xzx/data-mining-report/experiments/output'
import os
os.makedirs(OUT, exist_ok=True)

df = pd.read_parquet('/home/xzx/data-mining-report/data/user_behavior.parquet')
CUTOFF = pd.Timestamp('2017-12-01')

# ---------- 构造正负例对 ----------
buy = df[df.behavior == 'buy']
pos_pairs = buy.groupby(['user_id', 'item_id'])['datetime'].min().reset_index()  # 正例：首次购买时间
neg_pool = df[(df.behavior == 'pv') & (df.datetime < CUTOFF)] \
    .groupby(['user_id', 'item_id']).size().reset_index()[['user_id', 'item_id']]
pos_set = set(zip(pos_pairs.user_id, pos_pairs.item_id))
neg_pool = neg_pool[~neg_pool.apply(lambda r: (r.user_id, r.item_id) in pos_set, axis=1)]
print('正例(购买对):', len(pos_pairs), '| 负例池(pv 对):', len(neg_pool))

rng = np.random.RandomState(42)
neg = neg_pool.sample(n=80000, random_state=42).copy()
neg['ref'] = CUTOFF
pos_pairs['ref'] = pos_pairs['datetime']
pairs = pd.concat([pos_pairs[['user_id', 'item_id', 'ref']],
                   neg[['user_id', 'item_id', 'ref']]], ignore_index=True)
pairs['label'] = np.concatenate([np.ones(len(pos_pairs)), np.zeros(len(neg))]).astype(int)
pairs['pair_id'] = np.arange(len(pairs))
print('训练对总数:', len(pairs), '| 正例率: %.2f%%' % (pairs.label.mean() * 100))

# ---------- 特征构造（参考时刻前 + 热度特征排除自身事件，防止泄漏） ----------
cat = df[['item_id', 'category_id']].drop_duplicates('item_id')
pairs = pairs.merge(cat, on='item_id', how='left')
evt = df[df.datetime < CUTOFF].rename(columns={'datetime': 'dt_evt'}).copy()

# (1) 用户-商品交互：pv/加购/收藏次数（参考时刻前）
act = evt[evt.behavior.isin(['pv', 'cart', 'fav'])]
m = pairs[['pair_id', 'user_id', 'item_id', 'ref']].merge(
    act[['user_id', 'item_id', 'dt_evt', 'behavior']], on=['user_id', 'item_id'], how='left')
m = m[m.dt_evt < m['ref']]
ui = m.groupby('pair_id').agg(
    user_pv_item=('behavior', lambda s: (s == 'pv').sum()),
    user_cart_item=('behavior', lambda s: (s == 'cart').sum()),
    user_fav_item=('behavior', lambda s: (s == 'fav').sum()),
).reset_index()
del m
pairs = pairs.merge(ui, on='pair_id', how='left').fillna(0)

# (2) 商品/品类热度：他人（非本人）的事件数，参考时刻前，防止自身事件泄漏
def pop_feat(pairs, events, key_cols, val):
    e = events.rename(columns={'user_id': 'user_id_o'})
    keys_here = [c for c in key_cols if c != 'user_id']
    p = pairs[['pair_id', 'user_id'] + keys_here + ['ref']].merge(
        e[key_cols + ['user_id_o', 'dt_evt']], on=key_cols, how='left')
    p = p[(p.dt_evt < p['ref']) & (p.user_id != p.user_id_o)]
    return p.groupby('pair_id').size().rename(val)

for bh, key, name in [('pv', ['item_id'], 'item_pv'),
                      ('cart', ['item_id'], 'item_cart'),
                      ('buy', ['item_id'], 'item_buy'),
                      ('buy', ['category_id'], 'cat_buy'),
                      ('pv', ['category_id'], 'cat_pv')]:
    pairs = pairs.merge(pop_feat(pairs, evt[evt.behavior == bh], key, name),
                        on='pair_id', how='left').fillna(0)

# (3) 品类偏好：本人在目标品类的浏览数（参考时刻前）
p = pairs[['pair_id', 'user_id', 'category_id', 'ref']].merge(
    evt[evt.behavior == 'pv'][['user_id', 'category_id', 'dt_evt']],
    on=['user_id', 'category_id'], how='left')
p = p[p.dt_evt < p['ref']]
pairs = pairs.merge(p.groupby('pair_id').size().rename('user_cat_pv'),
                    on='pair_id', how='left').fillna(0)
del p

# (3) 用户活跃度（截止日前，用户级画像）
user_act = df[df.datetime < CUTOFF].groupby('user_id').agg(
    user_pv=('behavior', lambda s: (s == 'pv').sum()),
    user_cart=('behavior', lambda s: (s == 'cart').sum()),
    user_buy=('behavior', lambda s: (s == 'buy').sum()),
    user_days=('datetime', 'nunique'),
).reset_index()
pairs = pairs.merge(user_act, on='user_id', how='left')

FEATS = ['user_pv_item', 'user_cart_item', 'user_fav_item', 'item_pv', 'item_cart',
         'item_buy', 'cat_buy', 'cat_pv', 'user_pv', 'user_cart', 'user_buy',
         'user_days', 'user_cat_pv']
X, y = pairs[FEATS].fillna(0), pairs['label']
print('特征矩阵:', X.shape)

# ---------- 模型对比 ----------
X_tr, X_te, y_tr, y_te = train_test_split(X, y, test_size=0.3, stratify=y, random_state=42)
pos_ratio = (y_tr == 0).sum() / (y_tr == 1).sum()
print('训练集正负比(用于 scale_pos_weight):', round(pos_ratio, 2))

models = {
    '逻辑回归': make_pipeline(StandardScaler(), LogisticRegression(max_iter=3000)),
    '决策树': DecisionTreeClassifier(max_depth=6, class_weight='balanced', random_state=42),
    '随机森林': RandomForestClassifier(n_estimators=300, max_depth=14, min_samples_leaf=5,
                                      class_weight='balanced_subsample',
                                      n_jobs=-1, random_state=42),
    'XGBoost': XGBClassifier(n_estimators=300, max_depth=7, learning_rate=0.08,
                             scale_pos_weight=pos_ratio, subsample=0.9,
                             colsample_bytree=0.8, eval_metric='logloss',
                             random_state=42, n_jobs=-1),
}

rows = []
for name, m in models.items():
    m.fit(X_tr, y_tr)
    p = m.predict(X_te)
    pr = m.predict_proba(X_te)[:, 1]
    rows.append(dict(模型=name,
                     准确率=accuracy_score(y_te, p),
                     精确率=precision_score(y_te, p),
                     召回率=recall_score(y_te, p),
                     F1=f1_score(y_te, p),
                     AUC=roc_auc_score(y_te, pr)))
res = pd.DataFrame(rows).round(4)
print('\n测试集评估:\n', res.to_string(index=False))

print('\n5 折交叉验证 AUC:')
for name, m in models.items():
    aucs = cross_val_score(m, X, y, cv=StratifiedKFold(5, shuffle=True, random_state=42),
                           scoring='roc_auc', n_jobs=-1)
    print('  %-6s %.4f ± %.4f' % (name, aucs.mean(), aucs.std()))

# ---------- 特征消融：去掉用户-商品交互特征 ----------
FEATS_NO_UI = [f for f in FEATS if f not in ('user_pv_item', 'user_cart_item', 'user_fav_item')]
rf_abl = RandomForestClassifier(n_estimators=300, max_depth=14, min_samples_leaf=5,
                                class_weight='balanced_subsample', n_jobs=-1, random_state=42)
aucs_abl = cross_val_score(rf_abl, X[FEATS_NO_UI], y,
                           cv=StratifiedKFold(5, shuffle=True, random_state=42),
                           scoring='roc_auc', n_jobs=-1)
aucs_full = cross_val_score(models['随机森林'], X[FEATS], y,
                            cv=StratifiedKFold(5, shuffle=True, random_state=42),
                            scoring='roc_auc', n_jobs=-1)
print('\n特征消融（随机森林 5 折 AUC）:')
print('  全特征 %.4f ± %.4f' % (aucs_full.mean(), aucs_full.std()))
print('  仅热度+用户画像（无交互特征） %.4f ± %.4f' % (aucs_abl.mean(), aucs_abl.std()))

res.to_csv(f'{OUT}/prediction_metrics.csv', index=False)
with open(f'{OUT}/prediction_metrics.md', 'w') as f:
    f.write('# 购买行为预测：模型对比（用户-商品级，测试集）\n\n')
    f.write(res.to_markdown(index=False))
    f.write('\n\n注：正例为用户实际购买过的 (用户,商品) 对，负例为浏览未购买对（负采样 8 万），'
            '特征为参考时刻前的交互计数与热度特征。\n')

# ---------- 图表 ----------
# fig13: ROC 曲线
fig, ax = plt.subplots(figsize=(6.5, 5))
for i, (name, m) in enumerate(models.items()):
    pr = m.predict_proba(X_te)[:, 1]
    fpr, tpr, _ = roc_curve(y_te, pr)
    auc = roc_auc_score(y_te, pr)
    ax.plot(fpr, tpr, color=ps.CAT[i], lw=2, label=f'{name} (AUC={auc:.3f})')
ax.plot([0, 1], [0, 1], color=ps.BASE, lw=1.2, ls='--', label='随机猜测')
ps.style_ax(ax)
ax.set_xlabel('假正率 FPR'); ax.set_ylabel('真正率 TPR')
ax.set_title('购买行为预测 ROC 曲线对比（用户-商品级）')
ax.legend(frameon=False, fontsize=9, loc='lower right')
fig.tight_layout()
fig.savefig(f'{OUT}/fig13_roc.png', bbox_inches='tight')

# fig14: 随机森林特征重要性
rf = models['随机森林']
imp = pd.Series(rf.feature_importances_, index=FEATS).sort_values()
fig, ax = plt.subplots(figsize=(7, 4.4))
bars = ax.barh(imp.index, imp.values, color=ps.BLUE_RAMP[4], height=0.6)
ps.style_ax(ax)
ax.set_xlabel('特征重要性')
ax.set_title('随机森林特征重要性')
for r, v in zip(bars, imp.values):
    ax.annotate(f'{v:.3f}', (v, r.get_y() + r.get_height() / 2),
                xytext=(4, 0), textcoords='offset points',
                va='center', fontsize=8.5, color=ps.INK2)
fig.tight_layout()
fig.savefig(f'{OUT}/fig14_feature_importance.png', bbox_inches='tight')
imp.to_csv(f'{OUT}/feature_importance.csv', header=['importance'])

print('\n实验三（用户-商品级）完成。')
