# -*- coding: utf-8 -*-
"""生成《数据挖掘课程汇报 PPT》(16:9) + 讲稿.md，每页嵌入演讲备注"""
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE
from pptx.oxml.ns import qn
from lxml import etree
from csv import DictReader
from pathlib import Path

BASE = Path(__file__).resolve().parent
FIG = BASE / 'experiments' / 'output'


def read_rows(filename):
    with (FIG / filename).open(encoding='utf-8', newline='') as source:
        return list(DictReader(source))


def metric(rows, model, column):
    return float(next(row[column] for row in rows if row['模型'] == model))


metrics = read_rows('prediction_metrics.csv')
cv_metrics = read_rows('prediction_cv.csv')
wide_auc = metric(metrics, 'Wide & Deep', 'AUC')
wide_f1 = metric(metrics, 'Wide & Deep', 'F1')
wide_precision = metric(metrics, 'Wide & Deep', '精确率')
wide_recall = metric(metrics, 'Wide & Deep', '召回率')
wide_cv = metric(cv_metrics, 'Wide & Deep', 'AUC均值')
xgb_auc = metric(metrics, 'XGBoost', 'AUC')
best = max(metrics, key=lambda row: float(row['AUC']))
best_model, best_auc = best['模型'], float(best['AUC'])
ablation = {row['特征']: float(row['AUC均值']) for row in read_rows('prediction_ablation.csv')}
full_auc = ablation['全特征']
ablated_auc = ablation['去掉用户-商品交互']
importance = {row['feature']: float(row['importance'])
              for row in read_rows('purchase_feature_importance.csv')}
heat_importance = sum(importance[key] for key in ('item_pv', 'item_cart', 'item_buy', 'cat_pv', 'cat_buy'))
FONT = '微软雅黑'

INK, INK2, MUTED = '0b0b0b', '52514e', '898781'
ACCENT, ACCENT_L, BAND, LINE, WHITE = '2a78d6', 'eaf2fc', 'f2f7fd', 'e1e0d9', 'ffffff'


def rgb(h):
    return RGBColor.from_string(h)


prs = Presentation()
prs.slide_width = Inches(13.333)
prs.slide_height = Inches(7.5)
BLANK = prs.slide_layouts[6]
SW, SH = 13.333, 7.5


def new_slide():
    return prs.slides.add_slide(BLANK)


def set_run(r, text, size=16, bold=False, color=INK, font=FONT):
    r.text = text
    r.font.size = Pt(size)
    r.font.bold = bold
    r.font.color.rgb = rgb(color)
    r.font.name = font
    rPr = r._r.get_or_add_rPr()
    ea = rPr.find(qn('a:ea'))
    if ea is None:
        ea = etree.SubElement(rPr, qn('a:ea'))
    ea.set('typeface', font)


def add_text(slide, x, y, w, h, paras, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP,
             space_after=6, line=1.12):
    """paras: 段落列表；每段为 run 元组列表 [(text,size,bold,color),...]"""
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    for i, runs in enumerate(paras):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        p.space_after = Pt(space_after)
        p.line_spacing = line
        for rtext, size, bold, color in runs:
            set_run(p.add_run(), rtext, size, bold, color)
    return tb


def bullets(slide, x, y, w, h, items, size=15, gap=8, color=INK, mark='▪ ', mcolor=ACCENT, line=1.15):
    paras = [[(mark, size, True, mcolor), (t, size, False, color)] for t in items]
    return add_text(slide, x, y, w, h, paras, space_after=gap, line=line)


def add_rect(slide, x, y, w, h, fill, line_color=None, shadow=False):
    shp = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE,
                                 Inches(x), Inches(y), Inches(w), Inches(h))
    shp.fill.solid()
    shp.fill.fore_color.rgb = rgb(fill)
    if line_color:
        shp.line.color.rgb = rgb(line_color)
        shp.line.width = Pt(1)
    else:
        shp.line.fill.background()
    shp.shadow.inherit = False
    return shp


