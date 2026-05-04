'''必看：该文件是对每个参数单独进行敏感性分析，除了题目给的参数，我还加了高塑化妆品占比 (Ph)'''

import numpy as np
import matplotlib.pyplot as plt
import calculate_function as cf

# ==========================================
# 完整 7 参数 OAT 敏感性分析与防重叠龙卷风图
# ==========================================

def run_full_oat_tornado():
    # 1. 完整写入 7 个核心参数
    base_params = {
        'R_diverted': 0.90,
        'EF_food_avoid': 2.7,
        'EF_cosmetic': 4.0,
        'EF_cleaner': 2.0,
        'D_sea_eu': 18150,
        'D_sea_sea': 2800,
        'P_cosmetic': 0.478
    }

    param_names_zh = {
        'R_diverted': '废弃物转移率 (Rd)',
        'EF_food_avoid': '食品避免排放因子 (EFfa)',
        'EF_cosmetic': '化妆品避免因子 (EFh)',
        'EF_cleaner': '清洁品避免因子 (EFc)',
        'D_sea_eu': '欧洲远洋进口距离 (dEU)',
        'D_sea_sea': '东南亚海运距离 (dSEA)',
        'P_cosmetic': '高塑化妆品占比 (Ph)'
    }

    perturbation = 0.20
    base_result = cf.calculate_net_co2e(**base_params)["E_net"]

    # 2. 遍历计算 7 个参数的波动极值
    sensitivity_data = []
    for param_key, base_val in base_params.items():
        test_params_low = base_params.copy()
        test_params_high = base_params.copy()

        test_params_low[param_key] = base_val * (1 - perturbation)
        test_params_high[param_key] = base_val * (1 + perturbation)

        res_low = cf.calculate_net_co2e(**test_params_low)["E_net"]
        res_high = cf.calculate_net_co2e(**test_params_high)["E_net"]

        spread = abs(res_high - res_low)
        sensitivity_data.append({
            'name': param_names_zh[param_key],
            'low_val': min(res_low, res_high),
            'high_val': max(res_low, res_high),
            'spread': spread
        })

    # 3. 按照波动幅度从小到大排序
    sensitivity_data.sort(key=lambda x: x['spread'])

    labels = [item['name'] for item in sensitivity_data]
    lows = [item['low_val'] for item in sensitivity_data]
    highs = [item['high_val'] for item in sensitivity_data]

    # ==========================================
    # 画图：引入动态边距，彻底解决文字重叠
    # ==========================================
    plt.rcParams['font.sans-serif'] = ['SimHei']
    plt.rcParams['axes.unicode_minus'] = False

    # 稍微拉宽画布，给左右两侧留出更多空间
    fig, ax = plt.subplots(figsize=(12, 7))

    lefts = lows
    widths = [h - l for h, l in zip(highs, lows)]

    # 画柱状图
    bars = ax.barh(labels, widths, left=lefts, height=0.6, color='steelblue', edgecolor='black', alpha=0.85)
    ax.axvline(base_result, color='red', linestyle='--', linewidth=2, label=f'基准值: {base_result:.0f}')

    # 【核心修复】：动态计算文字偏移量，而不是写死固定数值
    global_min = min(lows)
    global_max = max(highs)
    x_range = global_max - global_min
    text_offset = x_range * 0.015  # 偏移量设定为总宽度的 1.5%

    # 贴数据标签
    for i, bar in enumerate(bars):
        # 左侧数字向左移，右侧数字向右移
        ax.text(lows[i] - text_offset, bar.get_y() + bar.get_height() / 2,
                f'{lows[i]:.0f}', va='center', ha='right', fontsize=10, color='black')
        ax.text(highs[i] + text_offset, bar.get_y() + bar.get_height() / 2,
                f'{highs[i]:.0f}', va='center', ha='left', fontsize=10, color='black')

    # 【核心修复】：强制扩展 X 轴的显示范围，左右各多留出 12% 的空白区域给文字
    ax.set_xlim(global_min - x_range * 0.12, global_max + x_range * 0.12)

    ax.set_title('全参数净碳减排量 OAT 敏感性分析 (参数扰动幅度 ±20%)', fontsize=15, pad=20)
    ax.set_xlabel('总净减排量 (kg CO$_2$e)', fontsize=13)
    ax.legend(loc='lower right', fontsize=11)
    ax.grid(axis='x', linestyle='--', alpha=0.5)

    # 优化排版布局
    plt.tight_layout()
    plt.show()

