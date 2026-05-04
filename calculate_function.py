'''必看：此为根据模型写的计算函数，题目没给的几个参数处理：
1.海运距离：欧洲是鹿特丹港到广州港的距离，东南亚是新加坡港到广州港的距离，单位km
2.海运因子:即每公里每吨的CO2e，参考DEFRA的数据，取General cargo average=0.01321和Refrigerated cargo 分别计算冷藏食品和常温物品的海运碳排放
3.非食品类的分类和比例：分为清洁品及洗护用品、清洁产品，占比分别为47.8%和52.2%，详见学长发的表格
'''


def calculate_net_co2e(
        R_diverted=0.90,  # 废弃物转移率 (基准90%)
        EF_food_avoid=2.7,  # 食品全生命周期避免因子
        EF_cosmetic=4.0,  # 化妆品避免因子
        EF_cleaner=2.0,  # 清洁产品避免因子
        D_sea_eu=18150,  # 欧洲海运距离(km)
        D_sea_sea=2800,  # 东南亚海运距离(km)
        P_cosmetic=0.478  # 化妆品细分占比

):
    """
    碳减排核算核心函数 (支持敏感性分析调用)
    返回包含所有关键中间物理量和最终净减排量的字典字典
    """

    # ==========================================
    # 1. 静态参数与比例设定
    # ==========================================
    M_food = 50000  # 食品总重(kg)
    P_dairy = 0.30  # 冷藏食品(乳制品等)占比
    P_ambient_food = 0.70  # 常温食品占比

    M_non_food = 10000  # 非食品总重(kg)
    P_cleaner = 1.0 - P_cosmetic  # 清洁品细分占比

    P_eu = 0.10  # 欧洲进口比例
    P_sea = 0.30  # 东南亚进口比例

    F_collect = 20  # 本地年度收集次数
    D_local = 50  # 本地单次往返距离(km)

    EF_van = 0.2  # 货车碳排因子
    EF_cold = 0.05  # 冷库能耗因子
    EF_sea_container = 0.01612  # 常温海运因子
    EF_sea_refrig = 0.01306  # 冷藏海运因子

    # ==========================================
    # 2. 避免排放量核算 (Avoided Emissions)
    # ==========================================

    # 【公式 1】：非食品类综合避免排放因子
    # 数学表达：EF_nf_combo = Ph * EFh + Pc * EFc
    # 业务逻辑：将结构未知的10000kg非食品，基于行业真实报告的比例进行加权，
    #           得到一个能准确反映该批次商品高低塑料比例的综合碳排基准线。
    EF_nf_combo = (P_cosmetic * EF_cosmetic) + (P_cleaner * EF_cleaner)

    # 【公式 2】：系统总避免排放量
    # 数学表达：E_avoid = Rd * [ (Mf * EFfa) + (Mnf * EFnf_combo) ]
    # 业务逻辑：成功被转移免于废弃的商品总重量，乘以各自的全生命周期(LCA)碳排因子。
    E_avoid = R_diverted * ((M_food * EF_food_avoid) + (M_non_food * EF_nf_combo))

    # ==========================================
    # 3. 额外排放量核算 (Additional Emissions)
    # ==========================================

    # 【公式 3】：本地收集物流额外排放
    # 数学表达：E_local_transport = Fc * D_local * EF_van
    # 业务逻辑：初创公司一年内派小型货车去各网点收集临期商品的行驶总里程碳排。
    E_local_transport = F_collect * D_local * EF_van

    # 【公式 4】：本地仓储能耗额外排放
    # 数学表达：E_storage = M_food * EF_cold
    # 业务逻辑：假设仅有食品类需要进入冷库储存，非食品类常温静置不产生额外温控能耗。
    E_storage = M_food * EF_cold

    # 【公式 5】：跨国海运进口额外排放 (冷热分层加权)
    # 数学表达：E_sea_import = [冷藏吨数 * 加权里程 * 冷藏因子] + [常温吨数 * 加权里程 * 常温因子]
    # 业务逻辑：将进口商品先除以1000换算为吨。由于乳制品对温度敏感需走冷藏货船，
    #           其余零食与日化走普通集装箱，因此进行分层核算以提高模型逼真度。
    M_refrig_ton = (M_food * P_dairy) / 1000.0
    M_ambient_ton = (M_food * P_ambient_food + M_non_food) / 1000.0
    weighted_distance = (P_eu * D_sea_eu) + (P_sea * D_sea_sea)  # 进口货物加权平均航距

    E_sea_import = (M_refrig_ton * weighted_distance * EF_sea_refrig) + \
                   (M_ambient_ton * weighted_distance * EF_sea_container)

    # 【公式 6】：系统总额外排放量
    # 数学表达：E_add = E_local_transport + E_storage + E_sea_import
    # 业务逻辑：汇总初创公司在本地运营、仓储保鲜以及跨国供应链引入环节产生的碳足迹总和。
    E_add = E_local_transport + E_storage + E_sea_import

    # ==========================================
    # 4. 净减排量核算与数据返回
    # ==========================================

    # 【公式 7】：最终净碳减排量
    # 数学表达：E_net = E_avoid - E_add
    # 业务逻辑：宏观环保收益减去微观运营损耗，得到该商业模式对环境的真实净贡献值。
    E_net = E_avoid - E_add

    # 返回字典格式完全遵循接口规范
    return {
        "E_net": E_net,
        "E_avoid": E_avoid,
        "E_add": E_add,
        "E_local": E_local_transport,
        "E_storage": E_storage,
        "E_sea": E_sea_import,
        "EF_nf_combo": EF_nf_combo
    }


# ==========================================
# 调试代码：验证返回的字典数据
# ==========================================
if __name__ == "__main__":
    result_dict = calculate_net_co2e()
    for key, value in result_dict.items():
        print(f"{key:<15}: {value:>12.2f}")