def title_bar(slide, num, text, sub=None):
    add_rect(slide, 0.55, 0.42, 0.16, 0.52, ACCENT)
    add_text(slide, 0.85, 0.32, 11.5, 0.7,
             [[(text, 25, True, INK)]], anchor=MSO_ANCHOR.MIDDLE)
    if sub:
        add_text(slide, 0.87, 1.0, 11.5, 0.4, [[(sub, 12.5, False, MUTED)]])
    ln = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE,
                                Inches(0.55), Inches(1.32), Inches(12.23), Pt(1.4))
    ln.fill.solid(); ln.fill.fore_color.rgb = rgb(LINE); ln.line.fill.background()
    ln.shadow.inherit = False
    add_text(slide, 0.55, 7.08, 8, 0.3,
             [[('电商用户行为分析与购买预测', 9, False, MUTED)]])
    add_text(slide, 12.0, 7.08, 0.8, 0.3, [[(str(num), 10, True, MUTED)]],
             align=PP_ALIGN.RIGHT)


def add_table(slide, x, y, w, data, col_w, font_size=12.5, row_h=0.42, header_size=13):
    rows, cols = len(data), len(data[0])
    gt = slide.shapes.add_table(rows, cols, Inches(x), Inches(y),
                                Inches(w), Inches(row_h * rows)).table
    for i, cw in enumerate(col_w):
        gt.columns[i].width = Inches(cw)
    for ri, row in enumerate(data):
        for ci, val in enumerate(row):
            cell = gt.cell(ri, ci)
            cell.margin_left = Inches(0.08)
            cell.margin_right = Inches(0.08)
            cell.margin_top = Inches(0.03)
            cell.margin_bottom = Inches(0.03)
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            cell.fill.solid()
            if ri == 0:
                cell.fill.fore_color.rgb = rgb(ACCENT)
            else:
                cell.fill.fore_color.rgb = rgb(BAND if ri % 2 == 0 else WHITE)
            tf = cell.text_frame
            tf.word_wrap = True
            p = tf.paragraphs[0]
            p.alignment = PP_ALIGN.CENTER if ci > 0 else PP_ALIGN.LEFT
            set_run(p.add_run(), str(val),
                    header_size if ri == 0 else font_size,
                    ri == 0, WHITE if ri == 0 else INK)
    return gt


def add_pic(slide, path, x, y, w, h):
    slide.shapes.add_picture(path, Inches(x), Inches(y), Inches(w), Inches(h))


def note(slide, text):
    slide.notes_slide.notes_text_frame.text = text


