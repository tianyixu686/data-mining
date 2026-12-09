# -*- coding: utf-8 -*-
"""生成《数据挖掘课程实验报告.docx》：A4，含封面、摘要、正文、图表、参考文献、页码"""
from docx import Document
from docx.shared import Pt, Cm, RGBColor
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_LINE_SPACING
from docx.enum.table import WD_TABLE_ALIGNMENT

BASE = '/home/xzx/data-mining-report'
FIG = f'{BASE}/experiments/output'
INK = RGBColor(0x0B, 0x0B, 0x0B)
ACCENT = '2A78D6'
LIGHT = 'DEEAF6'

doc = Document()
sec = doc.sections[0]
sec.page_width, sec.page_height = Cm(21), Cm(29.7)
sec.top_margin = sec.bottom_margin = Cm(2.4)
sec.left_margin = sec.right_margin = Cm(2.6)

# 默认样式
normal = doc.styles['Normal']
normal.font.name = 'Times New Roman'
normal.element.rPr.rFonts.set(qn('w:eastAsia'), '宋体')
normal.font.size = Pt(12)
normal.font.color.rgb = INK


def set_run(r, cn='宋体', en='Times New Roman', size=12, bold=False, color=INK):
    r.font.name = en
    r._element.rPr.rFonts.set(qn('w:eastAsia'), cn)
    r.font.size = Pt(size)
    r.font.bold = bold
    r.font.color.rgb = color


def para(text='', cn='宋体', size=12, bold=False, align=None, indent=False,
         before=0, after=0, line=1.4, bold_prefix=None, color=INK):
    p = doc.add_paragraph()
    pf = p.paragraph_format
    pf.space_before, pf.space_after = Pt(before), Pt(after)
    pf.line_spacing = line
    if align is not None:
        p.alignment = align
    if indent:
        pf.first_line_indent = Pt(size * 2)
    if bold_prefix:
        set_run(p.add_run(bold_prefix), cn, 'Times New Roman', size, True, color)
    if text:
        set_run(p.add_run(text), cn, 'Times New Roman', size, bold, color)
    return p


def h1(text):
    return para(text, cn='黑体', size=15, bold=True, before=14, after=8, line=1.3)


def h2(text):
    return para(text, cn='黑体', size=13, bold=True, before=10, after=6, line=1.3)


def body(text, prefix=None):
    return para(text, indent=True, bold_prefix=prefix, after=2)


def caption(text):
    return para(text, cn='黑体', size=10.5, bold=True,
                align=WD_ALIGN_PARAGRAPH.CENTER, before=6, after=4, line=1.2)


def add_fig(path, w_cm, caption_text):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(6)
    p.paragraph_format.space_after = Pt(0)
    p.add_run().add_picture(path, width=Cm(w_cm))
    caption(caption_text)


def add_table(headers, rows, widths_cm, size=10, first_left=True):
    t = doc.add_table(rows=len(rows) + 1, cols=len(headers))
    t.style = 'Table Grid'
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    t.autofit = False
    for ci, w in enumerate(widths_cm):
        for cell in t.columns[ci].cells:
            cell.width = Cm(w)
    for ci, htext in enumerate(headers):
        cell = t.cell(0, ci)
        cell.text = ''
        p = cell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        set_run(p.add_run(htext), cn='黑体', size=size, bold=True,
                color=RGBColor(0xFF, 0xFF, 0xFF))
        tcPr = cell._tc.get_or_add_tcPr()
        shd = OxmlElement('w:shd')
        shd.set(qn('w:val'), 'clear'); shd.set(qn('w:fill'), ACCENT)
        tcPr.append(shd)
    for ri, row in enumerate(rows, 1):
        for ci, val in enumerate(row):
            cell = t.cell(ri, ci)
            cell.text = ''
            p = cell.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT if (ci == 0 and first_left) \
                else WD_ALIGN_PARAGRAPH.CENTER
            set_run(p.add_run(str(val)), size=size)
            if ri % 2 == 0:
                tcPr = cell._tc.get_or_add_tcPr()
                shd = OxmlElement('w:shd')
                shd.set(qn('w:val'), 'clear'); shd.set(qn('w:fill'), LIGHT)
                tcPr.append(shd)
    para('', size=6, after=6, line=1.0)
    return t


