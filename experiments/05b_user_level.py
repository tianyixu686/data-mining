# -*- coding: utf-8 -*-
"""05 实验三：用户购买行为预测（复购预测）
   时间切分：2017-11-29 前行为构造特征，之后是否购买为标签
   模型对比：逻辑回归 / 决策树 / 随机森林 / XGBoost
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
CUTOFF = pd.Timestamp('2017-11-29')
TEST_END = df.datetime.max()

# ---------- 特征构造（截止日前） / 标签（截止日后） ----------
train_w = df[df.datetime < CUTOFF]
test_w = df[(df.datetime >= CUTOFF) & (df.datetime <= TEST_END)]

feat = train_w.groupby('user_id').agg(
    pv=('behavior', lambda s: (s == 'pv').sum()),
    cart=('behavior', lambda s: (s == 'cart').sum()),
    fav=('behavior', lambda s: (s == 'fav').sum()),
    buy=('behavior', lambda s: (s == 'buy').sum()),
    n_item=('item_id', 'nunique'),
    n_cat=('category_id', 'nunique'),
    active_days=('datetime', 'nunique'),
    first_day=('datetime', 'min'),
    last_day=('datetime', 'max'),
).reset_index()
feat['days_span'] = (feat['last_day'] - feat['first_day']).dt.days
feat['avg_daily_pv'] = feat['pv'] / (feat['days_span'] + 1)
feat['cart_ratio'] = feat['cart'] / (feat['pv'] + 1)
feat['buy_ratio'] = feat['buy'] / (feat['pv'] + 1)
feat['recency'] = (CUTOFF - feat['last_day']).dt.days

# 加购商品数（独立计算）
feat = feat.merge(train_w[train_w.behavior == 'cart'].groupby('user_id')['item_id']
                  .nunique().rename('carted_items'), on='user_id', how='left')
feat['carted_items'] = feat['carted_items'].fillna(0).astype(int)

# 分行为新近度（无该行为者取窗口跨度上限）
GAP = (CUTOFF - df.datetime.min()).days
for b, cn in [('pv', 'last_pv_days'), ('cart', 'last_cart_days'),
              ('fav', 'last_fav_days'), ('buy', 'last_buy_days')]:
    sub = train_w[train_w.behavior == b].groupby('user_id')['datetime'].max()
    feat[cn] = (CUTOFF - feat.user_id.map(sub)).dt.days.fillna(GAP)

# 近期活跃强度（截止日前 2 天）
recent = train_w[train_w.datetime >= CUTOFF - pd.Timedelta('2d')]
r = recent.groupby('user_id').agg(
    pv_last2d=('behavior', lambda s: (s == 'pv').sum()),
    cart_last2d=('behavior', lambda s: (s == 'cart').sum()),
    fav_last2d=('behavior', lambda s: (s == 'fav').sum()),
).reset_index()
feat = feat.merge(r, on='user_id', how='left').fillna(0)

# 品类兴趣集中度：用户浏览量最大的品类占比
top_cat = train_w[train_w.behavior == 'pv'].groupby(['user_id', 'category_id']).size() \
    .reset_index(name='c').sort_values('c', ascending=False) \
    .drop_duplicates('user_id')[['user_id', 'c']]
feat = feat.merge(top_cat.rename(columns={'c': 'top_cat_pv'}), on='user_id', how='left')
feat['top_cat_share'] = (feat['top_cat_pv'] / (feat['pv'] + 1)).fillna(0)
feat = feat.drop(columns='top_cat_pv')

label = test_w[test_w.behavior == 'buy'].groupby('user_id').size().rename('n_buy_after')
data = feat.merge(label, on='user_id', how='left')
data['label'] = (data['n_buy_after'].fillna(0) > 0).astype(int)

FEATS = ['pv', 'cart', 'fav', 'buy', 'n_item', 'n_cat', 'carted_items', 'active_days',
         'days_span', 'avg_daily_pv', 'cart_ratio', 'buy_ratio', 'recency',
         'last_pv_days', 'last_cart_days', 'last_fav_days', 'last_buy_days',
         'pv_last2d', 'cart_last2d', 'fav_last2d', 'top_cat_share']
X, y = data[FEATS], data['label']
print('样本数:', len(data), '| 正例(截止日后购买):', y.sum(),
      '| 正例率: %.2f%%' % (y.mean() * 100))

# ---------- 训练/测试划分 ----------
X_tr, X_te, y_tr, y_te = train_test_split(X, y, test_size=0.3, stratify=y, random_state=42)
pos_ratio = (y_tr == 0).sum() / (y_tr == 1).sum()

models = {
    '逻辑回归': make_pipeline(StandardScaler(), LogisticRegression(max_iter=3000)),
    '决策树': DecisionTreeClassifier(max_depth=5, class_weight='balanced', random_state=42),
    '随机森林': RandomForestClassifier(n_estimators=500, max_depth=12,
                                      min_samples_leaf=3, class_weight='balanced_subsample',
                                      n_jobs=-1, random_state=42),
    'XGBoost': XGBClassifier(n_estimators=500, max_depth=6, learning_rate=0.05,
                             scale_pos_weight=pos_ratio, subsample=0.9,
                             colsample_bytree=0.9, eval_metric='logloss',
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
res['模型'] = res['模型']
print('\n测试集评估:\n', res.to_string(index=False))

# 5 折交叉验证 AUC
print('\n5 折交叉验证 AUC:')
for name, m in models.items():
    aucs = cross_val_score(m, X, y, cv=StratifiedKFold(5, shuffle=True, random_state=42),
                           scoring='roc_auc', n_jobs=-1)
    print('  %-6s %.4f ± %.4f' % (name, aucs.mean(), aucs.std()))

res.to_csv(f'{OUT}/user_level_metrics.csv', index=False)
with open(f'{OUT}/user_level_metrics.md', 'w') as f:
    f.write('# 购买行为预测：模型对比（测试集）\n\n')
    f.write(res.to_markdown(index=False))
    f.write('\n\n注：特征窗口为截止 2017-11-29 的用户行为，标签为 2017-11-29 ~ 2017-12-03 是否发生购买。\n')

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
ax.set_title('购买行为预测 ROC 曲线对比')
ax.legend(frameon=False, fontsize=9, loc='lower right')
fig.tight_layout()
fig.savefig(f'{OUT}/fig15_roc.png', bbox_inches='tight')

# fig14: 随机森林特征重要性 Top 10
rf = models['随机森林']
imp = pd.Series(rf.feature_importances_, index=FEATS).sort_values()
fig, ax = plt.subplots(figsize=(7, 4.2))
bars = ax.barh(imp.index, imp.values, color=ps.BLUE_RAMP[4], height=0.6)
ps.style_ax(ax)
ax.set_xlabel('特征重要性')
ax.set_title('随机森林特征重要性 Top 12')
for r, v in zip(bars, imp.values):
    ax.annotate(f'{v:.3f}', (v, r.get_y() + r.get_height() / 2),
                xytext=(4, 0), textcoords='offset points',
                va='center', fontsize=8.5, color=ps.INK2)
fig.tight_layout()
fig.savefig(f'{OUT}/fig16_feature_importance.png', bbox_inches='tight')
imp.to_csv(f'{OUT}/feature_importance.csv', header=['importance'])

print('\n实验三完成。')