# ================= 讲稿 =================
SCRIPT = [
    ('封面',
     '各位老师、各位同学，大家好！我汇报的题目是《基于用户行为数据的电商购买行为分析与预测》。'
     '本次汇报围绕研究目标与意义、研究现状、研究内容与实验方案、实验结果与分析、总结与展望五个部分展开。'),
    ('目录',
     '汇报共分五个部分：首先是研究目标与意义；其次是研究现状；第三部分介绍研究内容与实验方案；'
     '第四部分是本次汇报的重点——三组实验的结果与分析；最后是总结与展望。'),
    ('研究目标与意义',
     '首先看研究目标与意义。研究对象是电商平台的用户行为日志，包含浏览、加购、收藏、购买四类行为。'
     '研究目标有三个：第一，构建基于 RFM 的用户价值分群模型，刻画不同价值群体的行为特征，回答"我们的用户是谁"；'
     '第二，挖掘商品间的频繁项集和强关联规则，回答"什么商品经常被一起购买"；'
     '第三，建立购买行为预测模型并进行多模型对比，回答"谁会买、会买什么"。'
     '研究意义有两个层面：理论上，本课题完整覆盖数据挖掘"聚类—关联—分类"三大经典任务，可以检验经典算法在大规模真实行为数据上的有效性；'
     '实践上，分群支撑精准营销，关联规则支撑捆绑销售，购买预测支撑个性化推荐，对提升平台转化率和用户黏性有直接价值。'),
    ('研究现状',
     '研究现状方面，我梳理了三条线索。用户分群领域，RFM 模型自 Hughes 1994 年提出以来就是客户价值分析的经典框架，'
     '后续不断扩展，K-means 等聚类算法被广泛用于客户细分。关联规则领域，Apriori 和 FP-Growth 是频繁模式挖掘的两块基石，'
     '在购物篮分析中应用广泛，近年向序列模式、加权规则等方向扩展。购买预测领域，从逻辑回归、决策树等传统方法，'
     '发展到随机森林、XGBoost 等集成学习，再到深度学习模型。我们采用 Cheng 等人 2016 年提出的 Wide & Deep 思路，检验行为统计特征的非线性组合能带来多少收益。'
     '总体来看，现有研究多聚焦单一任务；本课题的特点是把三大任务整合到同一个业务场景，形成完整的分析闭环。'),
    ('研究内容与实验方案',
     '研究内容方面，技术路线分五步：数据预处理、用户分群、购物篮分析、购买预测，最后是可视化与业务解读，'
     '对应三项实验：实验一是基于 RFM 的 K-means 用户价值分群；实验二是基于 Apriori 的购物篮关联规则挖掘；'
     '实验三是购买行为预测的多模型对比。全部实验基于 Python 生态完成，包括 pandas、scikit-learn、mlxtend、XGBoost 和 PyTorch。'),
    ('数据概况',
     '数据集采用淘宝用户行为公开数据集的抽样版本，约 104.8 万条行为记录，覆盖一万零二百多名用户、四十一万多种商品，'
     '其中购买事件两万一千多次，时间跨度 2017 年 9 月到 2018 年 8 月，购买行为集中在 11 月 25 日到 12 月 3 日这九天。'
     '左边是行为分布：浏览占 89.7%，购买仅占 2%，行为数据呈明显长尾。右边是用户漏斗：一万零一百多人浏览过商品，最终购买过的约七千人。'),
    ('实验一·方法',
     '实验一的方法：以购买行为构造三个 RFM 指标——R 是最近一次购买距参考日的天数，F 是购买次数，M 是购买商品种类数。'
     '经过对数变换和标准化之后，用 K-means 聚类。K 的选取上，轮廓系数从 K=2 的 0.433 到 K=4 的 0.426，'
     'K=5 以上继续缓升，但只是对中等价值群体的进一步细分。综合考虑指标与业务可解释性，最终选定 K=4。'),
    ('实验一·结果',
     '分群结果把七千名购买用户分成四类。高价值客户 1174 人，占 16.8%，平均购买 7.7 次，转化率 5.81%，是平台的核心人群；'
     '活跃买家 1439 人；尝试型买家 1809 人，最近刚购买过但次数少，正处于决策期；'
     '低活跃或流失风险买家最多，2578 人占 36.8%，购买一两次后趋于沉默。'
     '据此的运营建议是：高价值客户做会员权益和复购激励，流失风险客户用限时优惠唤醒，尝试型客户做针对性推荐。'),
    ('实验二·方法',
     '实验二的思路分两步。第一步用纯购买篮做关联挖掘，结果发现非常稀疏：人均只买 3.04 件商品，商品种类却有 1.8 万种，'
     '商品级在 0.05% 的支持度下没有任何一条规则——这是真实电商长尾的典型表现。'
     '第二步，把购物篮扩展为"购买加加购"，即引入加购作为购买意图信号，篮数增加到 9129 个、平均每篮 8.67 个品类，'
     '同样的支持度阈值下，频繁项集从 309 个增加到 754 个，强关联规则从 63 条增加到 1789 条。'),
    ('实验二·结果',
     '这是提升度最高的几条规则：品类 1216617 与 4069500 双向关联，提升度 16.5，意味着同时购买的概率是随机情况的 16 倍；'
     '品类 2558244 到 3738615 的置信度高达 46.3%。还出现了二元到二元的高价值规则，例如品类 1320293 和 2355072 同时出现时，'
     '2520377 和 982926 也大概率同时出现。这些规则可以直接用于捆绑销售、组合推荐和品类导航设计。'
     '重要的方法性结论是：加购数据是挖掘购买意图的关键补充。'),
    ('实验三·任务与特征',
     '实验三以用户和商品为单位。正例是两万零二百多个实际购买对，负例从浏览未购买对中抽取八万组。'
     '五个模型都使用同样的十三项行为统计，包括目标商品的交互次数、商品和品类热度，以及用户活跃度和品类偏好。'
     'Wide & Deep 的线性分支把原特征和显式交叉结合起来，例如目标商品浏览与加购次数的组合。'
     '深层分支用两层全连接网络学习非线性组合。两个分支的输出相加，再通过 sigmoid 得到购买分数。'
     '我们只用训练集中的验证子集选择训练轮次。'),
    ('实验三·结果',
     f'五个模型使用同一组测试样本。Wide & Deep 的测试 AUC 是 {wide_auc:.4f}，F1 是 {wide_f1:.4f}，'
     f'五折平均 AUC 是 {wide_cv:.4f}。XGBoost 的测试 AUC 是 {xgb_auc:.4f}，'
     f'测试 AUC 最高的是 {best_model}，为 {best_auc:.4f}。'
     f'在各模型的默认判定规则下，Wide & Deep 精确率为 {wide_precision:.1%}，召回率为 {wide_recall:.1%}。'
     '这里采用原实验的离线划分，正负样本参考时刻不同，用户活跃画像可能包含某些正样本参考时刻之后的行为。'
     '结果用于比较这个设置下的模型，按统一时点预测未来购买仍需用时间切分验证。'),
    ('实验三·分析',
     '特征重要性方面，用户对目标商品本身的浏览次数贡献最大，占 46%；其次是用户在目标品类的浏览，占 16%；'
     '用户历史购买占 11%。消融实验验证了交互特征的价值：去掉用户-商品交互特征后，随机森林 AUC 从 0.968 下降到 0.911。'
     '另外，用户级扩展实验的最高测试 AUC 约为 0.60。两组实验的预测目标和采样方式不同。'),
    ('总结与展望',
     '总结三点关键发现：第一，用户价值高度集中，16.8% 的重度买家贡献了大部分购买；'
     '第二，购买数据稀疏，必须引入加购等意图行为才能挖掘出有效的关联规则；'
     f'第三，在用户与商品粒度，目标商品的交互特征贡献最大，{best_model} 的测试 AUC 最高，为 {best_auc:.4f}。'
     '后续可以统一预测时点并按时间划分数据，也可以引入商品文本和价格特征，再把分群、关联、预测打通，'
     '形成"分群—选品—触达"的个性化运营闭环。'),
    ('致谢',
     '以上就是我的全部汇报内容，感谢各位老师和同学的聆听，恳请批评指正！'),
]

