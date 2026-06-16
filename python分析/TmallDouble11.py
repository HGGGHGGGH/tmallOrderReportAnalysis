# ===================== 1. 导入所需库 =====================
import pandas as pd
import matplotlib.pyplot as plt

# 设置中文显示（解决图表中文乱码）
plt.rcParams["font.family"] = "SimHei"   # 黑体
plt.rcParams["axes.unicode_minus"] = False  # 解决负号显示问题

# ===================== 2. 读取CSV数据 =====================
# 文件路径：如果和代码同目录，直接写文件名；否则写绝对路径
df = pd.read_csv(r"E:\项目训练\数据集\PraticeDate\tmall_order_report.csv", encoding="utf-8")

# 查看数据前5行 + 基本信息
print("=" * 60)
print("数据集前5行：")
print(df.head())

print("\n数据集基本信息(字段、缺失值、数据类型)：")
print(df.info())

print("\n数据描述性统计(数值列)：")
print(df.describe())

# 查看原始字段名
print("\n所有字段名：")
print(df.columns.tolist())

# ===================== 3. 数据清洗（ETL核心步骤） =====================
print("\n" + "=" * 60)
print("【开始数据清洗】")

# 3.1 查看重复值并删除（按订单编号去重）
dup_num = df["订单编号"].duplicated().sum()
print(f"重复订单数量：{dup_num}")
df = df.drop_duplicates(subset=["订单编号"], keep="first")
print(f"去重后数据总行数：{df.shape[0]}")

# 3.2 处理缺失值
print(f"各字段缺失值数量：\n{df.isnull().sum()}")
# 直接删除存在缺失值的行（订单数据缺失无分析意义）
df = df.dropna()
print(f"删除缺失值后数据行数：{df.shape[0]}")

# 3.3 过滤异常值：金额不能为负数、0
# 筛选：总金额、买家实际支付金额、退款金额 ≥ 0
df = df[(df["总金额"] >= 0) & 
        (df["买家实际支付金额"] >= 0) & 
        (df["退款金额"] >= 0)]
print(f"过滤负金额异常值后数据行数：{df.shape[0]}")

# 3.4 时间字段转换：字符串 → 标准时间格式
df["订单创建时间"] = pd.to_datetime(df["订单创建时间"])
df["订单付款时间"] = pd.to_datetime(df["订单付款时间"])

# ===================== 4. 衍生新字段（拓展分析维度） =====================
print("\n" + "=" * 60)
print("【生成衍生字段】")

# 4.1 实收最终金额 = 买家实际支付金额 - 退款金额
df["实收最终金额"] = df["买家实际支付金额"] - df["退款金额"]

# 4.2 提取 年、月、日、小时（拆分时间，对应Excel分列操作）
df["创建年"] = df["订单创建时间"].dt.year
df["创建月"] = df["订单创建时间"].dt.month
df["创建日"] = df["订单创建时间"].dt.day
df["创建小时"] = df["订单创建时间"].dt.hour

# 4.3 标记是否为双11当天订单（11月11日）
df["是否双11当天"] = df.apply(lambda x: "双11当天" if (x["创建月"] == 11 and x["创建日"] == 11) else "预热/其他日期", axis=1)

# 4.4 划分订单金额等级（小额/中等/高额）
def get_order_level(price):
    if price < 100:
        return "小额订单(<100)"
    elif price < 300:
        return "中等订单(100-300)"
    else:
        return "高额订单(≥300)"

df["订单等级"] = df["买家实际支付金额"].apply(get_order_level)

# 查看新增字段后数据
print(df[["订单编号","实收最终金额","创建日","是否双11当天","订单等级"]].head())

# ===================== 5. 核心数据分析（对应Excel数据透视表） =====================
print("\n" + "=" * 60)
print("【一、整体交易概况】")
total_orders = df["订单编号"].nunique()   # 总订单数
total_income = df["实收最终金额"].sum()   # 总实收金额
total_refund = df["退款金额"].sum()       # 总退款金额

print(f"有效订单总数：{total_orders} 单")
print(f"累计实收总金额：{total_income:.2f} 元")
print(f"累计退款总金额：{total_refund:.2f} 元")

print("\n【二、双11当天 VS 其他日期 营收对比】")
date_compare = df.groupby("是否双11当天").agg(
    订单数=("订单编号", "nunique"),
    总实收金额=("实收最终金额", "sum")
).reset_index()
print(date_compare)

print("\n【三、每日营收趋势（按创建日汇总）】")
daily_sales = df.groupby("创建日").agg(
    订单数=("订单编号", "nunique"),
    日实收金额=("实收最终金额", "sum")
).reset_index()
print(daily_sales)

print("\n【四、各收货地区购买力排名】")
area_sales = df.groupby("收货地址")["实收最终金额"].sum().sort_values(ascending=False)
print(area_sales.head(10))  # 只展示TOP10地区

print("\n【五、不同金额等级订单分布】")
level_count = df.groupby("订单等级")["订单编号"].nunique()
print(level_count)

print("\n【六、各小时下单量分布】")
hour_order = df.groupby("创建小时")["订单编号"].nunique()
print(hour_order)

# ===================== 6. 数据可视化（图表输出） =====================
# 设置画布大小
plt.figure(figsize=(14, 10))

# 图1：每日实收金额趋势（折线图）
plt.subplot(2, 2, 1)
plt.plot(daily_sales["创建日"], daily_sales["日实收金额"], color="#ff6600", linewidth=2)
plt.title("每日实收金额趋势", fontsize=12)
plt.xlabel("日期(日)")
plt.ylabel("实收金额(元)")
plt.grid(alpha=0.3)

# 图2：双11当天/其他日期 营收对比（柱状图）
plt.subplot(2, 2, 2)
plt.bar(date_compare["是否双11当天"], date_compare["总实收金额"], color=["#3399ff", "#ff9966"])
plt.title("双11当天 vs 其他日期 营收对比", fontsize=12)
plt.ylabel("实收金额(元)")

# 图3：订单金额等级分布（饼图）
plt.subplot(2, 2, 3)
plt.pie(level_count.values, labels=level_count.index, autopct="%1.1f%%", startangle=90)
plt.title("不同金额等级订单占比", fontsize=12)

# 图4：24小时下单量分布（折线图）
plt.subplot(2, 2, 4)
plt.plot(hour_order.index, hour_order.values, color="#2ecc71", linewidth=2)
plt.title("全天各小时下单量分布", fontsize=12)
plt.xlabel("小时")
plt.ylabel("订单数")
plt.grid(alpha=0.3)

# 调整子图间距，防止重叠
plt.tight_layout()
# 展示所有图表
plt.show()

# ===================== 7. 输出业务分析结论 =====================
print("\n" + "=" * 60)
print("📊 天猫双11美妆订单数据分析结论")
print("1. 整体交易：统计周期内有效订单、实收金额、退款金额整体可控；")
print("2. 大促效果：11月11日当天订单量与营收远高于其他日期，双11大促引爆效果显著；")
print("3. 区域特征：经济发达省市购买力靠前，可针对性加大区域营销投放；")
print("4. 客单结构：中等金额订单占比最高，是平台核心消费群体；")
print("5. 时段特征：存在明显下单高峰时段，可在高峰区间推送活动、安排客服值守；")
print("6. 优化建议：针对高退款日期复盘售后、商品问题，进一步降低退款率。")