def page_number_footer():
    footer = sec.footer
    p = footer.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run()
    f1 = OxmlElement('w:fldChar'); f1.set(qn('w:fldCharType'), 'begin')
    it = OxmlElement('w:instrText'); it.set(qn('xml:space'), 'preserve'); it.text = 'PAGE'
    f2 = OxmlElement('w:fldChar'); f2.set(qn('w:fldCharType'), 'end')
    r._r.append(f1); r._r.append(it); r._r.append(f2)
    r.font.size = Pt(9)


page_number_footer()

# ================= 封面 =================
for _ in range(5):
    para('', line=1.0)
para('基于用户行为数据的电商购买行为分析与预测', cn='黑体', size=22, bold=True,
     align=WD_ALIGN_PARAGRAPH.CENTER, after=10, line=1.3)
para('数据挖掘课程实验报告', cn='黑体', size=16, bold=False,
     align=WD_ALIGN_PARAGRAPH.CENTER, after=60, line=1.2)
for t in ['课程名称：数据挖掘', '汇报人：＿＿＿＿＿＿', '学　号：＿＿＿＿＿＿', '日　期：2026 年 11 月']:
    para(t, size=14, align=WD_ALIGN_PARAGRAPH.CENTER, after=8, line=1.4)
doc.add_page_break()

# ================= 摘要 =================
para('摘　要', cn='黑体', size=15, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, after=8)
body('本报告以电商平台用户行为数据为研究对象，综合运用聚类分析、关联规则挖掘与分类预测等数据挖掘方法，'
     '完成了用户价值分群、商品关联规则挖掘与购买行为预测三项实验。结果表明：（1）基于 RFM 的 K-means 分群可将购买用户划分为'
     '高价值、活跃、尝试型与流失风险四类，用户价值高度集中；（2）纯购买购物篮极为稀疏，引入加购意图后强关联规则由 63 条增至 '
     '1,789 条，最高提升度达 16.48，可用于捆绑销售设计；（3）在用户-商品粒度上，XGBoost 模型的购买预测 AUC 达 0.975，'
     '显著优于线性模型，用户对目标商品的重复浏览是最重要的预测特征；同时实验表明特征防泄漏设计对预测评估的真实性至关重要。')
para('数据挖掘；RFM 分群；关联规则；购买预测；XGBoost', indent=True, bold_prefix='关键词：', after=10)

# ================= 一、研究目标与意义 =================
h1('一、研究目标与意义')
body('随着电子商务的快速发展，电商平台积累了海量用户行为数据，涵盖浏览、收藏、加购、购买等多种行为。'
     '如何从这些数据中挖掘用户价值规律、商品关联规律与购买决策规律，是数据挖掘技术在电商领域的重要应用方向。'
     '本文以淘宝用户行为公开数据为对象，综合运用聚类分析、关联规则挖掘与分类预测三类方法，开展三项研究：'
     '（1）构建基于 RFM 的用户价值分群模型，刻画不同价值群体的行为特征；'
     '（2）挖掘商品（品类）间的频繁项集与强关联规则，揭示用户的关联购买模式；'
     '（3）建立用户-商品粒度的购买行为预测模型，并对多种分类算法进行对比评估。')
body('本课题完整覆盖数据挖掘"聚类—关联—分类"三大经典任务，可检验经典算法在大规模真实行为数据上的适用性与局限性，'
     '特别是长尾商品分布下关联规则挖掘的可行方案，以及特征防泄漏设计对预测评估真实性的影响。'
     '实践上，用户分群可为精准营销与用户运营提供依据，关联规则可支撑捆绑销售与交叉推荐，'
     '购买预测可支撑个性化推荐排序与营销触达，对提升电商平台转化率与用户黏性具有直接应用价值。')

# ================= 二、研究现状 =================
h1('二、研究现状')
h2('（一）用户分群研究')
body('RFM 模型由 Hughes 于 1994 年提出，是客户价值分析的经典框架[3]，通过最近购买时间（R）、购买频率（F）'
     '与消费金额（M）三个维度刻画客户价值。在电商场景下，研究者将其扩展为 RFMC、RFMTC 等模型，'
     '融入加购、收藏等行为指标以弥补金额数据缺失的问题。聚类方法方面，K-means 因简单高效成为客户细分中最常用的算法，'
     '层次聚类、DBSCAN 等方法亦有应用；聚类个数通常结合轮廓系数等指标与业务可解释性共同确定。')