# ================= S1 封面 =================
s = new_slide()
add_rect(s, 0, 0, SW, SH, WHITE)
add_rect(s, 4.92, 2.15, 3.5, 0.07, ACCENT)
add_text(s, 0.8, 2.5, 11.73, 1.2,
         [[('基于用户行为数据的电商购买行为分析与预测', 36, True, INK)]],
         align=PP_ALIGN.CENTER)
add_text(s, 0.8, 3.75, 11.73, 0.5,
         [[('—— 数据挖掘课程专题汇报 ——', 18, False, INK2)]], align=PP_ALIGN.CENTER)
add_text(s, 0.8, 5.6, 11.73, 0.9,
         [[('汇报人：＿＿＿＿＿＿      学号：＿＿＿＿＿＿', 15, False, INK2)],
          [('2026 年 11 月', 13, False, MUTED)]],
         align=PP_ALIGN.CENTER, space_after=10)
note(s, SCRIPT[0][1])

# ================= S2 目录 =================
s = new_slide()
title_bar(s, 2, '目录')
items = ['01  研究目标与意义', '02  研究现状', '03  研究内容与实验方案',
         '04  实验结果与分析', '05  总结与展望']
add_text(s, 1.6, 2.0, 10, 4.6,
         [[(t, 24, i == 3, ACCENT if i == 3 else INK)] for i, t in enumerate(items)],
         space_after=22)
note(s, SCRIPT[1][1])

# ================= S3 研究目标与意义 =================
s = new_slide()
title_bar(s, 3, '一、研究目标与意义')
add_rect(s, 0.55, 1.75, 5.95, 0.6, ACCENT_L)
add_text(s, 0.75, 1.83, 5.6, 0.45, [[('研究目标', 17, True, ACCENT)]])
bullets(s, 0.75, 2.5, 5.7, 3.6, [
    '构建基于 RFM 的用户价值分群模型\n　→ 回答"用户是谁"',
    '挖掘商品频繁项集与强关联规则\n　→ 回答"什么会一起买"',
    '建立购买行为预测模型并多模型对比\n　→ 回答"谁会买"',
], size=15.5, gap=14)
add_rect(s, 6.85, 1.75, 5.95, 0.6, ACCENT_L)
add_text(s, 7.05, 1.83, 5.6, 0.45, [[('研究意义', 17, True, ACCENT)]])
bullets(s, 7.05, 2.5, 5.6, 3.6, [
    '理论意义：完整覆盖数据挖掘\n"聚类—关联—分类"三大经典任务',
    '实践意义：用户分群 → 精准营销\n关联规则 → 捆绑销售\n购买预测 → 个性化推荐',
], size=15.5, gap=14)
note(s, SCRIPT[2][1])

