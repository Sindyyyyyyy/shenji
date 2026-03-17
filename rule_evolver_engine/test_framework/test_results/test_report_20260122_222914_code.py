# === 规则1：峰谷平电量加总一致性校验 ===
sharp_energy = profile.get('尖电量', 0.0) or 0.0
peak_energy = profile.get('峰电量', 0.0) or 0.0
flat_energy = profile.get('平电量', 0.0) or 0.0
valley_energy = profile.get('谷电量', 0.0) or 0.0

# 使用 calculate_sum 确保加法精度
total_calculated_energy = calculate_sum(numbers=[sharp_energy, peak_energy, flat_energy, valley_energy])

bill_total_energy = profile.get('有功总电量', 0.0) or 0.0
abs_diff_energy = abs(bill_total_energy - total_calculated_energy)

if abs_diff_energy > 0.01:
    findings.append({
        'item': '峰谷平电量加总一致性',
        'policy_basis': '总电量应等于尖电量+峰电量+平电量+谷电量',
        'finding': f'档案总电量为{bill_total_energy}kWh，但各时段电量之和为{total_calculated_energy}kWh，偏差{abs_diff_energy:.4f}kWh超出允许误差±0.01kWh',
        'conclusion': '存在风险',
        'bill_value': str(bill_total_energy),
        'calculated_value': str(total_calculated_energy)
    })

# === 规则2：代购电费分时计算正确性校验 ===
# 第一步：提取平段实际代购电价（作为基准价）
base_price = None
flat_rows = df[
    (df[col_time_period].str.contains('平|平段|Flat', case=False, na=False)) &
    (df[col_energy].notna()) & (df[col_fee_dg].notna()) & (df[col_energy] != 0)
]
if not flat_rows.empty:
    # 取首行（多行时默认以首个有效平段为准；若需全量校验可扩展，此处按最小完备性设计）
    first_flat = flat_rows.iloc[0]
    if first_flat[col_energy] != 0:
        base_price = first_flat[col_fee_dg] / first_flat[col_energy]

# 若未获取到有效平段电价，跳过本规则（无法锚定基准，视为数据不全，不报错）
if base_price is not None:
    # 定义时段倍率映射（支持常见中文/英文/符号变体）
    period_multiplier = {}
    for idx, row in df.iterrows():
        tp = str(row[col_time_period]).strip() if pd.notna(row[col_time_period]) else ""
        mult = None
        if any(kw in tp for kw in ['尖峰', '尖', 'Peak+', 'Peak Up']):
            mult = 1.63
        elif any(kw in tp for kw in ['高峰', '峰', 'Peak', 'High']):
            mult = 1.20
        elif any(kw in tp for kw in ['平段', '平', 'Flat', 'Normal']):
            mult = 1.00
        elif any(kw in tp for kw in ['低谷', '谷', 'Valley', 'Low']):
            mult = 0.42
        if mult is not None:
            period_multiplier[idx] = mult

    # 对每个匹配时段行校验
    for idx, mult in period_multiplier.items():
        row = df.iloc[idx]
        energy = row[col_energy]
        fee_bill = row[col_fee_dg]
        
        if pd.isna(energy) or pd.isna(fee_bill) or energy == 0:
            continue

        # 理论代购电价 = 基准价 × 倍率
        theoretical_price = base_price * mult
        # 理论电费 = 电量 × 理论代购电价
        theoretical_fee = calculate_product(numbers=[energy, theoretical_price])
        abs_err_fee = abs(fee_bill - theoretical_fee)

        if abs_err_fee > 0.01:
            period_name = str(df.iloc[idx][col_time_period]).strip()
            findings.append({
                'item': '代购电费分时计算正确性',
                'policy_basis': '各时段代购电费 = 电量 × 基准价 × 对应浮动倍率（尖1.63/峰1.20/平1.00/谷0.42）',
                'finding': f'第{idx}行{period_name}时段：电量{energy}kWh，账单代购电费{fee_bill}元，理论应为{theoretical_fee:.4f}元，偏差{abs_err_fee:.4f}元',
                'conclusion': '存在风险',
                'bill_value': str(fee_bill),
                'calculated_value': str(theoretical_fee)
            })