def run_full_multi_step_oat():
    # 1. 设定全量基准参数 (7个核心参数全部纳入)
    base_params = {
        'R_diverted': 0.90,
        'EF_food_avoid': 2.7,
        'EF_cosmetic': 4.0,
        'EF_cleaner': 2.0,
        'D_sea_eu': 18150,
        'D_sea_sea': 2800,
        'P_cosmetic': 0.478
    }

    # 对应的中文标签
    param_names_zh = {
        'R_diverted': '废弃物转移率 (Rd)',
        'EF_food_avoid': '食品避免因子 (EFfa)',
        'EF_cosmetic': '化妆品避免因子 (EFh)',
        'EF_cleaner': '清洁品避免因子 (EFc)',
        'D_sea_eu': '欧洲海运距离 (dEU)',
        'D_sea_sea': '东南亚海运距离 (dSEA)',
        'P_cosmetic': '高塑化妆品占比 (Ph)'
    }

    # 2. 设定多梯度扰动数组：[-20%, -15%, -10%, -5%, 0%, 5%, 10%, 15%, 20%]
    perturbations = np.arange(-0.20, 0.21, 0.05)

    # 获取基准结果
    base_result = cf.calculate_net_co2e(**base_params)["E_net"]

    # 3. 准备画图
    plt.rcParams['font.sans-serif'] = ['SimHei']
    plt.rcParams['axes.unicode_minus'] = False
    fig, ax = plt.subplots(figsize=(12, 7))  # 画布稍微拉宽，给图例留出空间

    # 为 7 条线分配高对比度的颜色和不同形状的标记
    colors = ['#e63946', '#2a9d8f', '#f4a261', '#264653', '#8ab17d', '#8ecae6', '#fb8500']
    markers = ['o', 's', '^', 'D', 'v', 'P', 'X']

    # 4. 双重循环遍历计算
    for i, (param_key, base_val) in enumerate(base_params.items()):
        results_list = []

        for p in perturbations:
            test_params = base_params.copy()
            test_params[param_key] = base_val * (1 + p)
            res = cf.calculate_net_co2e(**test_params)["E_net"]
            results_list.append(res)

        # 画出折线
        ax.plot(perturbations * 100, results_list,
                color=colors[i],
                marker=markers[i],
                linewidth=2.5, markersize=7,
                label=param_names_zh[param_key])

    # 5. 图表装饰
    ax.axvline(0, color='gray', linestyle='--', alpha=0.7)
    ax.axhline(base_result, color='gray', linestyle='--', alpha=0.7)

    ax.set_title('全生命周期系统碳足迹 —— 全参数多梯度敏感性分析', fontsize=16, pad=20)
    ax.set_xlabel('参数扰动比例 (%)', fontsize=13)
    ax.set_ylabel('系统净碳减排量 (kg CO$_2$e)', fontsize=13)

    ax.set_xlim(-22, 22)

    # 将包含 7 个参数的图例移到图表右侧外部，防止遮挡折线
    ax.legend(loc='center left', bbox_to_anchor=(1.02, 0.5), fontsize=11, borderaxespad=0.)
    ax.grid(True, linestyle=':', alpha=0.6)

    plt.tight_layout()
    plt.show()

