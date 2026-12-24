import os,sys,csv
from pathlib import Path
os.chdir(Path(__file__).resolve().parent)
from check import groups
import numpy as np
from docx import Document
from docx.shared import Pt,Cm,RGBColor
from docx.oxml import OxmlElement as E
from docx.oxml.ns import qn
from PIL import Image,ImageDraw,ImageFont
d=Document()
sec=d.sections[0]
sec.page_height=Cm(29.7);sec.page_width=Cm(21)
sec.left_margin=sec.right_margin=Cm(2.25)
sec.top_margin=Cm(2.15);sec.bottom_margin=Cm(2.05)
navy='173454';teal='00796F'
def write(p,s,size=11,color='24384C',bold=False,space=5,line=19):
    pf=p.paragraph_format;pf.space_before=Pt(0);pf.space_after=Pt(space);pf.line_spacing=Pt(line)
    r=p.add_run(s);r.bold=bold;r.font.name='Calibri';r.font.size=Pt(size);r.font.color.rgb=RGBColor.from_string(color)
    r._element.rPr.rFonts.set(qn('w:eastAsia'),'微软雅黑')
    return p
def p(s):return write(d.add_paragraph(),s)
def title(s):write(d.add_heading('',1),s,19,navy,True,10,30)
def sub(s):write(d.add_heading('',2),s,13,teal,True,4,24)
def cap(s):write(d.add_paragraph(),s,9,'496078',False,5,15)
def node(tag,*items):
    n=E('m:'+tag)
    for it in items:
        if isinstance(it,str):
            r=E('m:r');z=E('m:t');z.set(qn('xml:space'),'preserve');z.text=it;r.append(z);n.append(r)
        else:n.append(it)
    return n
def idx(a,b):return node('sSub',node('e',a),node('sub',b))
def power(a,b):return node('sSup',node('e',a),node('sup',b))
def frac(a,b):return node('f',node('num',*a),node('den',*b))
def summ(lo,hi,*body):
    prop=node('naryPr')
    for key,value in [('chr','∑'),('limLoc','subSup')]:
        el=E('m:'+key);el.set(qn('m:val'),value);prop.append(el)
    return node('nary',prop,node('sub',lo),node('sup',hi),node('e',*body))
expressions=iter([
['x = (',idx('x','t−L+1'),', …, ',idx('x','t'),')ᵀ   →   ŷ = (',idx('ŷ','t+1'),', …, ',idx('ŷ','t+H'),')ᵀ'],
['T = ',idx('M','25'),' x,    R = x − T,    ŷ = ',idx('W','r'),' R + ',idx('W','t'),' T + ',idx('b','r'),' + ',idx('b','t')],
[idx(node('box',node('e',idx('M','k'),'(x)')),'i'),' = ',frac(['1'],['k']),summ('j=−r','r',idx('x','clip(i+j, 1, L)'))],
['f(d) = ',frac([summ('i=d+1','L','|',idx('x','i'),' − ',idx('x','i−d'),'|')],['(L − d)(σ(x) + 0.00001)'])],
['α = softmax(A [f(1), f(24)]ᵀ + c),    T = ',idx('∑','k∈{7,25,49}'),' ',idx('α','k'),' ',idx('M','k'),'(x)'],
['MSE = ',frac([summ('i=1','N',power(idx('e','i'),'2'))],['N']),'     MAE = ',frac([summ('i=1','N','|',idx('e','i'),'|')],['N']),'     e = ŷ − y']])
def eq(s):
    par=d.add_paragraph()
    par.alignment=1
    par.paragraph_format.space_after=Pt(4)
    par.paragraph_format.line_spacing=1.0
    par._p.append(node('oMathPara',node('oMath',*next(expressions))))

def page(s):
    d.add_page_break();title(s)
def table(rows):
    t=d.add_table(rows=0,cols=len(rows[0]))
    for i,row in enumerate(rows):
        for cell,v in zip(t.add_row().cells,row):
            fill=E('w:shd');fill.set(qn('w:fill'),navy if i==0 else ('E7F3F2' if i%2 else 'F3F6FA'))
            cell._tc.get_or_add_tcPr().append(fill)
            write(cell.paragraphs[0],str(v),9,'FFFFFF' if not i else navy,i==0,1,18).alignment=1
def stat(i,h,m):
    return np.array([v for (k,l,s),v in groups[i].items() if k==h and l==m])
