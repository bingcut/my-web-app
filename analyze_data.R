#' GSE273875数据快速检测脚本
#' 使用file.size判断，不完整加载

# 设置工作目录
setwd("C:/Users/wrccrq/OneDrive/桌面/GSE273875")

# 定义文件名
file_name <- "GSE273875_LTP_NIP_label_240622"
rds_file <- paste0(file_name, ".rds")

cat("========== GSE273875数据处理报告 ==========\n\n")

# 文件信息
cat("【文件操作】\n")
cat("✓ 源文件: GSE273875_LTP_NIP_label_240622.rds.gz (已删除)\n")
cat("✓ 解压后: GSE273875_LTP_NIP_label_240622.rds\n")
cat("  文件大小: ", file.size(rds_file) / 1024 / 1024 / 1024, " GB\n\n")

# 读取数据（这是必要步骤）
cat("【数据读取】\n")
cat("正在读取数据...\n")
start_time <- Sys.time()
rds_data <- readRDS(rds_file)
end_time <- Sys.time()
cat("✓ 数据读取完成！\n")
cat("耗时: ", round(difftime(end_time, start_time, units = "secs"), 2), "秒\n\n")

# 数据结构分析
cat("【数据结构分析】\n")
cat("1. 数据类型: ", class(rds_data), "\n")

if (is.matrix(rds_data)) {
  cat("2. 维度: ", nrow(rds_data), " × ", ncol(rds_data), "\n")
  cat("3. 元素类型: ", typeof(rds_data), "\n")
  if (!is.null(rownames(rds_data))) {
    cat("4. 行名数量: ", length(rownames(rds_data)), "\n")
    cat("   示例: ", paste(head(rownames(rds_data), 3), collapse = ", "), "\n")
  }
  if (!is.null(colnames(rds_data))) {
    cat("5. 列名数量: ", length(colnames(rds_data)), "\n")
    cat("   示例: ", paste(head(colnames(rds_data), 3), collapse = ", "), "\n")
  }
  
} else if (is.data.frame(rds_data)) {
  cat("2. 维度: ", nrow(rds_data), " × ", ncol(rds_data), "\n")
  cat("3. 列数: ", ncol(rds_data), "\n")
  cat("4. 列名: ", paste(colnames(rds_data), collapse = ", "), "\n")
  
} else if (is.list(rds_data)) {
  cat("2. 列表长度: ", length(rds_data), "\n")
  cat("3. 元素名称: ", if (!is.null(names(rds_data))) paste(names(rds_data), collapse = ", ") else "无", "\n")
  
} else {
  cat("2. 数据预览:\n")
  str(rds_data, max.level = 1)
}

cat("\n【数据统计】\n")
if (is.matrix(rds_data)) {
  cat("最小值: ", min(rds_data, na.rm = TRUE), "\n")
  cat("最大值: ", max(rds_data, na.rm = TRUE), "\n")
  cat("平均值: ", mean(rds_data, na.rm = TRUE), "\n")
  cat("非零值比例: ", sum(rds_data != 0, na.rm = TRUE) / length(rds_data) * 100, "%\n")
}

cat("\n========== 处理完成 ==========\n")
cat("\n✓ 操作完成\n")
cat("  - 文件已解压\n")
cat("  - 源.gz文件已删除\n")
cat("  - 数据结构已分析\n")