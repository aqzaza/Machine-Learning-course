# DLinear 课程项目

数据已附，解压后进入本目录。训练使用 Python 3.7、PyTorch 1.13.1 CPU、NumPy 1.21.6。推荐在单独环境安装 torch numpy。报告生成另需 python-docx、Pillow、NumPy 和 Windows 微软雅黑字体。复跑将覆盖同名结果，建议在副本执行。

```
python run.py ETTh1 ETTh2 weather
python run.py ETTh2 --official
python run.py ETTh2 --short
python run.py ETTh2 --short --official
python check.py
python report.py
```

results 为统一学习率 0.005 的 70 次训练，sensitivity 为 ETTh2 学习率 0.05 的 30 次训练。short 和 short_high 各含 6 次固定 7 点窗口实验。check.py 核验主实验和学习率实验，report.py 另核对短窗口组合并生成上级目录的 report.docx。NPZ 保存种子 2023 首窗末通道曲线及逐窗均方误差。seconds 从模型初始化计至测试结束，包含验证，不含预处理。epoch 为验证最优轮次。AMS 对应报告中的自适应模型。

- 论文 https://arxiv.org/abs/2205.13504
- 参考实现 https://github.com/cure-lab/LTSF-Linear
- 多尺度相关工作 https://proceedings.mlr.press/v162/zhou22g.html
- 电力 https://github.com/zhouhaoyi/ETDataset/tree/main/ETT-small
- 气象 https://huggingface.co/datasets/thuml/Time-Series-Library/tree/main/weather

代码为本项目重写。数据仅用于课程复现实验，来源与权利归原提供者。