h2('（二）关联规则挖掘')
body('Agrawal 等最早提出关联规则挖掘问题，并于 1994 年给出经典的 Apriori 算法，通过逐层搜索与剪枝挖掘频繁项集[1]；'
     'Han 等提出 FP-Growth 算法，以 FP 树压缩事务数据库，避免了候选集的大量生成[2]。'
     '购物篮分析是关联规则最典型的应用场景，通常以支持度、置信度与提升度三个指标度量规则的强度与价值；'
     '近年来研究向序列模式挖掘、加权关联规则等方向不断扩展。')
h2('（三）购买行为预测')
body('早期研究以逻辑回归等统计模型为主；随着集成学习的发展，随机森林、梯度提升树及 XGBoost[4] '
     '在结构化行为特征上取得显著优势；深度学习方法方面，Wide&Deep[5] 将线性部分与深度网络相结合，'
     'DeepFM 等模型进一步在点击率与购买预测场景得到广泛应用。已有研究共识表明，'
     '基于用户行为序列构造的统计特征（如行为计数、行为新近度、转化率）对预测性能的提升至关重要[6]。')
h2('（四）现状小结')
body('现有研究多聚焦于单一任务的算法改进，将聚类、关联规则与分类预测整合于同一业务场景、'
     '形成"分群—选品—触达"完整分析闭环的研究相对较少。本文以此为目标，在统一数据集上完成三项实验并进行系统性分析。')

# ================= 三、研究内容与实验设计 =================
h1('三、研究内容与实验设计')
h2('（一）数据集与预处理')
body('本文采用淘宝用户行为公开数据集（UserBehavior）的抽样版本，共 1,048,575 条行为记录，字段说明如表 1 所示。'
     '数据时间跨度为 2017 年 9 月至 2018 年 8 月，其中购买事件集中于 2017-11-25 至 2017-12-03，'
     '共覆盖 10,202 名用户、412,369 种商品与 5,859 个品类。')
add_table(['字段', '含义'],
          [['user_id', '用户标识'], ['item_id', '商品标识'], ['category_id', '商品品类标识'],
           ['behavior', '行为类型（pv/cart/fav/buy）'],
           ['timestamp', '行为时间戳'], ['datetime', '行为时间（日期字符串）']],
          [4.5, 11.3], size=10)
caption('表 1  数据集字段说明')
body('预处理工作包括：为无表头文件补充字段名、解析时间戳与日期字符串、类型转换，并完成缺失值与重复行检查'
     '（数据无缺失、无重复）。行为类型分布如表 2 所示。')
add_table(['行为类型', '记录数', '占比'],
          [['浏览 pv', '940,047', '89.65%'], ['加购 cart', '57,861', '5.52%'],
           ['收藏 fav', '29,353', '2.80%'], ['购买 buy', '21,315', '2.03%']],
          [5.0, 5.4, 5.4], size=10)
caption('表 2  行为类型分布')

h2('（二）实验一设计：基于 RFM 的用户分群')
body('以购买行为构造 RFM 特征：R 为最近一次购买距参考日（数据中最后购买时刻）的天数，F 为购买次数，'
     'M 为购买商品种类数。由于数据中购买窗口较短（9 天），R 的取值域有限，分群解释中以 F、M 为主、R 为辅。'
     '特征经对数变换与 Z-score 标准化后，采用 K-means 聚类；以轮廓系数与肘部法则确定 K 的候选范围，'
     '并兼顾业务可解释性确定最终 K。分群完成后，结合 F、M 及行为画像特征（浏览、加购、收藏均值、活跃天数、转化率）'
     '对各簇命名与解读。')
