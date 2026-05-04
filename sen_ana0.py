"""
=============================================================================
文件名称：sen_ana0.py
功能描述：基于 OAT (One-at-a-Time) 策略的单变量敏感性分析。
包含图表：
1. 防重叠极值龙卷风图 (run_full_oat_tornado)
2. 全参数多梯度折线图 (run_full_multi_step_oat)
3. 分级抗扰动对比图 (run_split_multi_step_oat)
=============================================================================
"""

import numpy as np
import matplotlib.pyplot as plt
# 导入基石核算模块
import calculate_function as cf

def get_dynamic_params(include_sea):
    """
    参数字典动态构建工厂：根据海运逻辑开关，自适应加载需要分析的参数。
    这保证了在不考虑海运时，海运距离参数会自动从所有图表中隐身。
    """
    base_params = {
        'R_diverted': 0.90,       # 废弃物转移率
        'EF_food_avoid': 2.7,     # 食品避免因子
        'EF_cosmetic': 4.0,       # 化妆品避免因子
        'EF_cleaner': 2.0,        # 清洁品避免因子
        'P_cosmetic': 0.478,      # 化妆品业务占比
        'D_local': 50             # 本地网点物流距离
    }

    # 用于图表展示的学术化中文标签
    param_names_zh = {
        'R_diverted': '废弃物转移率 (Rd)',
        'EF_food_avoid': '食品避免因子 (EFfa)',
        'EF_cosmetic': '化妆品避免因子 (EFh)',
        'EF_cleaner': '清洁品避免因子 (EFc)',
        'P_cosmetic': '高塑化妆品占比 (Ph)',
        'D_local': '本地收集距离 (Dlocal)'
    }

    if include_sea:
        base_params.update({'D_sea_eu': 18150, 'D_sea_sea': 2800})
        param_names_zh.update({
            'D_sea_eu': '欧洲远洋航距 (dEU)',
            'D_sea_sea': '东南亚海运航距 (dSEA)'
        })

    return base_params, param_names_zh

# ==================== 函数 1：龙卷风图 ====================
def run_full_oat_tornado(include_sea=True):
    """
    生成极值扰动龙卷风图 (Tornado Chart)
    逻辑：对每个参数施加 ±20% 的极限扰动，观察对净减排量的影响幅度，依极差排序。
    """
    base_params, param_names_zh = get_dynamic_params(include_sea)
    perturbation = 0.20

    base_result = cf.calculate_net_co2e(**base_params, include_sea=include_sea)["E_net"]

    sensitivity_data = []
    for param_key, base_val in base_params.items():
        test_params_low, test_params_high = base_params.copy(), base_params.copy()

        test_params_low[param_key] = base_val * (1 - perturbation)
        test_params_high[param_key] = base_val * (1 + perturbation)

        res_low = cf.calculate_net_co2e(**test_params_low, include_sea=include_sea)["E_net"]
        res_high = cf.calculate_net_co2e(**test_params_high, include_sea=include_sea)["E_net"]

        spread = abs(res_high - res_low)
        sensitivity_data.append({
            'name': param_names_zh[param_key],
            'low_val': min(res_low, res_high),
            'high_val': max(res_low, res_high),
            'spread': spread
        })

    sensitivity_data.sort(key=lambda x: x['spread'])

    plt.rcParams['font.sans-serif'] = ['SimHei']
    plt.rcParams['axes.unicode_minus'] = False
    fig, ax = plt.subplots(figsize=(12, 7))

    labels = [item['name'] for item in sensitivity_data]
    lows = [item['low_val'] for item in sensitivity_data]
    highs = [item['high_val'] for item in sensitivity_data]
    widths = [h - l for h, l in zip(highs, lows)]

    bars = ax.barh(labels, widths, left=lows, height=0.6, color='steelblue', edgecolor='black', alpha=0.85)
    ax.axvline(base_result, color='red', linestyle='--', linewidth=2, label=f'基准状态: {base_result:.0f}')

    # 动态边距算法
    global_min, global_max = min(lows), max(highs)
    x_range = global_max - global_min
    text_offset = x_range * 0.015

    for i, bar in enumerate(bars):
        ax.text(lows[i] - text_offset, bar.get_y() + bar.get_height() / 2,
                f'{lows[i]:.0f}', va='center', ha='right', fontsize=10, color='black')
        ax.text(highs[i] + text_offset, bar.get_y() + bar.get_height() / 2,
                f'{highs[i]:.0f}', va='center', ha='left', fontsize=10, color='black')

    ax.set_xlim(global_min - x_range * 0.12, global_max + x_range * 0.12)
    ax.set_title(f'模型参数极值敏感度排行 (扰动幅度 ±20%, 计入海运={include_sea})', fontsize=15, pad=20)
    ax.set_xlabel('系统总净减排量 (kg CO$_2$e)', fontsize=13)
    ax.legend(loc='lower right', fontsize=11)
    ax.grid(axis='x', linestyle='--', alpha=0.5)

    plt.tight_layout()
    plt.show()

