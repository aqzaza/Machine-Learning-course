"""Build expanded report from the student's revised Word base and measured results."""
from figures_ext import *
from docx import Document
from docx.shared import Pt,Cm,RGBColor
from docx.oxml import OxmlElement as E
from docx.oxml.ns import qn
import re
from copy import deepcopy
import zipfile
from check import groups
charts()
d=Document('base.docx')
P=d.paragraphs
assert len(P)==66 and P[58].text.startswith('7')
def run(p,s,size=12,b=False):
    r=p.add_run(s);r.bold=b;r.font.name='Times New Roman';r.font.size=Pt(size);r.font.color.rgb=RGBColor(0,0,0)
    r._r.rPr.rFonts.set(qn('w:eastAsia'),'黑体' if b else '宋体')
    return r
def par(s,kind='body',p=None):
    if p is None:p=anchor.insert_paragraph_before()
    p.clear()
    p.style={'chapter':'Heading 1','sub':'Heading 2'}.get(kind,'Normal')
    f=p.paragraph_format
    p.alignment={'chapter':1,'sub':0,'cap':1,'body':3,'ref':0,'eng':3}[kind]
    f.first_line_indent=Pt(24 if kind=='body' else 0)
    f.space_before=Pt(4 if kind=='sub' else 0)
    f.space_after=Pt(12 if kind=='chapter' else 5)
    f.line_spacing=Pt(dict(chapter=28,sub=23,cap=15,body=20,ref=18,eng=17)[kind])
    f.page_break_before=kind=='chapter'
    for part in re.split(r'(\[\d+\])',s):
        if not part:continue
        r=run(p,part,dict(chapter=16,sub=13,cap=10,body=12,ref=11,eng=11)[kind],kind in ('chapter','sub'))
        if kind=='body' and part.startswith('['):r.font.superscript=True
    return p
def sub(s):par(s,'sub')
def chapter(s):par(s,'chapter')
def pic(name,cap):
    p=anchor.insert_paragraph_before()
    p.alignment=1;p.paragraph_format.space_after=Pt(0);p.paragraph_format.line_spacing=1.0
    p.add_run().add_picture(str(root/name),width=Cm(16.15))
    par(cap,'cap')
def table(header,rows,cap):
    t=d.add_table(rows=0,cols=len(header))
    anchor._p.addprevious(t._tbl)
    for i,row in enumerate([header]+rows):
        assert len(row)==len(header)
        for cell,v in zip(t.add_row().cells,row):
            sh=E('w:shd');sh.set(qn('w:fill'),'E2E2E2' if not i else ('F2F2F2' if i%2==0 else 'FFFFFF'))
            cell._tc.get_or_add_tcPr().append(sh)
            p=cell.paragraphs[0];p.alignment=1
            f=p.paragraph_format;f.line_spacing=Pt(18);f.space_after=Pt(0);f.space_before=Pt(0)
            run(p,str(v),10,not i)
    par(cap,'cap')
def math(*items):
    p=anchor.insert_paragraph_before()
    p.alignment=1;p.paragraph_format.space_after=Pt(6)
    p._p.append(node('oMathPara',node('oMath',*items)))
def node(tag,*items):
    n=E('m:'+tag)
    for v in items:
        if isinstance(v,str):
            r=E('m:r');z=E('m:t');z.set(qn('xml:space'),'preserve');z.text=v;r.append(z);n.append(r)
        else:n.append(v)
    return n
def idx(s,t):return node('sSub',node('e',s),node('sub',t))
def fmt(a):return '%.4f'%a
def tag(k):return k[0].replace('ETTh','E')+' / '+str(k[1])
def remove(p):p._p.getparent().remove(p._p)
for i in [6,10,15]:remove(P[i])
for i in [7,11,16,20,33,43,51,58,60]:
    par({51:'6　窗口长度与学习率消融',58:'12　结论与局限'}.get(i,P[i].text),'chapter',P[i])