def val(i,h,m,j=0):return stat(i,h,m)[:,j].mean()
def fmt(x):return '%.4f'%x
def chart():
    im=Image.new('RGB',(1700,485),'white');g=ImageDraw.Draw(im)
    font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',30)
    a,b=[np.load('results/ETTh2_192_'+m+'.npz') for m in ('DLinear','AMS')]
    series=[a['true'],a['pred'],b['pred']]
    lo=min(v.min() for v in series);hi=max(v.max() for v in series)
    for i in range(5):
        y=390-i*78
        g.line((135,y,1630,y),'#DFE7EB',3);g.text((15,y-18),'%.2f'%(lo+(hi-lo)*i/4),'#43566B',font)
    for j,(v,c,n) in enumerate(zip(series,['#1C3550','#D77A38','#00947D'],['实测 OT','DLinear','AMS'])):
        g.line([(135+i*1495/191,390-312*float((e-lo)/(hi-lo))) for i,e in enumerate(v)],c,5)
        g.line((450+320*j,30,530+320*j,30),c,7);g.text((550+320*j,7),n,c,font)
    for i in [1,48,96,144,192]:g.text((115+(i-1)*1495/191,404),str(i),'#43566B',font)
    im.save('prediction.png')
    d.add_picture('prediction.png',width=Cm(16.4))