h2('（三）实验二设计：关联规则挖掘')
body('以用户为单位构造购物篮。基础方案为"纯购买篮"，即用户窗口内购买的商品（品类）集合；'
     '扩展方案为"购买∪加购篮"，将加购行为作为购买意图信号纳入篮构造。采用 Apriori 算法挖掘频繁项集，'
     '按支持度、置信度、提升度筛选强关联规则；为适应不同稀疏程度，支持度阈值按"频繁项集规模适中"的原则自适应选取，'
     '并分别报告商品级与品类级结果。')
h2('（四）实验三设计：购买行为预测')
body('任务定义在用户-商品粒度：预测用户是否会购买其浏览过的商品。正例为实际发生的（用户, 商品）购买对共 20,252 个；'
     '负例为浏览未购买对，从 457,475 个候选中负采样 80,000 个，正负比约 1:4。特征共 13 维，分为三组：'
     '（1）用户-商品交互特征：用户对目标商品的浏览、加购、收藏次数；'
     '（2）热度特征：商品与品类的浏览量、加购量、购买量（统计他人行为）；'
     '（3）用户画像特征：用户总浏览/加购/购买量、活跃天数及品类偏好。'
     '防泄漏设计包括两点：所有计数仅统计参考时刻（正例为首次购买时刻，负例为截止日 2017-12-01）之前的事件；'
     '热度特征严格排除用户自身事件。对比逻辑回归、决策树、随机森林与 XGBoost 四种模型，'
     '评估指标为准确率、精确率、召回率、F1 与 AUC，并以 5 折分层交叉验证检验稳定性；另设特征消融实验验证交互特征的贡献。')
h2('（五）实验环境')
body('实验基于 Python 3.12 完成，主要使用 pandas、scikit-learn、mlxtend、xgboost 与 matplotlib 等库；'
     '全部实验代码、图表与中间结果随报告一并提供。')

# ================= 四、实验结果与分析 =================
h1('四、实验结果与分析')
h2('（一）探索性数据分析')
body('行为类型分布如图 1 所示：浏览占 89.65%，加购 5.52%，收藏 2.80%，购买仅 2.03%，呈显著长尾分布。'
     '图 2 给出各行为的参与用户数：10,175 名用户浏览过商品（占 99.7%），最终发生购买的用户为 7,000 人，'
     '整体"浏览→购买"转化路径长、转化率低，符合电商场景的一般规律；同时也说明购买行为稀疏，'
     '对后续关联规则挖掘与预测建模提出了挑战。')
add_fig(f'{FIG}/fig1_behavior_dist.png', 11, '图 1  行为类型分布')
add_fig(f'{FIG}/fig4_funnel.png', 10.5, '图 2  各行为参与用户数（用户漏斗视角）')

h2('（二）实验一结果：用户价值分群')
body('聚类个数选择结果如图 3 所示：轮廓系数在 K=2 时为 0.433，K=4 时为 0.426，K=5~7 时继续缓升至 0.468，'
     '但新增簇仅对中等价值群体做进一步细分。综合考虑轮廓系数与业务可解释性，最终选定 K=4。')
add_fig(f'{FIG}/fig7_k_selection.png', 14, '图 3  聚类个数 K 的选择')
body('分群画像如表 3 所示，各簇行为特征雷达图如图 4 所示。高价值客户（重度买家）1,174 人、占 16.8%，'
     '平均购买 7.71 次、购买商品 7.20 种，活跃天数 115 天，浏览-购买转化率 5.81%，是平台的核心价值人群；'
     '活跃买家 1,439 人，购买频次与广度中等；尝试型买家 1,809 人，R 均值仅 0.39 天，刚发生购买但频次低，处于决策期；'
     '低活跃/流失风险买家 2,578 人、占 36.8%，购买 1~2 次后趋于沉默。')
add_table(['客户类型', '人数(占比)', 'R均值', 'F均值', 'M均值', 'pv均值', '活跃天数', '转化率'],
          [['高价值客户', '1,174 (16.8%)', '0.59', '7.71', '7.20', '132.73', '115.05', '5.81%'],
           ['活跃买家', '1,439 (20.6%)', '2.99', '3.78', '3.58', '115.01', '97.10', '3.29%'],
           ['尝试型买家', '1,809 (25.8%)', '0.39', '1.84', '1.77', '81.82', '68.02', '2.25%'],
           ['低活跃/流失风险买家', '2,578 (36.8%)', '4.61', '1.36', '1.34', '91.54', '75.50', '1.49%']],
          [4.5, 2.1, 1.4, 1.4, 1.4, 1.7, 1.6, 1.7], size=9.5)