# ================= S4 研究现状 =================
s = new_slide()
title_bar(s, 4, '二、研究现状')
blocks = [
    ('用户分群', 'RFM 模型（Hughes, 1994）是客户价值分析经典框架；K-means、层次聚类等被广泛用于客户细分与画像'),
    ('关联规则', 'Apriori（Agrawal, 1994）与 FP-Growth（Han, 2000）是频繁模式挖掘基石；近年向序列模式、加权规则扩展'),
    ('购买预测', '逻辑回归与树模型用于行为统计分类，Wide & Deep（Cheng et al., 2016）结合线性项与神经网络'),
]
y = 1.75
for t, d in blocks:
    add_rect(s, 0.55, y, 1.75, 1.35, ACCENT_L)
    add_text(s, 0.75, y + 0.28, 1.4, 0.8, [[(t, 16, True, ACCENT)]])
    add_rect(s, 2.3, y, 10.5, 1.35, WHITE, LINE)
    add_text(s, 2.6, y + 0.18, 10.0, 1.1, [[(d, 14.5, False, INK)]], line=1.25)
    y += 1.5
add_rect(s, 0.55, y + 0.12, 12.25, 0.72, ACCENT)
add_text(s, 0.8, y + 0.2, 11.8, 0.55,
         [[('现状小结：现有研究多聚焦单一任务；本课题将三大任务整合于同一业务场景，形成完整分析闭环', 15, True, WHITE)]],
         anchor=MSO_ANCHOR.MIDDLE)
note(s, SCRIPT[3][1])

# ================= S5 研究内容与实验方案 =================
s = new_slide()
title_bar(s, 5, '三、研究内容与实验方案')
steps = ['数据预处理', '用户分群\n（聚类）', '购物篮分析\n（关联规则）', '购买预测\n（分类）', '可视化与\n业务解读']
x = 0.55
for i, st in enumerate(steps):
    add_rect(s, x, 1.8, 2.1, 0.85, ACCENT if i != 4 else ACCENT_L)
    add_text(s, x, 1.92, 2.1, 0.62, [[(st, 13.5, True, ACCENT if i == 4 else WHITE)]],
             align=PP_ALIGN.CENTER, line=1.1)
    if i < 4:
        add_text(s, x + 2.1, 1.95, 0.45, 0.5, [[('→', 18, True, MUTED)]], align=PP_ALIGN.CENTER)
    x += 2.55
cards = [
    ('实验一 · RFM 用户分群', 'K-means 聚类\n轮廓系数选 K，四类客户画像'),
    ('实验二 · 关联规则挖掘', 'Apriori 频繁项集\n支持度/置信度/提升度筛选'),
    ('实验三 · 购买行为预测', '用户-商品粒度\n线性、树模型与 Wide & Deep'),
]
x = 0.55
for t, d in cards:
    add_rect(s, x, 3.15, 3.95, 1.7, WHITE, LINE)
    add_text(s, x + 0.25, 3.35, 3.5, 0.45, [[(t, 16, True, ACCENT)]])
    add_text(s, x + 0.25, 3.9, 3.5, 0.9, [[(ln, 13.5, False, INK2)] for ln in d.split('\n')],
             space_after=4, line=1.25)
    x += 4.15
add_rect(s, 0.55, 5.25, 12.25, 0.95, ACCENT_L)
add_text(s, 0.8, 5.38, 11.8, 0.7,
         [[('实验工具：', 15, True, ACCENT),
           ('Python（pandas · scikit-learn · mlxtend · XGBoost · PyTorch）', 15, False, INK)],
          [('数据集：', 15, True, ACCENT),
           ('淘宝用户行为公开数据集抽样版（104.8 万条行为记录，四类行为）', 15, False, INK)]],
         space_after=6)
note(s, SCRIPT[4][1])

# ================= S6 数据概况 =================
s = new_slide()
title_bar(s, 6, '四、实验结果与分析 · 数据概况')
tiles = [('104.8 万', '行为记录'), ('10,202', '用户数'), ('412,369', '商品数'), ('21,315', '购买事件')]
x = 0.55
for v, k in tiles:
    add_rect(s, x, 1.7, 2.95, 1.15, ACCENT_L)
    add_text(s, x, 1.85, 2.95, 0.55, [[(v, 24, True, ACCENT)]], align=PP_ALIGN.CENTER)
    add_text(s, x, 2.42, 2.95, 0.4, [[(k, 12.5, False, INK2)]], align=PP_ALIGN.CENTER)
    x += 3.1
