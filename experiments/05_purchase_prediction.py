# -*- coding: utf-8 -*-
"""05 实验三：用户购买行为预测（用户-商品级：预测用户是否购买所浏览商品）
   正例：(用户,商品) 购买对；负例：浏览但未购买对（负采样）
   特征：用户-商品交互（pv/加购/收藏次数）、商品热度、品类热度、用户活跃度
   模型对比：逻辑回归 / 决策树 / 随机森林 / XGBoost / Wide & Deep
"""
import os
from pathlib import Path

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
from wide_deep import WideDeepClassifier
import plot_style as ps

ps.setup()
ROOT = Path(__file__).resolve().parents[1]
OUT = Path(os.environ.get('PREDICTION_OUTPUT', ROOT / 'experiments' / 'output'))
OUT.mkdir(parents=True, exist_ok=True)
CPUS = int(os.environ.get('SLURM_CPUS_PER_TASK', '4'))
DEVICE = os.environ.get('WIDE_DEEP_DEVICE', 'cpu')

df = pd.read_parquet(ROOT / 'data' / 'user_behavior.parquet')
CUTOFF = pd.Timestamp('2017-12-01')

# ---------- 构造正负例对 ----------
buy = df[df.behavior == 'buy']
pos_pairs = buy.groupby(['user_id', 'item_id'])['datetime'].min().reset_index()  # 正例：首次购买时间
neg_pool = df[(df.behavior == 'pv') & (df.datetime < CUTOFF)] \
    .groupby(['user_id', 'item_id']).size().reset_index()[['user_id', 'item_id']]
pos_set = set(zip(pos_pairs.user_id, pos_pairs.item_id))
neg_pool = neg_pool[~neg_pool.apply(lambda r: (r.user_id, r.item_id) in pos_set, axis=1)]
print('正例(购买对):', len(pos_pairs), '| 负例池(pv 对):', len(neg_pool))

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

# (2) 按组累计事件，再用严格早于参考时刻的最后一条记录取计数。
# 避免按热门品类展开候选对与行为记录的笛卡尔积。
def prior_count(pairs, events, keys):
    history = events[keys + ['dt_evt']].sort_values('dt_evt', kind='stable')
    history = history.assign(count=history.groupby(keys, sort=False).cumcount() + 1)
    queries = pairs[['pair_id', 'ref'] + keys].sort_values('ref', kind='stable')
    counts = pd.merge_asof(
        queries, history, left_on='ref', right_on='dt_evt',
        by=keys, allow_exact_matches=False,
    )
    return counts.set_index('pair_id')['count'].fillna(0)


for bh, key, name in [('pv', 'item_id', 'item_pv'),
                      ('cart', 'item_id', 'item_cart'),
                      ('buy', 'item_id', 'item_buy'),
                      ('buy', 'category_id', 'cat_buy'),
                      ('pv', 'category_id', 'cat_pv')]:
    events = evt[evt.behavior == bh]
    total = prior_count(pairs, events, [key])
    own = prior_count(pairs, events, ['user_id', key])
    pairs[name] = pairs['pair_id'].map(total - own)

# (3) 品类偏好：本人在目标品类的浏览数（参考时刻前）
category_views = prior_count(pairs, evt[evt.behavior == 'pv'], ['user_id', 'category_id'])
pairs['user_cat_pv'] = pairs['pair_id'].map(category_views)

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
                                      n_jobs=CPUS, random_state=42),
    'XGBoost': XGBClassifier(n_estimators=300, max_depth=7, learning_rate=0.08,
                             scale_pos_weight=pos_ratio, subsample=0.9,
                             colsample_bytree=0.8, eval_metric='logloss',
                             random_state=42, n_jobs=CPUS),
    'Wide & Deep': WideDeepClassifier(device=DEVICE),
}

rows = []
for name, m in models.items():
    m.fit(X_tr, y_tr)
    if name == 'Wide & Deep':
        print(f'Wide & Deep 设备: {DEVICE}, 最佳轮次: {m.best_epoch_}, 验证 AUC: {m.validation_auc_:.4f}')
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
cv = StratifiedKFold(5, shuffle=True, random_state=42)
cv_rows = []
for name, m in models.items():
    aucs = cross_val_score(m, X, y, cv=cv, scoring='roc_auc', n_jobs=1)
    print('  %-6s %.4f ± %.4f' % (name, aucs.mean(), aucs.std()))
    cv_rows.append(dict(模型=name, AUC均值=aucs.mean(), AUC标准差=aucs.std()))
pd.DataFrame(cv_rows).round(4).to_csv(OUT / 'prediction_cv.csv', index=False)

# ---------- 特征消融：去掉用户-商品交互特征 ----------
FEATS_NO_UI = [f for f in FEATS if f not in ('user_pv_item', 'user_cart_item', 'user_fav_item')]
rf_abl = RandomForestClassifier(n_estimators=300, max_depth=14, min_samples_leaf=5,
                                class_weight='balanced_subsample', n_jobs=CPUS, random_state=42)
aucs_abl = cross_val_score(rf_abl, X[FEATS_NO_UI], y,
                           cv=StratifiedKFold(5, shuffle=True, random_state=42),
                           scoring='roc_auc', n_jobs=1)
rf_cv = next(row for row in cv_rows if row['模型'] == '随机森林')
pd.DataFrame([
    dict(特征='全特征', AUC均值=rf_cv['AUC均值'], AUC标准差=rf_cv['AUC标准差']),
    dict(特征='去掉用户-商品交互', AUC均值=aucs_abl.mean(), AUC标准差=aucs_abl.std()),
]).round(4).to_csv(OUT / 'prediction_ablation.csv', index=False)
print('\n特征消融（随机森林 5 折 AUC）:')
print('  全特征 %.4f ± %.4f' % (rf_cv['AUC均值'], rf_cv['AUC标准差']))
print('  仅热度+用户画像（无交互特征） %.4f ± %.4f' % (aucs_abl.mean(), aucs_abl.std()))

res.to_csv(f'{OUT}/prediction_metrics.csv', index=False)
with open(f'{OUT}/prediction_metrics.md', 'w') as f:
    f.write('# 购买行为预测：模型对比（用户-商品级，测试集）\n\n')
    f.write(res.to_markdown(index=False))
    f.write('\n\n注：正例为用户实际购买过的 (用户,商品) 对，负例为浏览未购买对（负采样 8 万），'
            '交互及热度按样本参考时刻统计，用户活跃画像按统一截止日统计。'
            '正负样本参考时刻不同，结果反映该离线划分上的模型比较。\n')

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
imp.to_csv(OUT / 'purchase_feature_importance.csv', index_label='feature', header=['importance'])

print('\n实验三（用户-商品级）完成。')
