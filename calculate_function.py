"""
=============================================================================
文件名称：calculate_function.py
功能描述：基于生命周期评价 (LCA) 和温室气体核算体系构建的净碳减排量核心演算引擎。
核心公式：E_net (净减排量) = E_avoid (避免排放量) - E_add (额外排放量)
=============================================================================
"""

def calculate_net_co2e(
        R_diverted=0.90,     # 废弃物转移率 (Rd)：商品免于填埋或焚烧的成功转化比例
        EF_food_avoid=2.7,   # 食品避免因子 (EFfa)：每公斤食品全生命周期的碳足迹 (kg CO2e/kg)
        EF_cosmetic=4.0,     # 化妆品避免因子 (EFh)：高塑/化工类非食品的碳排基准
        EF_cleaner=2.0,      # 清洁品避免因子 (EFc)：普通日化类非食品的碳排基准
        D_sea_eu=18150,      # 欧洲进口航线距离 (km)：鹿特丹港至广州港
        D_sea_sea=2800,      # 东南亚进口航线距离 (km)：新加坡港至广州港
        P_cosmetic=0.478,    # 结构占比 (Ph)：非食品类中化妆品的实际业务占比
        D_local=50,          # 空间参数 (Dlocal)：本地单次货运收集的往返里程 (km)
        include_sea=True     # 逻辑开关：是否将跨国海运的范围三(Scope 3)碳排纳入核算边界
):
    """
    计算并返回包含净减排量及各环节碳足迹中间物理量的字典。
    """

    # ---------------------------------------------------------
    # 1. 静态业务规模与能耗基准设定 (常量区)
    # ---------------------------------------------------------
    M_food = 50000          # 年度处理食品总质量 (kg)
    P_dairy = 0.30          # 冷链敏感型食品占比 (如乳制品，需冷链仓储与运输)
    P_ambient_food = 0.70   # 常温食品占比 (如干货零食)

    M_non_food = 10000      # 年度处理非食品总质量 (kg)
    P_cleaner = 1.0 - P_cosmetic  # 清洁产品占比 (由化妆品占比推导补集)

    P_eu = 0.10             # 欧洲高远距货源占比
    P_sea = 0.30            # 东南亚近距货源占比

    F_collect = 20          # 年度本地车队调度频次 (次/年)
    EF_van = 0.2            # 小型燃油货车本地运输碳排因子 (kg CO2e/km)
    EF_cold = 0.05          # 冷链仓储单位质量月度能耗碳排 (kg CO2e/kg)

    # 国际海运碳排因子 (参考主流碳排放数据库，如 DEFRA)
    EF_sea_container = 0.01612  # 常温散货集装箱海运因子 (kg CO2e/tonne.km)
    EF_sea_refrig = 0.01306     # 冷藏温控集装箱海运因子 (kg CO2e/tonne.km)

    # ---------------------------------------------------------
    # 2. 避免排放量 (Avoided Emissions) 核算
    # ---------------------------------------------------------
    # 依据内部业务比例，计算非食品类的加权综合碳排因子 (期望值)
    EF_nf_combo = (P_cosmetic * EF_cosmetic) + (P_cleaner * EF_cleaner)

    # 总避免排放量 = 成功转移的比例 * (食品总碳排 + 非食品总碳排)
    E_avoid = R_diverted * ((M_food * EF_food_avoid) + (M_non_food * EF_nf_combo))

    # ---------------------------------------------------------
    # 3. 额外排放量 (Additional Emissions) 核算
    # ---------------------------------------------------------
    # A. 本地逆向物流碳排 = 收集次数 * 往返距离 * 车辆因子
    E_local_transport = F_collect * D_local * EF_van

    # B. 仓储静置能耗碳排 = 冷藏食品质量 * 冷库能耗因子 (假设非食品不耗能)
    E_storage = M_food * EF_cold

    # C. 跨国海运碳排 (受控于 include_sea 开关)
    if include_sea:
        # 质量量纲换算：千克(kg) -> 吨(tonne)，以匹配海运因子单位
        M_refrig_ton = (M_food * P_dairy) / 1000.0
        M_ambient_ton = (M_food * P_ambient_food + M_non_food) / 1000.0

        # 计算进口货物的加权平均远洋航距
        weighted_distance = (P_eu * D_sea_eu) + (P_sea * D_sea_sea)

        # 分层精细核算：冷藏货柜排放 + 常温货柜排放
        E_sea_import = (M_refrig_ton * weighted_distance * EF_sea_refrig) + \
                       (M_ambient_ton * weighted_distance * EF_sea_container)
    else:
        E_sea_import = 0.0  # 若阻断海运链路，则该项碳排为0

    # 系统总额外碳排损耗
    E_add = E_local_transport + E_storage + E_sea_import

    # ---------------------------------------------------------
    # 4. 净环境收益计算与数据返回
    # ---------------------------------------------------------
    E_net = E_avoid - E_add

    return {
        "E_net": E_net,
        "E_avoid": E_avoid,
        "E_add": E_add,
        "E_local": E_local_transport,
        "E_storage": E_storage,
        "E_sea": E_sea_import,
        "EF_nf_combo": EF_nf_combo
    }

# ==============================================================================
# 调试与执行中枢 (独立运行时才会触发，被其他文件 import 时自动隐藏)
# ==============================================================================
if __name__ == "__main__":
    print("【系统调试】开始执行基石核算引擎验证...\n")

    print("场景 1: 包含跨国海运全球供应链 (include_sea=True)")
    res_global = calculate_net_co2e(include_sea=True)
    for key, value in res_global.items():
        print(f"  {key:<15}: {value:>12.2f} kg CO2e")

    print("-" * 45)

    print("场景 2: 纯本土化采购供应链 (include_sea=False)")
    res_local = calculate_net_co2e(include_sea=False)
    for key, value in res_local.items():
        print(f"  {key:<15}: {value:>12.2f} kg CO2e")