par('在多步负载和油温预测中，固定平滑窗口可能掩盖短期波动。本文复现 DLinear，利用历史序列的两种差分幅度，为 7、25 和 49 点移动平均分配权重。以两套电力数据为主、气象数据为补充，实验分别考察预测长度、随机初始化、门控变化和末值中心化的作用。ETTh2 的 192 步预测中，初始三次训练显示自适应模型的平均均方误差降低 3.89%，扩展到十次后降幅缩小到 1.04%。在四项长预测任务中，将门控冻结为验证集的通道均值均未增加平均误差。这表明，模型偏好某个尺度与模型需要逐窗口切换尺度是两个不同的问题。',p=P[8])
anchor=P[11]
sub('Abstract')
par('We reproduce DLinear and test whether a lightweight gate can improve multi-step forecasting by adapting the smoothing window. The gate combines three moving averages using two normalized differences computed from the observed history. On ETTh2 at a horizon of 192 hours, the mean reduction in squared error falls from 3.89% across three seeds to 1.04% across ten. At horizons of 336 and 720 hours, replacing the input-dependent weights with channel-specific averages estimated on validation windows slightly reduces mean squared error in all four tasks. These results motivate a separate test of level adjustment and suggest that a preference for short windows alone provides limited evidence for dynamic gating.','eng')
sub('研究设计')
table(['对照目的','比较对象','判据'],[['复核稳定性','相同种子成对训练','均值与中位数'],['检查动态性','原门控与冻结门控','固定参数后的误差'],['检查基线水平','末值中心化前后','同结构的误差变化']],'全文以标准化尺度上的测试误差为主，模型选择仅使用验证段。')
anchor=P[16]
par('在时刻 t 已观测到 C 个变量各 L 个连续采样值，目标是一次预测随后 H 个采样点。令每个通道的历史为列向量 x，预测为 ŷ。所有通道共享参数，不交换通道信息。电力实验以 336 小时为输入，预测未来 96、192、336 或 720 小时，即 4、8、14 或 30 天。',p=P[13])
sub('1.1　为什么要区分预测长度')
par('预测未来四天，输入中可以找到多段长度相同的近期轨迹。预测未来三十天时，输出已经长于全部可见历史。模型即使能识别每天的峰谷，也必须决定当前负载水平应当保留多久。如果均值随时间变化，短期有效的平滑尺度未必能处理长期偏移。')
par('以 ETTh1 为例，第一条测试预测从 2017 年 10 月 24 日零时开始。模型看到前十四天的记录，预测一整个月时无法提前利用月底的实际油温。向前滑动一小时后，刚观测到的油温可以进入新的输入窗口，但不能回填前一次预测。')
sub('1.2　相关工作与本文范围')
par('Autoformer 将序列分解嵌入网络层，通过逐级分解提取可预测结构[6]。FEDformer 使用多尺度平均来缓解固定窗口的限制[2]。两者启发了一个更小的实验问题：去掉复杂的特征提取网络，只调整平滑窗口，究竟能保留多少效果？')
par('另一个方向是减轻训练和测试分布变化的影响。RevIN 对样本做可逆归一化[7]。本文只比较减去末值再加回末值的简单操作，不估计每个窗口的缩放系数。这样可以单独考察位置变化，避免把归一化的所有作用都归给窗口选择。')
sub('1.3　判断改进是否成立')
par('以下采用三个层次的对照。先比较原模型与改进模型，再检查固定短窗口和等权融合，最后保持已训练的预测层不变，冻结门控输出。若冻结后仍能保持精度，平均权重偏向短窗口就不足以说明动态选择本身有用。')
anchor=P[20]
sub('2.1　固定分解是否增加表达能力')
par('把趋势与残差公式代回双分支输出并合并同类项，得到等效权重矩阵与偏置。这里 I 为单位矩阵，移动平均矩阵的首尾行包含端点复制产生的重复系数。')
math(idx('W','eff'),' = ',idx('W','r'),'(I − ',idx('M','25'),') + ',idx('W','t'),idx('M','25'),',      ',idx('b','eff'),' = ',idx('b','r'),' + ',idx('b','t'))
par('令两条分支使用相同的权重矩阵，趋势与残差相加即可还原任意单层线性映射。反过来，上式说明任意一组固定分解参数也可以合并为单层仿射映射。二者预测函数的集合相同，但训练时梯度经过不同的分支，因此有限轮次中的结果可以不同。')
sub('2.2　平滑与边界处理')
pic('decompose.png','图 A　ETTh1 训练段前 336 小时油温及两种平滑结果。纵轴为原始油温读数。')
par('中心平均在历史窗口内部可以使用左右两侧的观测。到了最后一个输入时刻，49 点平均有 24 个位置需要复制末值，连同末值本身共占 25 个位置。因此，较长窗口也可能对末值很敏感。把完整时间序列先平滑再切窗则会让边界处读到未来记录。本文先切窗，再在每个窗口内独立填充。')
par('这一边界效应也解释了为何要另做末值中心化实验。平滑改变局部形状，而减去末值改变整段输入的参考水平，两种处理可以同时存在。')
anchor=P[58]
sub('6.3　从训练差异到机制检验')
par('表 4 中的模型分别接受训练。即便两个模型测试误差接近，也可能是两个预测层分别适应了不同趋势。为隔离这一因素，后文直接保存同一模型的双分支参数，只在预测时替换其权重。同时把原先波动最大的任务扩展到十个种子，不根据结果筛选重复次数。')
chapter('7　预测跨度扩展至两周和一个月')
par('扩展实验保持 336 步输入不变。每个训练模型使用相同的三个种子和 0.005 初始学习率。Daily 将最近 24 小时按原顺序重复至预测结束，属于季节朴素预测[8]，无需训练。Short 仅用 7 点平滑。E1 和 E2 依次代表 ETTh1、ETTh2。')
for q,letter in [('mse','a'),('mae','b')]:
    table([q.upper()]+names,[[tag(k)]+[fmt(mean(k,m,q)) for m in names] for k in keys],'表 5'+letter+'　长预测测试'+('均方误差。' if letter=='a' else '平均绝对误差。')+'训练模型列为三次均值。')