write(sec.header.paragraphs[0],'机器学习课程   /   期末报告                                         时间序列预测     •     DLinear',9,teal,True)
ft=write(sec.footer.paragraphs[0],'AAAI 2023    /    论文复现与扩展实验                                          ',9,navy)
field=E('w:fldSimple');field.set(qn('w:instr'),'PAGE');ft._p.append(field)
title('自适应多尺度分解能改善长期预测吗？')
sub('DLinear 的部分复现与窗口选择实验')
cap('姓名 ____________________       学号 ____________________       班级 ____________________')
sub('摘要')
p('对变压器负载和油温做多步预测时，平滑窗口太短容易保留噪声，太长则可能抹去局部变化。本文复现 Zeng 等人的 DLinear，并检验按历史波动分配窗口权重能否降低预测误差。在两套电力数据上，统一学习率下，自适应模型在四项任务中的三项降低了平均均方误差。最大的降幅出现在 ETTh2 的 192 步预测，但几乎全部来自一次重复。提高学习率后，模型把约 99% 的权重分给最短窗口。实验说明，评价门控的价值需要同时控制窗口长度、优化设置和随机种子。')
cap('关键词    长期时间序列预测　移动平均　线性模型　消融实验　随机种子')
sub('1    研究背景与问题定义')
p('Zeng 等人 [1] 在多个长期预测基准上发现，简单线性映射也能超过当时若干基于 Transformer 的模型。其意义在于要求复杂模型接受强基线检验。本文聚焦原文中的线性模型家族，未重新训练 Transformer，因此不据此推广不同架构的优劣。')
p('在时刻 t 已观测到 C 个变量各 L 个连续采样值，目标是一次预测随后 H 个采样点。令每个通道的历史为列向量 x，预测为 ŷ。所有通道共享参数，通道之间不交换信息。这里 L = 336，H 取 96 或 192。ETTh 每小时采样，两个任务分别预测未来 4 天和 8 天。')
eq('x = (xₜ₋ₗ₊₁, …, xₜ)ᵀ      →      ŷ = (ŷₜ₊₁, …, ŷₜ₊ₕ)ᵀ')
sub('2    原模型与基线')
p('Linear 直接对历史序列做一次仿射变换。NLinear 先减去窗口末值，预测后再加回该值，从而使输入整体平移时输出也等量平移。DLinear 用居中移动平均 M₂₅ 分离趋势 T 与残差 R，边界处复制当前窗口的端点，不使用未来观测。')
eq('T = M₂₅ x,      R = x − T,      ŷ = Wᵣ R + Wₜ T + bᵣ + bₜ')
p('两个权重矩阵均有 H 行、L 列。由于固定窗口平均和残差运算都是线性的，分解改变了参数化和优化过程，整体依然是仿射映射。')
page('3    从固定窗口到自适应分解')
sub('3.1    为什么需要等权对照')
p('一段序列可能同时包含短时波动和较慢的基线变化。单一的 25 点平均无法随输入调整平滑尺度。FEDformer [2] 已探索多种移动平均的加权组合。本文把这个思路用于 DLinear，具体考察两个易解释的历史差分特征能否用很少的参数选出合适的尺度。AMS 是本项目的实验简称。')
p('先用长度 7、25 和 49 的三个奇数窗口平滑同一段历史。对第 i 个点，令半径 r 为窗口长度 k 减一后的一半，越界下标限制在 1 到 L 之间。')
eq('Mₖ(x)ᵢ = (1/k) Σⱼ x[clip(i + j, 1, L)] ,      j = −r, …, r')
p('Equal 取三条趋势的算术平均。它与固定窗口模型一样仍为仿射映射。如果 Equal 和 AMS 的效果相近，就不能把全部收益归于自适应选择。')
sub('3.2    基于差分幅度的门控')
p('对每个样本的每个通道，计算 1 步和 24 步的平均绝对差，并除以历史总体标准差加上微小常数。前者反映相邻波动，后者在小时数据上反映与前一天对应时刻的差异。常数用于处理近乎不变的通道。')
eq('f(d) = Σ |xᵢ − xᵢ₋d| / [(L − d)(σ(x) + 0.00001)] ,    i = d + 1, …, L')
eq('α = softmax(A [f(1), f(24)]ᵀ + c),       T = Σₖ αₖ Mₖ(x)')
p('A 为 3 × 2 矩阵，c 为三维偏置。两者均从零初始化，所以首次前向传播时权重各为 1/3。训练时梯度经由趋势和残差两条路径回传，最终仍按第 2 节的双分支公式输出。每段历史只产生一组权重，段内各时刻共用。')
sub('3.3    参数代价与可检验假设')
table([['模型','趋势构造','H = 96','H = 192'],['Linear / NLinear','无分解','32,352','64,704'],['DLinear','25 点','64,704','129,408'],['Equal','三窗口等权','64,704','129,408'],['AMS','差分门控','64,713','129,417']])
p('AMS 仅增加 9 个参数，但还要计算特征和加权平均。若它稳定优于 Equal 和单一短窗口，才有较强证据支持按样本选尺度。')
page('4    数据、训练协议与复现结果')
sub('4.1    按预测目标划分时间段')
p('ETTh1 和 ETTh2 分别记录两组变压器的六项负载指标和油温 OT [4]。使用前 14,400 行，按每月 30 天的惯例切成 12、4、4 个月。Weather [5] 是 10 分钟间隔的气象基准，按行数约 7∶1∶2 划分。每列只用训练段估计均值和总体标准差。')
table([['数据集','通道','训练行','验证行','测试行'],['ETTh1','7','8,640','2,880','2,880'],['ETTh2','7','8,640','2,880','2,880'],['Weather','21','36,887','5,270','10,539']])
p('每个预测区间必须完整落在所属分段，输入可以回看此前历史。电力测试段在两个预测长度下分别产生 2,785 和 2,689 个窗口。Weather 训练窗口每 12 步取一次，验证和测试逐步滑动。该补充实验不直接对标论文数值。')
sub('4.2    训练与评价')
p('采用 CPU 版 PyTorch 1.13.1，Adam 优化器，批量 32，训练时舍弃尾部不足一批的样本。最多训练 10 轮，每轮后将学习率减半，连续 3 轮验证 MSE 未改善即停止，恢复验证最优参数。主实验初始学习率统一为 0.005。电力重复种子为 2023、2024、2025，气象只用 2023。各模型用相同种子控制训练样本顺序。')
eq('MSE = Σ e² / N,       MAE = Σ |e| / N,       e = ŷ − y')
p('N 为全部测试窗口、通道与预测步的标量误差数。训练最小化 MSE，表中误差均在标准化尺度计算。下表对照原文表 2 的多变量结果 [1]，复现列采用作者脚本 [3] 中的学习率，ETTh1 为 0.005，ETTh2 为 0.05。')
rows=[['数据 / 步数','原文 MSE','本地 MSE','原文 MAE','本地 MAE','MSE 差值']]
for i,h,u,v in [(0,96,.375,.399),(0,192,.405,.416),(3,96,.289,.353),(3,192,.383,.418)]:
    b=val(i,h,'DLinear')
    rows.append(['E%d / %d'%(1 if i==0 else 2,h),fmt(u),fmt(b),fmt(v),fmt(val(i,h,'DLinear',1)),'%+.4f'%(b-u)])
table(rows)
cap('表 1　E1 与 E2 分别代表 ETTh1 和 ETTh2。本地值为三个种子的算术平均，差值为本地减原文。')
p('四组 MSE 的最大绝对差约为 0.0117。重写实现使用独立的批次随机数生成器，并保留验证与测试尾批。初始化、批次顺序和最优轮次都可能造成偏差，现有实验无法将差异归为单一原因。')

