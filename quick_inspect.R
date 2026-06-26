#' GSE273875数据快速检测脚本

# 设置工作目录
setwd("C:/Users/wrccrq/OneDrive/桌面/GSE273875")

# 定义文件名
file_name <- "GSE273875_LTP_NIP_label_240622"
rds_file <- paste0(file_name, ".rds")

cat("========== 快速数据检测 ==========\n")
cat("文件:", rds_file, "\n")
cat("大小:", file.size(rds_file) / 1024 / 1024 / 1024, "GB\n\n")

# 读取数据类型信息
rds_data <- readRDS(rds_file)

cat("1. 数据类型:\n")
print(class(rds_data))
cat("\n")

# 检查是否为SummarizedExperiment
if (requireNamespace("SummarizedExperiment", quietly = TRUE) && is(rds_data, "SummarizedExperiment")) {
  cat("2. SummarizedExperiment对象:\n")
  cat("   - 表达矩阵维度:", dim(SummarizedExperiment::assay(rds_data)), "\n")
  cat("   - 基因数:", nrow(SummarizedExperiment::rowData(rds_data)), "\n")
  cat("   - 样本数:", ncol(SummarizedExperiment::colData(rds_data)), "\n")
  
  # 样本信息
  col_data <- SummarizedExperiment::colData(rds_data)
  if (ncol(col_data) > 0) {
    cat("\n3. 样本信息列:\n")
    print(colnames(col_data))
  }
  
  # 基因信息
  row_data <- SummarizedExperiment::rowData(rds_data)
  if (ncol(row_data) > 0) {
    cat("\n4. 基因信息列:\n")
    print(colnames(row_data))
  }
  
} else if (is.matrix(rds_data)) {
  cat("2. 矩阵信息:\n")
  cat("   - 维度:", dim(rds_data), "\n")
  cat("   - 类型:", typeof(rds_data), "\n")
  
  cat("\n3. 行名预览(前5):\n")
  if (!is.null(rownames(rds_data))) {
    print(head(rownames(rds_data), 5))
  }
  
  cat("\n4. 列名预览(前5):\n")
  if (!is.null(colnames(rds_data))) {
    print(head(colnames(rds_data), 5))
  }
  
} else if (is.data.frame(rds_data)) {
  cat("2. 数据框信息:\n")
  cat("   - 维度:", dim(rds_data), "\n")
  cat("   - 列数:", ncol(rds_data), "\n")
  
  cat("\n3. 列名:\n")
  print(colnames(rds_data))
  
} else if (is.list(rds_data)) {
  cat("2. 列表信息:\n")
  cat("   - 长度:", length(rds_data), "\n")
  cat("   - 名称:", names(rds_data), "\n")
  
  cat("\n3. 各元素类型:\n")
  for (i in seq_along(rds_data)) {
    name <- if (!is.null(names(rds_data))) names(rds_data)[i] else paste("[[", i, "]]")
    cat("   -", name, ":", class(rds_data[[i]]))
    if (is.matrix(rds_data[[i]]) || is.data.frame(rds_data[[i]])) {
      cat(" (", paste(dim(rds_data[[i]]), collapse = "x"), ")")
    }
    cat("\n")
  }
  
} else {
  cat("2. 数据结构:\n")
  str(rds_data, max.level = 1)
}

cat("\n========== 检测完成 ==========\n")