add_pic(s, f'{FIG}/fig1_behavior_dist.png', 1.25, 3.35, 5.1, 5.1 / 1.75)
add_pic(s, f'{FIG}/fig4_funnel.png', 7.0, 3.35, 5.1, 5.1 / 1.667)
note(s, SCRIPT[5][1])

# ================= S7 实验一·方法 =================
s = new_slide()
title_bar(s, 7, '实验一：基于 RFM 的用户价值分群 —— 方法')
add_rect(s, 0.55, 1.75, 5.6, 0.55, ACCENT_L)
add_text(s, 0.75, 1.82, 5.3, 0.45, [[('RFM 特征定义（基于购买行为）', 16, True, ACCENT)]])
bullets(s, 0.75, 2.45, 5.3, 2.2, [
    'R（Recency）：最近一次购买距参考日天数',
    'F（Frequency）：购买次数',
    'M（Monetary）：购买商品种类数',
    '处理：log 变换 → 标准化 → K-means',
], size=14.5, gap=8)
add_pic(s, f'{FIG}/fig7_k_selection.png', 6.5, 1.8, 6.2, 6.2 / 2.639)
add_rect(s, 0.55, 5.3, 5.6, 1.35, WHITE, LINE)
add_text(s, 0.8, 5.45, 5.2, 1.1,
         [[('K 选择结论：', 14.5, True, ACCENT),
           ('轮廓系数 K=4 时为 0.426，K≥5 仅对中价值簇进一步细分；兼顾指标与业务可解释性，选定 K=4', 14.5, False, INK)]],
         line=1.25)
note(s, SCRIPT[6][1])

# ================= S8 实验一·结果 =================
s = new_slide()
title_bar(s, 8, '实验一：RFM 用户分群 —— 结果')
data = [['客户类型', '人数(占比)', 'R均值', 'F均值', '转化率'],
        ['高价值客户（重度买家）', '1,174 (16.8%)', '0.59', '7.71', '5.81%'],
        ['活跃买家', '1,439 (20.6%)', '2.99', '3.78', '3.29%'],
        ['尝试型买家', '1,809 (25.8%)', '0.39', '1.84', '2.25%'],
        ['低活跃/流失风险买家', '2,578 (36.8%)', '4.61', '1.36', '1.49%']]
add_table(s, 0.55, 1.75, 6.9, data, [2.5, 1.5, 1.0, 0.9, 1.0], font_size=12, row_h=0.5)
add_pic(s, f'{FIG}/fig8_cluster_radar.png', 7.75, 1.6, 4.4, 4.4 / 1.167)
add_rect(s, 0.55, 5.6, 12.25, 1.0, ACCENT_L)
add_text(s, 0.8, 5.72, 11.8, 0.75,
         [[('运营建议：', 14.5, True, ACCENT),
           ('高价值客户 → 会员权益与复购激励；流失风险客户 → 限时优惠唤醒；尝试型客户 → 针对性推荐促进转化', 14.5, False, INK)]],
         line=1.25)
note(s, SCRIPT[7][1])

# ================= S9 实验二·方法 =================
s = new_slide()
title_bar(s, 9, '实验二：购物篮关联规则挖掘 —— 方法')
add_rect(s, 0.55, 1.75, 6.0, 2.3, WHITE, LINE)
add_text(s, 0.8, 1.9, 5.5, 0.45, [[('发现一：纯购买篮极为稀疏', 15.5, True, ACCENT)]])
bullets(s, 0.8, 2.4, 5.5, 1.6, [
    '人均仅购买 3.04 件，商品 1.8 万种',
    '商品级：0 条规则；品类级仅 63 条',
], size=13.5, gap=6)
add_rect(s, 6.8, 1.75, 6.0, 2.3, WHITE, LINE)
add_text(s, 7.05, 1.9, 5.5, 0.45, [[('发现二：引入加购意图后显著丰富', 15.5, True, ACCENT)]])
bullets(s, 7.05, 2.4, 5.5, 1.6, [
    '购物篮 = 购买 ∪ 加购（9,129 篮）',
    '频繁项集 309 → 754；规则 63 → 1,789',
], size=13.5, gap=6)
add_pic(s, f'{FIG}/fig12_basket_compare.png', 2.0, 4.3, 5.8, 5.8 / 2.5)
add_rect(s, 8.0, 4.35, 4.8, 2.15, ACCENT_L)
add_text(s, 8.2, 4.5, 4.4, 1.9,
         [[('方法：', 14, True, ACCENT), ('Apriori 挖掘频繁项集', 14, False, INK)],
          [('筛选：', 14, True, ACCENT), ('支持度 ≥ 0.4%\n置信度 ≥ 5%\n提升度 > 1', 14, False, INK)]],
         space_after=8, line=1.3)