sub('7.1　与原论文的数值对照')
table(['任务','论文 MSE','实测 MSE','论文 MAE','实测 MAE'],[[tag(k),fmt(u),fmt(mean(k,'DLinear')),fmt(v),fmt(mean(k,'DLinear','mae'))] for k,(u,v) in zip(keys,[(.439,.443),(.472,.490),(.448,.465),(.605,.551)])],'表 6　原文表 2 的 DLinear 与统一学习率实验。ETTh2 的学习率不同于作者脚本。')
par('四项任务均由 NLinear 取得表 5 中最低的 MSE。ETTh2 的 720 步预测尤其值得注意，重复最后一天得到 0.5255，反而优于 DLinear 的 0.6471。仅与原始分解模型对比，会忽略这种更简单的选择。')
sub('7.2　窗口缩短能解释多少变化')
par('在 E1 的两项任务中，固定 7 点都略优于 AMS，三次配对方向一致。E2 的 720 步结果相反，AMS 优于 7 点却落后于原始 25 点。窗口选择的排序随数据和预测跨度变化。以平均误差判断，AMS 在四项任务中三次优于 DLinear，却只有一次优于 Short。')
chapter('8　十次重复中的平均收益与波动')
par('第 6 章中，ETTh2 的 192 步任务出现了最大的初始平均降幅。为检查它是否可以重复，固定数据、学习率和早停规则，追加 2026 至 2032 七个随机种子。编号只用于控制初始化和批次顺序，与观测年份无关。以相同编号配对，负差值表示 AMS 误差更低。')
z=repeat_data()
delta=z[:,1]-z[:,0]
table(['种子','DLinear','AMS','MSE 差值','最优轮 D / A'],[[i+2023,fmt(a),fmt(b),'%+.5f'%(b-a),'%d / %d'%(e,f)] for i,(a,b,e,f,_,_) in enumerate(z)],'表 7　ETTh2 的 192 步预测。前 3 行为原实验，后 7 行为补充实验。')
table(['重复范围','均值差','差值中位数','样本标准差','AMS 占优'],[[s,'%+.5f'%v.mean(),'%+.5f'%np.median(v),'%.5f'%v.std(ddof=1),'%d / %d'%((v<0).sum(),len(v))] for s,v in [('原 3 次',delta[:3]),('追加 7 次',delta[3:]),('全部 10 次',delta)]],'表 8　逐种子差值的描述统计，标准差按样本数减一计算。')
sub('8.1　多数次占优，为什么平均误差会更高')
par('追加七次中五次改善，但种子 2031 的误差增加约 0.0380，超过 2030 的改善幅度 0.0258。其余几次差距很小，合并后 AMS 在追加组的平均 MSE 反而高约 0.00070。只给出胜率会忽略偶尔出现的大幅退步。')
sub('8.2　如何理解十次结果')
par('十次平均 MSE 从 0.38437 降至 0.38037。只作敏感性检查时，如果去掉最早的种子 2023，剩余九次的平均差值变为正 0.00049。主结果仍保留全部十次。不同种子共享同一批测试日期，重复训练只能反映优化过程的变化，无法代替换时间段或换设备验证。')
chapter('9　动态门控与冻结门控')
sub('9.1　分离窗口偏好和样本适应性')
par('训练结束后，模型可能对绝大多数样本都偏好 7 点平均。若只报告平均权重，就无法判断这种偏好是否会随时间显著变化。为此，对每个训练完成的 AMS 模型，用验证集的全部输入窗口计算每个通道在三个尺度上的平均权重。进入测试时只使用这组常数，保留原有趋势层、残差层和偏置，不重新训练。')
math(idx('β','c,k'),' = ',idx('mean','i ∈ V'),' (',idx('α','i,c,k'),'),     ',idx('T','i,c'),' = ',idx('∑','k'),' ',idx('β','c,k'),' ',idx('M','k'),'(',idx('x','i,c'),')')
par('其中 V 为验证窗口集合，c 为通道编号，k 为窗口长度。冻结保留不同变量之间的差别，移除了同一变量随输入变化的权重。验证段输入先于测试段，构造常数时不使用测试标签。')
table(['任务','7 点','25 点','49 点','通道内波动'],[[tag(k)]+['%.4f'%mean(k,'AMS',q) for q in ('w7','w25','w49','within7')] for k in keys],'表 9　前三列为测试平均权重。末列先按通道计算 7 点权重在窗口间的标准差，再对通道和种子取平均。')
sub('9.2　冻结后损失了多少精度')
table(['任务','动态 MSE','冻结 MSE','冻结减动态'],[[tag(k),'%.6f'%mean(k,'AMS'),'%.6f'%mean(k,'AMS','fixed_mse'),'%+.6f'%(mean(k,'AMS','fixed_mse')-mean(k,'AMS'))] for k in keys],'表 10　同一组已训练参数下，仅替换门控输出，三次运行取均值。')
par('四组实验中，7 点权重约为 0.75，通道内波动仅为 0.013 至 0.031。冻结后四组平均误差都略有下降，最大变化出现在 ETTh1 的 336 步任务，约为 0.00156。这个结果与偏好短窗口相符，却没有显示逐样本调节的必要性。')
par('冻结门控仍利用了动态训练得到的预测层，不能据此推断从头用固定权重训练也会得到相同结果。第 7 章的 Short 与 Equal 提供了另外两种从头训练的对照。')
chapter('10　预测误差如何随时间变化')
sub('10.1　首日和末日的误差')
par('对一个长度为 720 小时的预测任务，单个总体 MSE 会把第 1 天和第 30 天混合。这里在同一批预测起点上，分别取输出向量的前 24 个位置和末 24 个位置，跨窗口和七个变量求平均，再对三个种子平均。模型一次生成全部预测，不把前一天的预测值重新输入。')
table(['任务','D 首日','D 末日','AMS 首日','AMS 末日','N 末日'],[[tag(k)]+[fmt(mean(k,m,q)) for m,q in [('DLinear','first24'),('DLinear','last24'),('AMS','first24'),('AMS','last24'),('NLinear','last24')]] for k in keys],'表 11　分段均方误差。D 表示 DLinear，N 表示 NLinear。')
sub('10.2　同一模型在不同预测日的表现')
pic('day.png','图 2　ETTh2 的 720 步预测。纵轴为按天汇总的 MSE，选用预先保留的种子 2023。')
par('ETTh2 的 720 步任务中，DLinear 和 AMS 首日均约为 0.16，末日则分别达到 1.2789 与 1.2831。NLinear 末日为 0.6343，约为二者的一半。此时换平滑窗口只带来很小变化，保留最近一次观测的水平反而值得进一步检验。')
par('不同跨度下可用的测试起点数量并不相等。按 2,880 小时测试段计算，336 步有 2,545 个起点，720 步有 2,161 个起点。因而表中首末日的比较在同一行内最直接。跨行比较还混合了预测日期、训练目标和模型参数的改变。')
chapter('11　不同变量的误差是否同步变化')
par('总 MSE 对七个标准化变量等权平均。这个选择便于比较模型，却可能掩盖具体变量的差异。下面同时检查油温 OT 和负载通道 HUFL，二者使用相同的训练窗口、预测层和时间切分。原始单位不同，表中误差不能直接解读为摄氏度或实际负载。')
table(['任务','D / OT','AMS / OT','N / OT','D / HUFL','N / HUFL'],[[tag(k)]+[fmt(mean(k,m,q)) for m,q in [('DLinear','OT'),('AMS','OT'),('NLinear','OT'),('DLinear','HUFL'),('NLinear','HUFL')]] for k in keys],'表 12　两个代表通道的三次平均 MSE，缩写同表 11。')
sub('11.1　总分最优并不保证每个通道最优')
par('ETTh2 的 720 步预测中，NLinear 把油温误差从 DLinear 的 0.4395 降到 0.2134，HUFL 却从 0.5685 上升到 0.7044。如果任务只关心某一项负载，依据多变量总分选模型就可能做出不同的决定。')
pic('channels.png','图 3　种子 2023 的逐通道 MSE 差值，计算方式为 AMS 减 DLinear。')
sub('11.2　如何读取单次运行的图')
par('图 3 的第二行中，七个变量在该次运行中都获得改善，但第 7 章所示的平均改善远小于部分通道的单次变化。图中固定使用首个种子，展示变量间差异。最终排序仍以重复实验为准。')
par('在具体应用中，可以先确定需要预测的变量和时间范围，再预先规定评价权重。若事后挑选改善最大的单个通道，就会高估模型对整体任务的帮助。')
chapter('12　末值中心化的配对实验')
sub('12.1　对两种分解模型施加相同处理')
par('长跨度下 NLinear 持续领先，可能与它显式保留末值有关。为检查这个解释，对 DLinear 和 AMS 都先减去历史最后一个观测值，预测后再把它加回。两种变体均从头训练，保持学习率、批次顺序、随机种子和早停规则不变。下式中 F 表示原预测器，两个全一向量的长度分别对应输入与输出。')
math('z = x − ',idx('x','L'),idx('1','L'),',          ŷ = F(z) + ',idx('x','L'),idx('1','H'))
par('给历史中的每个点加上同一个常数，中心化结果保持不变，输出整体平移同样的量。端点复制的移动平均对常数保持不变，因此趋势也只需减去末值，残差不会改变。差分和标准差对平移同样不变，门控输入可以复用。')
C={}
for ds in ['ETTh1','ETTh2']:
    rr=read('center/'+ds+'.csv')
    assert len(rr)==12
    for r in rr:C[ds,int(r['h']),r['model'],int(r['seed'])]=r
