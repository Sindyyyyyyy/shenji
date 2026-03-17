import pandas as pd
import numpy as np

# 读取Excel文件
df = pd.read_excel('电量电费明细清单-20260202-01脱敏.xlsx')

# 显示列名和数据类型
print('Columns:', df.columns.tolist())
print('\nData types:')
print(df.dtypes)

# 显示前5行数据
print('\nFirst 5 rows:')
print(df.head())

# 显示数据统计信息
print('\nData statistics:')
print(df.describe(include='all'))