caption('表 3  各客户分群画像（K=4）')
add_fig(f'{FIG}/fig8_cluster_radar.png', 9, '图 4  各客户分群行为画像雷达图（标准化 z 分数）')
body('结果表明用户价值高度集中，运营上应针对不同群体采取差异化策略：高价值客户配置会员权益与复购激励，'
     '流失风险客户以限时优惠唤醒，尝试型客户进行针对性推荐以促进转化。')

h2('（三）实验二结果：关联规则挖掘')
body('首先，纯购买篮的挖掘结果极为稀疏：人均购买仅 3.04 件，而商品种类达 18,338 种，'
     '商品级在 0.05% 支持度下频繁项集全部为一元集，无法产生任何关联规则；品类级在 0.2% 支持度下亦仅 63 条规则。'
     '其次，将加购行为纳入篮构造后规则显著丰富，两种方案的对比见表 4 与图 5：篮数由 7,000 增至 9,129，'
     '平均每篮品类由 3.04 个增至 8.67 个，频繁项集增至 754 个，强关联规则增至 1,789 条。')
add_table(['篮构造', '篮数', '平均篮内品类', '频繁项集', '强关联规则'],
          [['纯购买篮（品类级）', '7,000', '3.04', '309（支持度0.2%）', '63'],
           ['购买∪加购篮（品类级）', '9,129', '8.67', '754（支持度0.4%）', '1,789']],
          [5.4, 2.0, 2.9, 3.0, 2.5], size=10)
caption('表 4  两种篮构造方式的挖掘效果对比')
add_fig(f'{FIG}/fig12_basket_compare.png', 12, '图 5  篮构造方式对规则挖掘的影响')
body('表 5 给出提升度最高的若干规则：品类 1216617 与 4069500 双向关联，提升度高达 16.48，'
     '即两者同时购买的概率是随机情况的 16 倍以上；规则 2558244→3738615 的置信度达 46.3%；'
     '此外还出现了"二元→二元"的高价值规则。图 6 展示了 Top 10 规则的提升度分布。')
add_table(['规则（品类）', '支持度', '置信度', '提升度'],
          [['1216617 → 4069500', '0.41%', '22.6%', '16.48'],
           ['4069500 → 1216617', '0.41%', '29.6%', '16.48'],
           ['3738615 → 2558244', '0.81%', '19.2%', '10.94'],
           ['2558244 → 3738615', '0.81%', '46.3%', '10.94'],
           ['{1320293, 2355072} → {2520377, 982926}', '0.43%', '21.8%', '10.69']],
          [7.2, 2.6, 2.8, 3.2], size=10)
caption('表 5  品类级强关联规则（购买∪加购扩展篮，Top 5）')
add_fig(f'{FIG}/fig11_rules_top10.png', 13, '图 6  品类级 Top 10 强关联规则（提升度）')
body('上述结果表明：在长尾商品分布下，仅凭购买数据难以获得可靠的关联规则，引入加购等意图行为是提升'
     '关联规则挖掘效果的关键；所得规则可直接用于捆绑销售、组合推荐与品类导航设计。')

h2('（四）实验三结果：购买行为预测')
body('四种模型的测试集对比结果如表 6 与图 7 所示：逻辑回归 AUC 为 0.850，决策树 0.950，随机森林 0.968，'
     'XGBoost 最优，AUC 达 0.975、F1 为 0.841；5 折交叉验证下各模型 AUC 与测试集一致'
     '（XGBoost 0.975±0.002），结论稳定。集成学习显著优于线性模型，表明特征间存在明显的非线性交互。')
add_table(['模型', '准确率', '精确率', '召回率', 'F1', 'AUC'],
          [['逻辑回归', '0.849', '0.763', '0.366', '0.495', '0.850'],
           ['决策树', '0.897', '0.706', '0.841', '0.767', '0.950'],
           ['随机森林', '0.927', '0.802', '0.846', '0.823', '0.968'],
           ['XGBoost', '0.932', '0.802', '0.883', '0.841', '0.975']],
          [3.0, 2.5, 2.5, 2.5, 2.3, 2.5], size=10)