note(s, SCRIPT[8][1])

# ================= S10 实验二·结果 =================
s = new_slide()
title_bar(s, 10, '实验二：关联规则 —— 结果')
data = [['规则（品类）', '支持度', '置信度', '提升度'],
        ['1216617 → 4069500', '0.41%', '22.6%', '16.48'],
        ['4069500 → 1216617', '0.41%', '29.6%', '16.48'],
        ['3738615 → 2558244', '0.81%', '19.2%', '10.94'],
        ['2558244 → 3738615', '0.81%', '46.3%', '10.94'],
        ['{1320293, 2355072} → {2520377, 982926}', '0.43%', '21.8%', '10.69']]
add_table(s, 0.55, 1.75, 6.9, data, [3.4, 1.1, 1.2, 1.2], font_size=12, row_h=0.5)
add_pic(s, f'{FIG}/fig11_rules_top10.png', 7.7, 1.7, 5.2, 5.2 / 1.932)
add_rect(s, 0.55, 5.6, 12.25, 1.0, ACCENT_L)
add_text(s, 0.8, 5.72, 11.8, 0.75,
         [[('业务价值：', 14.5, True, ACCENT),
           ('提升度 10+ 的规则用于捆绑销售、组合推荐与品类导航；加购数据是挖掘购买意图的关键补充', 14.5, False, INK)]],
         line=1.25)
note(s, SCRIPT[9][1])

# ================= S11 实验三·任务与特征 =================
s = new_slide()
title_bar(s, 11, '实验三：购买行为预测 —— 任务与特征设计')
add_rect(s, 0.55, 1.7, 12.25, 1.35, ACCENT_L)
add_text(s, 0.8, 1.8, 11.8, 1.2,
         [[('任务定义（用户-商品粒度）：', 15.5, True, ACCENT),
           ('区分实际购买对与浏览未购买对', 15.5, False, INK)],
          [('正例：', 14, True, INK2), ('实际购买对 20,252 个　', 14, False, INK),
           ('负例：', 14, True, INK2), ('浏览未购买对负采样 8 万（正负比 ≈ 1:4）', 14, False, INK)]],
         space_after=6)
feats = [
    ('用户-商品交互', '本商品浏览/加购/收藏次数\n（参考时刻前）'),
    ('热度特征', '商品/品类的浏览量、加购量、购买量\n（他人行为，排除自身事件）'),
    ('用户画像', '总浏览/加购/购买、活跃时间点数\n品类偏好'),
]
x = 0.55
for t, d in feats:
    add_rect(s, x, 3.35, 3.95, 1.65, WHITE, LINE)
    add_text(s, x + 0.25, 3.5, 3.5, 0.45, [[(t, 15.5, True, ACCENT)]])
    add_text(s, x + 0.25, 4.0, 3.5, 0.95, [[(ln, 13, False, INK2)] for ln in d.split('\n')],
             space_after=3, line=1.2)
    x += 4.15
add_rect(s, 0.55, 5.22, 12.25, 1.52, ACCENT_L)
add_text(s, 0.8, 5.33, 11.8, 1.3,
         [[('Wide & Deep（共用 13 维统计特征）', 15, True, ACCENT)],
          [('Wide', 13, True, INK), (' 线性项与显式交叉，例如浏览次数 × 加购次数', 13, False, INK)],
          [('Deep', 13, True, INK), (' 两层 MLP（64、32 单元），与 Wide 输出相加后经 sigmoid 评分', 13, False, INK)]],
         space_after=4)
note(s, SCRIPT[10][1])

# ================= S12 实验三·结果 =================
s = new_slide()
title_bar(s, 12, '实验三：购买行为预测 —— 模型对比结果')
columns = ['模型', '准确率', '精确率', '召回率', 'F1', 'AUC']
data = [columns] + [[row['模型']] + [f'{float(row[c]):.3f}' for c in columns[1:]]
                    for row in metrics]
