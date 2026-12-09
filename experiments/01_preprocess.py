# -*- coding: utf-8 -*-
"""01 数据预处理：读取、类型解析、数据质检、落盘 parquet"""
import pandas as pd

RAW = '/home/xzx/data-mining-report/data/UserBehavior.csv'
OUT = '/home/xzx/data-mining-report/data/user_behavior.parquet'

# 无表头，6 列：user_id, item_id, category_id, behavior, timestamp, datetime
df = pd.read_csv(
    RAW, header=None,
    names=['user_id', 'item_id', 'category_id', 'behavior', 'timestamp', 'datetime'],
    dtype={'user_id': 'int64', 'item_id': 'int64', 'category_id': 'int64', 'behavior': 'str'},
    parse_dates=['datetime'],
)
print('shape:', df.shape)

# ---- 数据质检 ----
print('\n缺失值:\n', df.isna().sum())
print('\n重复行:', df.duplicated().sum())
print('\nbehavior 取值:', df.behavior.unique())
print('\n时间范围:', df.datetime.min(), '->', df.datetime.max())

# 时间戳与 datetime 是否一致（抽查换算）
ok = (pd.to_datetime(df.timestamp, unit='s').dt.date == df.datetime.dt.date).mean()
print('timestamp 与 datetime 一致性: %.4f' % ok)

# 行为分布
print('\n行为分布:\n', df.behavior.value_counts())
print('\n占比:\n', (df.behavior.value_counts(normalize=True) * 100).round(2))

# 基本统计
print('\n用户数:', df.user_id.nunique(), '| 商品数:', df.item_id.nunique(),
      '| 品类数:', df.category_id.nunique())
print('人均行为数: %.1f' % (len(df) / df.user_id.nunique()))

# 每用户行为统计
u = df.groupby('user_id').agg(
    行为数=('behavior', 'size'),
    购买数=('behavior', lambda s: (s == 'buy').sum()),
).describe().round(2)
print('\n每用户行为统计:\n', u)

# 保存
df.to_parquet(OUT, index=False)
print('\nsaved ->', OUT)
