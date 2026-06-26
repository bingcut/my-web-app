#' 简单测试脚本
setwd("C:/Users/wrccrq/OneDrive/桌面/GSE273875")

cat("开始测试...\n")

# 测试1：检查文件是否存在
if (file.exists("GSE273875_LTP_NIP_label_240622.rds")) {
  cat("✓ 文件存在\n")
} else {
  cat("✗ 文件不存在\n")
  quit()
}

# 测试2：读取数据
cat("正在读取数据...\n")
data <- readRDS("GSE273875_LTP_NIP_label_240622.rds")
cat("✓ 数据读取成功\n")

# 测试3：检查数据类型
cat("数据类型:", class(data), "\n")

# 测试4：检查基本信息
if (inherits(data, "Seurat")) {
  cat("Seurat对象\n")
  cat("细胞数:", ncol(data), "\n")
  cat("基因数:", nrow(data), "\n")
  cat("元数据列:", length(colnames(data@meta.data)), "\n")
} else {
  cat("不是Seurat对象\n")
  str(data, max.level = 1)
}

cat("测试完成！\n")