page('5    主实验与误差分析')
p('以下各组采用统一的初始学习率 0.005。W 代表 Weather，电力结果为三次平均，气象仅运行一次。两项指标均越低越好。')
names=['Linear','NLinear','DLinear','Equal','AMS']
for j in (0,1):
    table([['MSE' if not j else 'MAE']+names]+[[a+' / '+str(h)]+[fmt(val(i,h,m,j)) for m in names] for i,a in enumerate(['E1','E2','W']) for h in [96,192]])
    cap('表 2'+('a　均方误差。' if not j else 'b　平均绝对误差。'))
p('NLinear 在四个电力任务中取得三项最低 MSE。ETTh2 的 192 步预测中，AMS 相比 DLinear 从 0.3840 降至 0.3690，降幅约 3.9%，仍高于 NLinear 的 0.3432。ETTh1 的 96 步预测中，等权模型表现最好，自适应反而略增 MSE。')
p('Weather 两个任务上 AMS 的 MSE 均略低于 DLinear，但差值不足 0.0003，且 MAE 均高于 NLinear。24 步在该数据上只覆盖 4 小时，不能直接解释为日周期。')
chart()
cap('图 1　ETTh2 测试段首个 192 步窗口，种子 2023。横轴为预测步，纵轴为标准化油温。图中只展示一个通道，表中指标覆盖所有窗口与通道。')
page('6    消融实验与结论')
sub('6.1    平均降幅能否重复？')
table([['ETTh2 / 192','DLinear','AMS','差值','最优轮次 D / A']]+[[str(s),fmt(groups[1][192,'DLinear',s][0]),fmt(groups[1][192,'AMS',s][0]),'%+.5f'%(groups[1][192,'AMS',s][0]-groups[1][192,'DLinear',s][0]),e] for s,e in zip([2023,2024,2025],['2 / 6','5 / 5','2 / 2'])])
cap('表 3　学习率 0.005，差值为 AMS 减 DLinear 的测试 MSE。')
p('种子 2023 下，DLinear 在第 2 轮达到验证最优，AMS 则在第 6 轮。仅看另外两次，平均降幅缩小到 0.00024。可见 3.9% 的平均降幅主要由一次训练驱动，不能视为稳定收益。')
sub('6.2    门控是否只是选中了短窗口？')
rows=[['学习率','步数','25 点','7 点','AMS','7 点权重']]
for i,folder,lr in [(1,'short','0.005'),(3,'short_high','0.05')]:
    a=list(csv.DictReader(open(folder+'/ETTh2.csv')))
    assert len(a)==6 and len({(r['horizon'],r['seed']) for r in a})==6
    b=list(csv.DictReader(open(('results' if i==1 else 'sensitivity')+'/ETTh2.csv')))
    for h in [96,192]:
        short=np.mean([float(r['mse']) for r in a if int(r['horizon'])==h])
        w=np.mean([float(r['w7']) for r in b if r['model']=='AMS' and int(r['horizon'])==h])
        rows.append([lr,h,fmt(val(i,h,'DLinear')),fmt(short),fmt(val(i,h,'AMS')),'%.1f%%'%(100*w)])
table(rows)
cap('表 4　ETTh2 固定 7 点对照仅替换平滑窗口。权重按测试样本、通道和种子取均值。')
p('在 0.05 下，AMS 与固定 7 点的 MSE 差距均小于 0.0002。主实验 ETTh2 的 192 步任务中，DLinear 与 AMS 的平均运行时间约为 3.33 秒和 5.91 秒，含验证和测试，不含数据预处理。')
sub('7    结论')
p('多尺度门控在部分任务上降低了误差，但对学习率和种子敏感。实际选型时应先比较 NLinear 和固定短窗口，再判断额外计算是否值得。')
sub('参考文献与数据来源')
for s in ['[1] Zeng A, Chen M, Zhang L, Xu Q. Are Transformers Effective for Time Series Forecasting? AAAI, 2023. arXiv:2205.13504, Table 2.','[2] Zhou T et al. FEDformer: Frequency Enhanced Decomposed Transformer for Long-term Series Forecasting. ICML, 2022, 27268–27286.','[3] 作者实现与训练脚本　github.com/cure-lab/LTSF-Linear','[4] 电力数据　github.com/zhouhaoyi/ETDataset　　[5] 气象数据　huggingface.co/datasets/thuml/Time-Series-Library','工具说明　Codex 协助编程、运行实验和整理报告。附件提供模拟对话、项目技能和实验结果。']:cap(s)
d.save('../report.docx')