caption('表 6  购买行为预测模型对比（测试集）')
add_fig(f'{FIG}/fig13_roc.png', 10, '图 7  购买行为预测 ROC 曲线对比')
body('特征重要性如图 8 所示：用户对目标商品本身的浏览次数贡献最大（46.1%），其次为用户在目标品类的浏览'
     '（16.2%）与用户历史购买（10.9%），商品/品类热度合计约 13%。特征消融实验进一步验证：'
     '去除用户-商品交互特征后，随机森林 AUC 由 0.968 降至 0.911。')
add_fig(f'{FIG}/fig14_feature_importance.png', 11, '图 8  随机森林特征重要性')
body('需要特别说明的是，实验过程中曾发现热度特征若混入用户自身购买事件，会造成标签泄漏、AUC 虚高至 0.997；'
     '经修正（热度仅统计他人事件、所有计数限制在参考时刻之前）后得到上述真实结果。'
     '这一过程说明评估购买预测模型时，特征防泄漏设计对结果真实性至关重要。')

h2('（五）扩展实验：用户级复购预测')
body('作为对照，本文还开展了用户级复购预测实验：以 2017-11-29 前的行为构造 21 维用户特征，'
     '预测其后 5 天是否发生购买（正例率 53.25%）。结果如表 7 所示：最优模型（逻辑回归）AUC 仅 0.604，'
     '随机森林 0.595，XGBoost 0.567。该对照表明，在聚合的用户层面，事前行为对短期复购的区分力有限；'
     '用户-商品粒度建模能充分利用交互信息，效果显著更优。建模粒度的选择本身即本课题的一个方法性结论。')
add_table(['模型', '测试集 AUC', '5 折交叉验证 AUC'],
          [['逻辑回归', '0.595', '0.604 ± 0.005'],
           ['决策树', '0.582', '0.586 ± 0.008'],
           ['随机森林', '0.584', '0.595 ± 0.008'],
           ['XGBoost', '0.563', '0.567 ± 0.012']],
          [6.0, 4.9, 4.9], size=10)
caption('表 7  扩展实验：用户级复购预测结果')

# ================= 五、总结与展望 =================
h1('五、总结与展望')
body('本文在统一电商行为数据集上完成了三项实验，得到以下结论：（1）用户价值高度集中，16.8% 的重度买家贡献了大部分购买，'
     '分群结果为差异化运营提供了依据；（2）购买数据稀疏，引入加购意图后强关联规则由 63 条增至 1,789 条，'
     '最高提升度 16.48，可用于捆绑销售设计；（3）用户-商品粒度的交互特征是购买预测的核心，XGBoost 模型 AUC 达 0.975，'
     '且特征防泄漏设计对结果真实性至关重要。')
body('后续工作可从三方面展开：引入商品文本、价格等异质特征以丰富特征空间；尝试 Wide&Deep、DeepFM 等深度模型'
     '进一步提升预测性能；将分群、关联与预测结果打通，构建"分群—选品—触达"的个性化运营闭环。')

h1('参考文献')
refs = [
    '[1] Agrawal R, Srikant R. Fast algorithms for mining association rules[C]. Proceedings of the 20th VLDB Conference, 1994.',
    '[2] Han J, Pei J, Yin Y. Mining frequent patterns without candidate generation[C]. Proceedings of ACM SIGMOD, 2000.',
    '[3] Hughes A M. Strategic Database Marketing[M]. Chicago: Probus Publishing, 1994.',
    '[4] Chen T, Guestrin C. XGBoost: A scalable tree boosting system[C]. Proceedings of ACM KDD, 2016.',
    '[5] Cheng H T, Koc L, Harmsen J, et al. Wide & deep learning for recommender systems[C]. Proceedings of the 1st Workshop on Deep Learning for Recommender Systems, 2016.',
    '[6] 韩家炜, 坎伯, 裴健. 数据挖掘：概念与技术（第 3 版）[M]. 北京: 机械工业出版社, 2012.',
]
for r in refs:
    para(r, size=10.5, after=3, line=1.3)

out = f'{BASE}/实验报告.docx'
doc.save(out)
print('saved:', out)