add_table(s, 0.55, 1.8, 7.0, data, [1.9, 1.02, 1.02, 1.02, 0.93, 1.11], font_size=12.5, row_h=0.49)
add_pic(s, f'{FIG}/fig13_roc.png', 7.85, 1.7, 4.6, 4.6 / 1.3)
add_rect(s, 0.55, 5.52, 12.25, 1.15, ACCENT_L)
add_text(s, 0.8, 5.65, 11.8, 0.9,
         [[(f'Wide & Deep 测试 AUC {wide_auc:.4f}，五折均值 {wide_cv:.4f}。最高测试 AUC 由 {best_model} 取得（{best_auc:.4f}）。', 14, True, ACCENT)],
          [('原离线协议对正负样本采用不同参考时刻。上线前需按统一预测时点验证。', 13, False, INK)]],
         space_after=5)
note(s, SCRIPT[11][1])

# ================= S13 实验三·分析 =================
s = new_slide()
title_bar(s, 13, '实验三：购买行为预测 —— 深入分析')
add_pic(s, f'{FIG}/fig14_feature_importance.png', 0.55, 1.75, 5.6, 5.6 / 1.591)
bullets(s, 6.6, 1.9, 6.1, 2.6, [
    f'本商品浏览次数贡献最大（{importance["user_pv_item"]:.1%}）',
    f'用户品类浏览占 {importance["user_cat_pv"]:.1%}，历史购买占 {importance["user_buy"]:.1%}',
    f'商品与品类热度合计占 {heat_importance:.1%}',
], size=14.5, gap=8)
add_rect(s, 6.6, 4.35, 6.2, 1.15, WHITE, LINE)
add_text(s, 6.85, 4.48, 5.8, 0.95,
         [[('特征消融：', 14, True, ACCENT),
           (f'去掉用户-商品交互后，随机森林五折平均 AUC 从 {full_auc:.3f} 降至 {ablated_auc:.3f}', 14, False, INK)]],
         line=1.25)
add_rect(s, 6.6, 5.7, 6.2, 1.15, WHITE, LINE)
add_text(s, 6.85, 5.83, 5.8, 0.95,
         [[('扩展实验：', 14, True, ACCENT),
           ('用户级购买预测最高测试 AUC 约 0.60，采用独立任务设置', 14, False, INK)]],
         line=1.25)
note(s, SCRIPT[12][1])

# ================= S14 总结与展望 =================
s = new_slide()
title_bar(s, 14, '五、总结与展望')
findings = [
    ('关键发现 1', '用户价值高度集中：16.8% 的重度买家（转化率 5.81%）贡献大部分购买'),
    ('关键发现 2', '购买数据稀疏，引入加购意图后关联规则 63 → 1,789 条，提升度最高 16.5'),
    ('关键发现 3', f'目标商品交互特征贡献最大，{best_model} 的测试 AUC 最高（{best_auc:.4f}）'),
]
y = 1.75
for t, d in findings:
    add_rect(s, 0.55, y, 2.35, 1.05, ACCENT_L)
    add_text(s, 0.75, y + 0.25, 2.0, 0.6, [[(t, 15, True, ACCENT)]])
    add_rect(s, 2.9, y, 10.0, 1.05, WHITE, LINE)
    add_text(s, 3.15, y + 0.2, 9.6, 0.7, [[(d, 14.5, False, INK)]], line=1.2)
    y += 1.25
add_rect(s, 0.55, 5.6, 12.25, 1.15, ACCENT_L)
add_text(s, 0.8, 5.72, 11.8, 0.95,
         [[('展望：', 14.5, True, ACCENT),
           ('采用统一预测时点与时间切分，引入商品文本和价格特征，打通“分群 → 选品 → 触达”', 14.5, False, INK)]],
         line=1.25)
note(s, SCRIPT[13][1])

# ================= S15 致谢 =================
s = new_slide()
add_text(s, 0.8, 3.0, 11.73, 1.2, [[('感谢聆听，恳请批评指正！', 36, True, INK)]],
         align=PP_ALIGN.CENTER)
add_rect(s, 5.62, 4.3, 2.1, 0.06, ACCENT)
note(s, SCRIPT[14][1])

OUT = f'{BASE}/汇报PPT.pptx'
prs.save(OUT)
print('saved:', OUT)

# ================= 讲稿.md =================
lines = ['# 汇报讲稿（对应 PPT 共 15 页，全长约 12 分钟）', '']
for i, (title, text) in enumerate(SCRIPT, 1):
    lines.append(f'## 第 {i} 页 · {title}')
    lines.append('')
    lines.append(text)
    lines.append('')
with open(f'{BASE}/讲稿.md', 'w') as f:
    f.write('\n'.join(lines))
print('saved:', f'{BASE}/讲稿.md')