def run_split_multi_step_oat():
    # 1. 设定全量基准参数
    base_params = {
        'R_diverted': 0.90,
        'EF_food_avoid': 2.7,
        'EF_cosmetic': 4.0,
        'EF_cleaner': 2.0,
        'D_sea_eu': 18150,
        'D_sea_sea': 2800,
        'P_cosmetic': 0.478
    }

    param_names_zh = {
        'R_diverted': '废弃物转移率 (Rd)',
        'EF_food_avoid': '食品避免因子 (EFfa)',
        'EF_cosmetic': '化妆品避免因子 (EFh)',
        'EF_cleaner': '清洁品避免因子 (EFc)',
        'D_sea_eu': '欧洲海运距离 (dEU)',
        'D_sea_sea': '东南亚海运距离 (dSEA)',
        'P_cosmetic': '高塑化妆品占比 (Ph)'
    }

    # 2. 将参数强行分为“高影响”和“低影响”两组
    high_impact_keys = ['R_diverted', 'EF_food_avoid', 'EF_cosmetic', 'P_cosmetic']
    low_impact_keys = ['EF_cleaner', 'D_sea_eu', 'D_sea_sea']

    perturbations = np.arange(-0.20, 0.21, 0.05)
    base_result = cf.calculate_net_co2e(**base_params)["E_net"]

    # 3. 准备画图：1 行 2 列的并排子图
    plt.rcParams['font.sans-serif'] = ['SimHei']
    plt.rcParams['axes.unicode_minus'] = False
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(15, 6))

    # 颜色和标记配置
    colors_high = ['#e63946', '#2a9d8f', '#f4a261', '#fb8500']
    markers_high = ['o', 's', '^', 'X']

    colors_low = ['#264653', '#8ab17d', '#8ecae6']
    markers_low = ['D', 'v', 'P']

    # 4. 绘制左图 (宏观高敏感参数)
    for i, key in enumerate(high_impact_keys):
        results = []
        for p in perturbations:
            test_params = base_params.copy()
            test_params[key] = base_params[key] * (1 + p)
            results.append(cf.calculate_net_co2e(**test_params)["E_net"])
        ax1.plot(perturbations * 100, results, color=colors_high[i], marker=markers_high[i],
                 linewidth=2.5, markersize=7, label=param_names_zh[key])

    # 5. 绘制右图 (微观低敏感参数 - 局部放大)
    for i, key in enumerate(low_impact_keys):
        results = []
        for p in perturbations:
            test_params = base_params.copy()
            test_params[key] = base_params[key] * (1 + p)
            results.append(cf.calculate_net_co2e(**test_params)["E_net"])
        ax2.plot(perturbations * 100, results, color=colors_low[i], marker=markers_low[i],
                 linewidth=2.5, markersize=7, label=param_names_zh[key])

    # 6. 图表装饰
    for ax, title in zip([ax1, ax2], ['宏观主导变量敏感性分析', '微观抗扰动变量分析 (Y轴局部放大)']):
        ax.axvline(0, color='gray', linestyle='--', alpha=0.7)
        ax.axhline(base_result, color='gray', linestyle='--', alpha=0.7)
        ax.set_title(title, fontsize=14, pad=15)
        ax.set_xlabel('参数扰动比例 (%)', fontsize=12)
        ax.set_xlim(-22, 22)
        ax.grid(True, linestyle=':', alpha=0.6)
        ax.legend(loc='upper left', fontsize=10)

    ax1.set_ylabel('系统净碳减排量 (kg CO$_2$e)', fontsize=12)
    # ax2 不需要再写 Y 轴标签，但要注明这是微调量级

    plt.suptitle('全生命周期系统碳足迹 —— 分级多梯度敏感性分析', fontsize=18, y=1.05)
    plt.tight_layout()
    plt.show()
# 执行
if __name__ == "__main__":
    run_full_oat_tornado()
    run_full_multi_step_oat()
    run_split_multi_step_oat()
