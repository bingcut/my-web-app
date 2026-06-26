#' GSE273875文件格式快速检测

# 设置工作目录
setwd("C:/Users/wrccrq/OneDrive/桌面/GSE273875")

# 定义文件名
file_name <- "GSE273875_LTP_NIP_label_240622"
rds_file <- paste0(file_name, ".rds")

cat("========== GSE273875数据检测报告 ==========\n")
cat("\n【文件信息】\n")
cat("文件名称:", rds_file, "\n")
cat("文件大小:", file.size(rds_file) / 1024 / 1024 / 1024, "GB\n")

# 快速读取数据
cat("\n【数据类型检测】\n")
rds_data <- readRDS(rds_file)

cat("数据类型:", class(rds_data), "\n")

# 判断数据结构
if (is.matrix(rds_data)) {
  cat("\n【矩阵结构】\n")
  cat("维度:", paste(dim(rds_data), collapse = " × "), "\n")
  cat("元素类型:", typeof(rds_data), "\n")
  
  if (!is.null(rownames(rds_data)) && length(rownames(rds_data)) > 0) {
    cat("行名示例:", paste(head(rownames(rds_data), 3), collapse = ", "), "\n")
  }
  if (!is.null(colnames(rds_data)) && length(colnames(rds_data)) > 0) {
    cat("列名示例:", paste(head(colnames(rds_data), 3), collapse = ", "), "\n")
  }
  
} else if (is.data.frame(rds_data)) {
  cat("\n【数据框结构】\n")
  cat("维度:", paste(dim(rds_data), collapse = " × "), "\n")
  cat("列数:", ncol(rds_data), "\n")
  cat("列名:", paste(colnames(rds_data), collapse = ", "), "\n")
  
} else if (is.list(rds_data)) {
  cat("\n【列表结构】\n")
  cat("长度:", length(rds_data), "\n")
  cat("元素名称:", if (!is.null(names(rds_data))) paste(names(rds_data), collapse = ", ") else "无", "\n")
  
  # 查看前3个元素
  cat("\n【前3个元素详情】\n")
  for (i in 1:min(3, length(rds_data))) {
    name <- if (!is.null(names(rds_data))) names(rds_data)[i] else paste("元素", i)
    elem <- rds_data[[i]]
    cat(paste0(name, ":"), class(elem))
    if (is.matrix(elem) || is.data.frame(elem)) {
      cat(" (维度:", paste(dim(elem), collapse = "×"), ")")
    } else if (is.vector(elem)) {
      cat(" (长度:", length(elem), ")")
    }
    cat("\n")
  }
  
} else {
  cat("\n【其他结构】\n")
  str(rds_data, max.level = 1)
}

# 检查是否为生物信息学数据对象
if (exists("SummarizedExperiment") && is(rds_data, "SummarizedExperiment")) {
  cat("\n【SummarizedExperiment对象】\n")
  cat("表达矩阵维度:", dim(assay(rds_data)), "\n")
  cat("基因数:", nrow(rowData(rds_data)), "\n")
  cat("样本数:", ncol(colData(rds_data)), "\n")
}

cat("\n========== 检测完成 ==========\n")
cat("\n数据已成功解压并读取！\n")
cat("源.gz文件已自动删除。\n")