# ==================== 函数 2：全参数折线图 ====================
def run_full_multi_step_oat(include_sea=True):
    """
    全参数多梯度折线图：展示所有参数在不同扰动比例下的线性/非线性影响。
    将所有参数放在一张图中直观对比斜率（敏感度）。
    """
    base_params, param_names_zh = get_dynamic_params(include_sea)
    perturbations = np.arange(-0.20, 0.21, 0.05)
    base_result = cf.calculate_net_co2e(**base_params, include_sea=include_sea)["E_net"]

    plt.rcParams['font.sans-serif'] = ['SimHei']
    plt.rcParams['axes.unicode_minus'] = False
    fig, ax = plt.subplots(figsize=(12, 7))

    # 扩展颜色和标记池以支持 8 个参数
    colors = ['#e63946', '#2a9d8f', '#f4a261', '#264653', '#8ab17d', '#8ecae6', '#fb8500', '#9c6644']
    markers = ['o', 's', '^', 'D', 'v', 'P', 'X', '*']

    for i, (param_key, base_val) in enumerate(base_params.items()):
        results_list = []
        for p in perturbations:
            test_params = base_params.copy()
            test_params[param_key] = base_val * (1 + p)
            res = cf.calculate_net_co2e(**test_params, include_sea=include_sea)["E_net"]
            results_list.append(res)

        ax.plot(perturbations * 100, results_list,
                color=colors[i], marker=markers[i],
                linewidth=2.5, markersize=7,
                label=param_names_zh[param_key])

    ax.axvline(0, color='gray', linestyle='--', alpha=0.7)
    ax.axhline(base_result, color='gray', linestyle='--', alpha=0.7)
    ax.set_title(f'全生命周期系统碳足迹 —— 全参数多梯度敏感性分析 (计入海运={include_sea})', fontsize=16, pad=20)
    ax.set_xlabel('参数偏离基准值的比例 (%)', fontsize=13)
    ax.set_ylabel('系统净碳减排量 (kg CO$_2$e)', fontsize=13)
    ax.set_xlim(-22, 22)

    # 图例放外侧防遮挡
    ax.legend(loc='center left', bbox_to_anchor=(1.02, 0.5), fontsize=11, borderaxespad=0.)
    ax.grid(True, linestyle=':', alpha=0.6)

    plt.tight_layout()
    plt.show()

# ==================== 函数 3：分级对比折线图 ====================
def run_split_multi_step_oat(include_sea=True):
    """
    分级多梯度敏感性折线图
    逻辑：为防止微观参数的波动被宏观参数巨大的量级淹没，
    采用 1x2 双子图布局，将高影响变量和低影响变量拆分展示 (Y轴刻度自适应)。
    """
    base_params, param_names_zh = get_dynamic_params(include_sea)

    # 结合真实业务量级，硬编码划分为高阶与低阶特征组
    high_impact_keys = ['R_diverted', 'EF_food_avoid', 'EF_cosmetic', 'P_cosmetic']
    low_impact_keys = ['EF_cleaner', 'D_local']
    if include_sea:
        low_impact_keys.extend(['D_sea_eu', 'D_sea_sea'])

    perturbations = np.arange(-0.20, 0.21, 0.05)
    base_result = cf.calculate_net_co2e(**base_params, include_sea=include_sea)["E_net"]

    plt.rcParams['font.sans-serif'] = ['SimHei']
    plt.rcParams['axes.unicode_minus'] = False
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(15, 6))

    colors_high = ['#e63946', '#2a9d8f', '#f4a261', '#fb8500']
    colors_low = ['#264653', '#8ab17d', '#8ecae6', '#9c6644']
    markers_high = ['o', 's', '^', 'X']
    markers_low = ['D', 'v', 'P', '*']

    # 绘制左侧主图
    for i, key in enumerate(high_impact_keys):
        results = [cf.calculate_net_co2e(**{**base_params, key: base_params[key] * (1 + p)}, include_sea=include_sea)["E_net"] for p in perturbations]
        ax1.plot(perturbations * 100, results, color=colors_high[i], marker=markers_high[i],
                 linewidth=2.5, markersize=7, label=param_names_zh[key])

    # 绘制右侧副图
    for i, key in enumerate(low_impact_keys):
        results = [cf.calculate_net_co2e(**{**base_params, key: base_params[key] * (1 + p)}, include_sea=include_sea)["E_net"] for p in perturbations]
        ax2.plot(perturbations * 100, results, color=colors_low[i], marker=markers_low[i],
                 linewidth=2.5, markersize=7, label=param_names_zh[key])

    for ax, title in zip([ax1, ax2], ['宏观主导变量敏捷度分析', '微观抗扰动变量敏捷度分析 (Y轴局部放大)']):
        ax.axvline(0, color='gray', linestyle='--', alpha=0.7)
        ax.axhline(base_result, color='gray', linestyle='--', alpha=0.7)
        ax.set_title(title, fontsize=14, pad=15)
        ax.set_xlabel('参数偏离基准值的比例 (%)', fontsize=12)
        ax.set_xlim(-22, 22)
        ax.grid(True, linestyle=':', alpha=0.6)
        ax.legend(loc='upper left', fontsize=10)

    ax1.set_ylabel('系统净碳减排量 (kg CO$_2$e)', fontsize=12)
    plt.suptitle(f'全生命周期碳足迹 —— 分级多梯度连续敏感性分析 (计入海运={include_sea})', fontsize=18, y=1.05)

    plt.tight_layout()
    plt.show()

# ==============================================================================
# 调试与执行中枢
# ==============================================================================
if __name__ == "__main__":
    print("【图表渲染】正在初始化敏感度分析模块...")

    # [参数调节]: 修改为 False 即可全局剔除海运里程的影响
    USE_SEA = False
    print(f"当前渲染环境参数：海运距离动态挂载 = {USE_SEA}")

    # 依次执行三个渲染任务
    print("1/3 渲染防重叠极值龙卷风图...")
    run_full_oat_tornado(USE_SEA)

    print("2/3 渲染全参数多梯度折线图...")
    run_full_multi_step_oat(USE_SEA)

    print("3/3 渲染分级抗扰动对比图...")
    run_split_multi_step_oat(USE_SEA)

    print("渲染完毕！")