# === 规则名称：峰谷平尖四时段电量与电费双一致性校验 ===
# === 规则ID：rule_peak_valley_flat_sharp_consistency ===

# 1. 电量一致性校验：总电量 = 尖 + 峰 + 平 + 谷（允许±0.01 kWh误差）
total_energy_profile = profile.get('有功总电量', 0.0)
sharp_energy = profile.get('尖电量', 0.0)
peak_energy = profile.get('峰电量', 0.0)
flat_energy = profile.get('平电量', 0.0)
valley_energy = profile.get('谷电量', 0.0)
sum_period_energy = sharp_energy + peak_energy + flat_energy + valley_energy

if abs(total_energy_profile - sum_period_energy) > 0.01:
    findings.append({
        "item": "电量时段加总一致性",
        "policy_basis": "《广东省发展改革委关于进一步完善峰谷分时电价机制的通知》要求：用户全周期有功总电量必须等于各时段电量之和。",
        "finding": f"档案中'有功总电量'为{total_energy_profile:.3f}kWh，但尖+峰+平+谷电量之和为{sum_period_energy:.3f}kWh，偏差{abs(total_energy_profile - sum_period_energy):.3f}kWh，超出允许误差±0.01kWh。",
        "conclusion": "存在风险",
        "bill_value": total_energy_profile,
        "calculated_value": sum_period_energy
    })

# 2. 分时段电费计算正确性校验（需先推定平段基准电价）
# 从df中提取平段（col_time_period == '平' 或 '平段'）的所有电价列均值作为基准电价
flat_rows = df[df[col_time_period].isin(['平', '平段'])].copy()
if len(flat_rows) == 0:
    # 若df中无平段记录，尝试用profile中平段电价字段（兼容旧数据）
    base_price_flat = (
        profile.get('平段输配电价', 0.0) +
        profile.get('平段代购电价', 0.0) +
        profile.get('平段线损电价', 0.0) +
        profile.get('平段系统运行费电价', 0.0)
    )
else:
    # 使用df中平段行的各电价列均值（忽略NaN）
    price_cols = [c for c in df.columns if c.startswith('col_price_')]
    flat_prices = []
    for col in price_cols:
        if col in flat_rows.columns:
            valid_vals = flat_rows[col].dropna()
            if len(valid_vals) > 0:
                flat_prices.extend(valid_vals.tolist())
    base_price_flat = sum(flat_prices) / len(flat_prices) if flat_prices else 0.0

# 定义时段系数（政策依据：尖峰+63%→1.63；高峰+20%→1.20；低谷−58%→0.42；平段=1.00）
coeff_map = {
    '尖峰': 1.63,
    '尖': 1.63,
    '峰': 1.20,
    '高峰': 1.20,
    '平': 1.00,
    '平段': 1.00,
    '谷': 0.42,
    '低谷': 0.42
}

# 按时段聚合实际电量、实际综合电价、实际电费（使用预定义列名）
period_groups = df.groupby(df[col_time_period], dropna=False)

for period, group in period_groups:
    # 标准化时段名（映射到 coeff_map 键）
    norm_period = str(period).strip()
    if norm_period not in coeff_map:
        # 尝试模糊匹配
        for k in coeff_map.keys():
            if k in norm_period or norm_period in k or (norm_period + '段') == k or (k + '段') == norm_period:
                norm_period = k
                break
        else:
            # 无法识别时段，跳过并标记风险
            findings.append({
                "item": f"时段标识识别异常（'{period}'）",
                "policy_basis": "政策仅定义尖峰、高峰、平段、低谷四类时段，需确保时段字段取值合规。",
                "finding": f"账单中出现未定义时段标识'{period}'，无法执行浮动电价校验。",
                "conclusion": "存在风险",
                "bill_value": str(period),
                "calculated_value": "N/A"
            })
            continue

    # 实际电量：sum(col_energy)
    actual_energy = group[col_energy].sum() if col_energy in group.columns else 0.0

    # 实际综合电价：各电价列均值之和（若存在）
    actual_price_parts = []
    for price_col in [c for c in df.columns if c.startswith('col_price_')]:
        if price_col in group.columns:
            vals = group[price_col].dropna()
            if len(vals) > 0:
                actual_price_parts.append(vals.mean())
    actual_price = sum(actual_price_parts) if actual_price_parts else 0.0

    # 实际电费：sum(col_fee_*) —— 取所有fee列之和（兼容多fee列结构）
    fee_cols = [c for c in df.columns if c.startswith('col_fee_')]
    actual_fee = 0.0
    for fee_col in fee_cols:
        if fee_col in group.columns:
            actual_fee += group[fee_col].sum()

    # 理论电费 = 实际电量 × (基准电价 × 时段系数)
    theory_fee = actual_energy * (base_price_flat * coeff_map[norm_period])

    # 校验偏差（±0.01元）
    if abs(actual_fee - theory_fee) > 0.01:
        findings.append({
            "item": f"{norm_period}时段电费计算准确性",
            "policy_basis": f"{norm_period}电价应为平段基准电价上浮{int((coeff_map[norm_period]-1)*100)}%" if norm_period not in ['平','平段'] else f"{norm_period}电价应等于平段基准电价。",
            "finding": f"{norm_period}时段实际电量{actual_energy:.3f}kWh，平段基准电价{base_price_flat:.6f}元/kWh，理论电价{base_price_flat*coeff_map[norm_period]:.6f}元/kWh，理论电费{theory_fee:.3f}元；但实际计收电费{actual_fee:.3f}元，偏差{abs(actual_fee - theory_fee):.3f}元，超出允许误差±0.01元。",
            "conclusion": "存在风险",
            "bill_value": actual_fee,
            "calculated_value": theory_fee
        })

# 3. 特殊兜底检查：若df中存在时段但无对应电价/电量数据，标记缺失风险
all_periods_in_df = set(df[col_time_period].dropna().astype(str).str.strip())
expected_periods = {'尖峰', '尖', '峰', '高峰', '平', '平段', '谷', '低谷'}
missing_in_data = expected_periods & all_periods_in_df
if not missing_in_data:
    # 未检测到任何有效时段，说明时段字段可能为空或全NA
    findings.append({
        "item": "时段数据完整性",
        "policy_basis": "政策要求电费必须按尖峰、高峰、平段、低谷四时段分别计量与计费。",
        "finding": "账单数据中未识别到任何有效时段标识（col_time_period列为空或无匹配值），无法执行分时段电费校验。",
        "conclusion": "存在风险",
        "bill_value": "N/A",
        "calculated_value": "N/A"
    })