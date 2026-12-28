"""优化调度数学模型。

variables    决策变量
constraints  约束条件
objective    目标函数
formulation  把前三者组装成日前模型、日内滚动窗口模型
baseline     需求响应基线
replay       事后回放：用实际运行数据结算费用、补偿和碳排放

建模函数接收一个空模型 m（Gurobi 的 Model），由 integration/solver 负责创建和求解。
"""
