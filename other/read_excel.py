import pandas as pd

# 读取Excel文件
df = pd.read_excel('电量电费明细清单-20260202-01脱敏.xlsx')

# 将列名和前10行数据写入文本文件
with open('excel_structure.txt', 'w', encoding='utf-8') as f:
    f.write('Columns:\n')
    for col in df.columns:
        f.write(f'  - {col}\n')
    
    f.write('\nData types:\n')
    for col, dtype in zip(df.columns, df.dtypes):
        f.write(f'  - {col}: {dtype}\n')
    
    f.write('\nFirst 10 rows:\n')
    f.write(df.head(10).to_string(index=False))

print('Excel structure has been written to excel_structure.txt')
