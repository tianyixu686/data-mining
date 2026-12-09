# -*- coding: utf-8 -*-
"""生成《研究计划.docx》：A4 一页，宋体小四正文、黑体标题、固定行距。"""
from docx import Document
from docx.shared import Pt, Cm, RGBColor
from docx.oxml.ns import qn
from docx.enum.text import WD_ALIGN_PARAGRAPH

doc = Document()

# ---------- 页面设置：A4，上下 2cm，左右 2.2cm ----------
sec = doc.sections[0]
sec.page_width, sec.page_height = Cm(21), Cm(29.7)
sec.top_margin = sec.bottom_margin = Cm(2)
sec.left_margin = sec.right_margin = Cm(2.2)

# ---------- 默认样式 ----------
normal = doc.styles['Normal']
normal.font.name = 'Times New Roman'
normal.element.rPr.rFonts.set(qn('w:eastAsia'), '宋体')
normal.font.size = Pt(12)
normal.font.color.rgb = RGBColor(0, 0, 0)


def para(text, cn='宋体', en='Times New Roman', size=12, bold=False,
         align=None, indent=False, line=15, before=0, after=0, bold_prefix=None):
    p = doc.add_paragraph()
    pf = p.paragraph_format
    pf.space_before, pf.space_after = Pt(before), Pt(after)
    from docx.enum.text import WD_LINE_SPACING
    pf.line_spacing_rule = WD_LINE_SPACING.EXACTLY
    pf.line_spacing = Pt(line)
    if align is not None:
        p.alignment = align
    if indent:
        pf.first_line_indent = Pt(size * 2)  # 首行缩进两字符
    if bold_prefix:
        r0 = p.add_run(bold_prefix)
        set_run(r0, cn, en, size, True)
    r = p.add_run(text)
    set_run(r, cn, en, size, bold)
    return p


def set_run(run, cn, en, size, bold):
    run.font.name = en
    run._element.rPr.rFonts.set(qn('w:eastAsia'), cn)
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.color.rgb = RGBColor(0, 0, 0)


# ---------- 标题 ----------
para('基于用户行为数据的电商购买行为分析与预测——研究计划',
     cn='黑体', size=14, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER,
     line=20, after=4)

# ---------- 一、研究目标与意义 ----------
para('一、研究目标与意义', cn='黑体', size=12, bold=True, line=16, before=4, after=2)
para('以电商平台海量用户行为数据（浏览、收藏、加购、购买）为研究对象，综合运用聚类分析、关联规则挖掘与分类预测等数据挖掘方法，完成三项任务：（1）构建基于 RFM 的用户价值分群模型，刻画不同价值群体的行为特征；（2）挖掘商品间的频繁项集与强关联规则，揭示用户的关联购买模式；（3）建立并对比多种购买行为预测模型，识别影响购买行为的关键特征。',
     indent=True, bold_prefix='研究目标：')
para('本课题覆盖数据挖掘"聚类—关联—分类"三大经典任务，可验证经典算法在大规模真实行为数据上的适用性与局限性，形成完整的数据挖掘应用流程；用户分群可为精准营销提供依据，关联规则可支撑捆绑销售与交叉推荐，购买预测可支撑个性化推荐与运营配置，对提升电商平台转化率与用户黏性具有直接应用价值。',
     indent=True, bold_prefix='研究意义：')

# ---------- 二、研究现状 ----------
para('二、研究现状', cn='黑体', size=12, bold=True, line=16, before=4, after=2)
para('RFM 模型（Hughes, 1994）是客户价值分析的经典框架，后续研究引入收藏、加购等行为指标加以扩展；K-means、层次聚类等算法被广泛用于客户细分与画像构建。',
     indent=True, bold_prefix='用户分群：')
para('Apriori（Agrawal et al., 1994）与 FP-Growth（Han et al., 2000）是频繁模式挖掘的基石，在购物篮分析中应用广泛；近年研究向序列模式挖掘、加权关联规则等方向扩展。',
     indent=True, bold_prefix='关联规则：')
para('传统研究以逻辑回归、决策树及随机森林、XGBoost（Chen & Guestrin, 2016）等集成学习为主；深度学习如 Wide&Deep（Cheng et al., 2016）、DeepFM 等在点击率与购买预测上效果显著，行为序列统计特征对性能提升至关重要。',
     indent=True, bold_prefix='购买行为预测：')
para('现有研究多聚焦单一任务，将聚类、关联规则与分类预测整合于同一业务场景、形成分析闭环的研究相对较少；经典算法在大规模行为数据上的效率与可解释性仍有待验证。',
     indent=True, bold_prefix='现状小结：')

# ---------- 三、拟研究内容 ----------
para('三、拟研究内容', cn='黑体', size=12, bold=True, line=16, before=4, after=2)
para('采用淘宝用户行为数据集 UserBehavior（约 1 亿条行为记录，含浏览、购买、加购、收藏四类行为），完成缺失值与异常处理、抽样与时间窗口划分，构建订单级购物篮数据集。',
     indent=True, bold_prefix='1. 数据获取与预处理：')
para('提取 R（最近购买时间）、F（购买频率）、M（购买数量）特征并融合加购、收藏指标；采用 K-means 聚类划分客户价值等级，结合可视化刻画各群体特征画像。',
     indent=True, bold_prefix='2. 基于 RFM 的用户分群：')
para('以用户订单为购物篮，使用 Apriori/FP-Growth 挖掘频繁项集，依据支持度、置信度与提升度筛选强关联规则，结合业务解读提出捆绑销售建议。',
     indent=True, bold_prefix='3. 商品关联规则挖掘：')
para('以"用户是否购买指定商品"为预测目标，构造用户行为统计、商品热度与用户-商品交互特征；对比逻辑回归、决策树、随机森林、XGBoost 等模型，以准确率、召回率、F1 值与 AUC 综合评估并分析特征重要性。',
     indent=True, bold_prefix='4. 购买行为预测建模：')
para('对分群结果、关联规则与预测效果进行图表可视化，形成完整的电商用户行为分析报告。',
     indent=True, bold_prefix='5. 结果可视化与总结：')
para('数据预处理 → 用户分群（聚类）→ 购物篮分析（关联规则）→ 购买预测（分类）→ 可视化与业务解读。实验工具：Python（pandas、scikit-learn、mlxtend、matplotlib）。',
     indent=True, bold_prefix='技术路线：')
para('用户价值分群体系与特征画像；商品关联规则集及业务建议；购买预测模型对比评估结论；专题汇报 PPT 与实验报告。',
     indent=True, bold_prefix='预期成果：')

# ---------- 参考文献 ----------
para('参考文献', cn='黑体', size=10.5, bold=True, line=13, before=4, after=1)
refs = [
    '[1] Agrawal R, Srikant R. Fast algorithms for mining association rules[C]. VLDB, 1994.',
    '[2] Han J, Pei J, Yin Y. Mining frequent patterns without candidate generation[C]. SIGMOD, 2000.',
    '[3] Hughes A M. Strategic Database Marketing[M]. Chicago: Probus Publishing, 1994.',
    '[4] Chen T, Guestrin C. XGBoost: A scalable tree boosting system[C]. KDD, 2016.',
    '[5] Cheng H T, et al. Wide & Deep learning for recommender systems[C]. RecSys, 2016.',
    '[6] 韩家炜, 等. 数据挖掘：概念与技术（第 3 版）[M]. 机械工业出版社, 2012.',
]
for r in refs:
    para(r, size=9, line=11)

out = '/home/xzx/data-mining-report/研究计划.docx'
doc.save(out)
print('saved:', out)
