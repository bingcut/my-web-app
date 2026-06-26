import gzip
import os

# 文件路径
input_file = r"C:\Users\wrccrq\OneDrive\桌面\GSE273875\GSE273875_LTP_NIP_label_240622.rds"
output_file = r"C:\Users\wrccrq\OneDrive\桌面\GSE273875\GSE273875_LTP_NIP_label_240622_uncompressed.rds"

print("正在解压文件...")
with gzip.open(input_file, 'rb') as f_in:
    with open(output_file, 'wb') as f_out:
        f_out.write(f_in.read())

print(f"解压完成！输出文件: {output_file}")
print(f"文件大小: {os.path.getsize(output_file) / (1024 * 1024 * 1024):.2f} GB")

# 删除源文件
os.remove(input_file)
print(f"已删除源文件: {input_file}")