def cen(k,m,q='mse'):return np.mean([float(C[k+(m,s)][q]) for s in (2023,2024,2025)])
table(['任务','D','中心化 D','AMS','中心化 AMS','NLinear'],[[tag(k)]+[fmt(v) for v in (mean(k,'DLinear'),cen(k,'DLinear'),mean(k,'AMS'),cen(k,'AMS'),mean(k,'NLinear'))] for k in keys],'表 13　中心化前后的平均 MSE。每项中心化结果来自三次独立训练。')
table(['任务','中心化 D','中心化 AMS','NLinear','门控差值'],[[tag(k),fmt(cen(k,'DLinear','mae')),fmt(cen(k,'AMS','mae')),fmt(mean(k,'NLinear','mae')),'%+.6f'%(cen(k,'AMS','mae')-cen(k,'DLinear','mae'))] for k in keys],'表 14　中心化后的平均 MAE。门控差值为中心化 AMS 减中心化 DLinear。')
sub('12.2　同一尺度下比较改动幅度')
k=keys[-1]
par('在 ETTh2 的 720 步任务上，DLinear 加入中心化后，MSE 从 %.4f 降至 %.4f，下降约 %.1f%%。在相同中心化条件下再改为 AMS，误差为 %.4f。相比窗口切换，改变预测的参考水平对这一组任务影响更大。'%(mean(k,'DLinear'),cen(k,'DLinear'),100*(1-cen(k,'DLinear')/mean(k,'DLinear')),cen(k,'AMS')))
par('中心化实验是在观察到 NLinear 的优势后追加的，属于探索性分析。所有比较共用原测试段，还需要在未参与方案选择的新时间段复核。')
par('13　结论与局限','chapter',P[58])
par('本文从固定移动平均的局限出发，将两种历史差分特征映射为三个窗口的权重。参数增加量仅为 9，但预测改进并不稳定。最初三次重复中表现最好的 ETTh2 192 步任务，扩展至十次后，平均降幅由 3.89% 收窄到 1.04%。这表明单看平均排名不足以说明模型在下一次训练中仍会获益。',p=P[59])
anchor=P[60]
sub('13.1　哪些结果能支持算法选择')
par('第一，模型确实偏好短窗口。在四组长预测中，7 点平均占约四分之三的权重。不过，冻结验证集上的逐通道平均权重后，四组平均 MSE 都略有下降。当前证据支持保留短尺度信息，对动态切换窗口的额外价值则缺少支持。')
par('第二，在本次长预测设置中，末值中心化对结果的影响大于更换平滑窗口。若目标是多变量总体精度，可以优先验证 NLinear 和中心化后的固定分解模型。若目标是具体通道，还应单独查看该通道的验证误差。')
sub('13.2　研究边界')
par('实验仅覆盖两套小时级变压器数据和一套抽样训练的气象数据。Weather 中的滞后 24 步只有四小时，与电力数据的物理意义不同。不同时间间隔下直接复用窗口长度，不能检验相同物理周期是否具有迁移性。')
par('多次训练共享同一时间切分，窗口之间又大量重叠。本文没有把每个滑窗当成独立重复，也没有依据小幅分差作显著性判断。总运行时间还会受到并行任务和早停轮数影响，因此第 6 章的秒数仅描述当次环境。')
sub('13.3　可进一步验证的问题')
par('后续可以把“选窗口”和“选参考水平”分开，在多个滚动时间起点上只用过去数据拟合，再评估下一段[8]。对包含突发尖峰的历史，还可以预先指定最近一天中位数作为参考，与末值方案成对比较，检查一次异常观测是否会影响整段预测。')
anchor=d.add_paragraph()
for s in ['[6] Wu H, Xu J, Wang J, Long M. Autoformer: Decomposition Transformers with Auto-Correlation for Long-Term Series Forecasting. NeurIPS, 2021.','[7] Kim T, Kim J, Tae Y, et al. Reversible Instance Normalization for Accurate Time-Series Forecasting against Distribution Shift. ICLR, 2022.','[8] Hyndman R J, Athanasopoulos G. Forecasting: Principles and Practice. 3rd ed. Melbourne: OTexts, 2021. Sections 5.2 and 5.10. https://otexts.com/fpp3/']:par(s,'ref')
sub('实验结果索引')
table(['结果目录','实验内容','训练次数'],[['results','原有主实验','70'],['sensitivity','学习率对照','30'],['short / short_high','固定短窗口','12'],['extended','长预测对照','60'],['repeat','新增七对重复','14'],['center','末值中心化','24']],'合计 210 次训练。四个 Daily 结果为直接计算，冻结门控复用已有模型，均未重复计数。')
par('实验脚本与原始记录随报告提供。表 5 至表 14 可通过 extended.py、analysis_ext.py 与 expand.py 中的分组规则复算。图 2 和图 3 采用种子 2023 的预测摘要，其他种子的结果保存在逐次指标表中。')
remove(anchor)
for p in d.paragraphs:
    if p.text.startswith('图 ') or '图 3' in p.text or '图 2' in p.text:
        for r in p.runs:
            if '图 ' in r.text:r.text=re.sub(r'图 ([A123])',lambda m:'图 '+str('A123'.index(m[1])+1),r.text)
par('图 2　ETTh2 测试段首个 192 步窗口，种子 2023。横轴为预测步，纵轴为标准化油温。','cap',P[50])
dst=Path('../数据科学4班+杨文涛+《机器学习》期末报告_扩充版.docx')
d.save(dst)
xml=zipfile.ZipFile(dst).read('word/document.xml')
print('equations',xml.count(b'<m:oMath>'),'tables',len(d.tables),'chars',sum(len(p.text) for p in d.paragraphs))
