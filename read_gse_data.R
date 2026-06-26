#' GSE273875数据读取和结构解读脚本

# 设置工作目录
setwd("C:/Users/wrccrq/OneDrive/桌面/GSE273875")

# 定义文件名
file_name <- "GSE273875_LTP_NIP_label_240622"
rds_file <- paste0(file_name, ".rds")

# 检查文件是否存在
if (!file.exists(rds_file)) {
  stop(paste("错误：未找到文件", rds_file))
}

cat("========== 文件信息 ==========\n")
cat("文件名称:", rds_file, "\n")
cat("文件大小:", file.size(rds_file) / 1024 / 1024 / 1024, "GB\n\n")

cat("========== 开始读取数据 ==========\n")
start_time <- Sys.time()

# 读取RDS文件
rds_data <- readRDS(rds_file)

end_time <- Sys.time()
cat("✓ 数据读取完成！\n")
cat("读取耗时:", difftime(end_time, start_time, units = "secs"), "秒\n\n")

# 解读数据结构
cat("========== 数据结构解读 ==========\n")

# 1. 数据类型
cat("1. 数据类型：", class(rds_data), "\n")
if (length(class(rds_data)) > 1) {
  cat("   完整类型:", paste(class(rds_data), collapse = ", "), "\n")
}
cat("\n")

# 2. 数据维度
cat("2. 数据维度：\n")
if (is.matrix(rds_data) || is.data.frame(rds_data)) {
  print(dim(rds_data))
} else if (is(rds_data, "SummarizedExperiment")) {
  cat("   - 表达矩阵维度:", dim(assay(rds_data)), "\n")
  cat("   - 特征数（基因）:", nrow(rowData(rds_data)), "\n")
  cat("   - 样本数:", ncol(colData(rds_data)), "\n")
} else if (is.list(rds_data)) {
  cat("   - 列表长度:", length(rds_data), "\n")
} else if (is.vector(rds_data)) {
  cat("   - 向量长度:", length(rds_data), "\n")
}
cat("\n")

# 3. 数据摘要
cat("3. 数据摘要：\n")
if (is.data.frame(rds_data)) {
  cat("数据框结构:\n")
  print(str(rds_data))
} else if (is.matrix(rds_data)) {
  cat("矩阵类型:", typeof(rds_data), "\n")
  cat("行数:", nrow(rds_data), "\n")
  cat("列数:", ncol(rds_data), "\n")
  cat("前3行前3列预览:\n")
  if (nrow(rds_data) > 0 && ncol(rds_data) > 0) {
    print(rds_data[1:min(3, nrow(rds_data)), 1:min(3, ncol(rds_data))])
  }
} else if (is.list(rds_data)) {
  cat("列表元素名称:", names(rds_data), "\n")
  cat("每个元素的类型:\n")
  for (i in seq_along(rds_data)) {
    elem_name <- if (!is.null(names(rds_data))) names(rds_data)[i] else paste("[[", i, "]]")
    elem_class <- class(rds_data[[i]])
    cat("  -", elem_name, ":", elem_class)
    if (is.matrix(rds_data[[i]]) || is.data.frame(rds_data[[i]])) {
      cat(" (维度:", paste(dim(rds_data[[i]]), collapse = "x"), ")")
    }
    cat("\n")
  }
} else if (is(rds_data, "SummarizedExperiment")) {
  cat("SummarizedExperiment对象详细信息:\n")
  cat("  - 表达矩阵类型:", class(assay(rds_data)), "\n")
  cat("  - 表达矩阵维度:", dim(assay(rds_data)), "\n")
  cat("  - 基因数:", nrow(rowData(rds_data)), "\n")
  cat("  - 样本数:", ncol(colData(rds_data)), "\n")
  
  if (nrow(rowData(rds_data)) > 0 && ncol(rowData(rds_data)) > 0) {
    cat("  - 行数据（基因信息）列名:", colnames(rowData(rds_data)), "\n")
  }
  if (nrow(colData(rds_data)) > 0 && ncol(colData(rds_data)) > 0) {
    cat("  - 列数据（样本信息）列名:", colnames(colData(rds_data)), "\n")
  }
  
  # 预览表达矩阵
  cat("\n  表达矩阵前3行前3列预览:\n")
  expr_matrix <- assay(rds_data)
  if (nrow(expr_matrix) > 0 && ncol(expr_matrix) > 0) {
    print(expr_matrix[1:min(3, nrow(expr_matrix)), 1:min(3, ncol(expr_matrix))])
  }
} else {
  cat("其他类型数据预览:\n")
  str(rds_data, max.level = 2)
}

# 4. 特殊属性
cat("\n4. 数据属性（如果有）:\n")
if (length(attributes(rds_data)) > 0) {
  attr_names <- names(attributes(rds_data))
  attr_names <- attr_names[!attr_names %in% c("dim", "dimnames", "names", "class")]
  if (length(attr_names) > 0) {
    for (attr_name in attr_names) {
      cat("  -", attr_name, "\n")
    }
  } else {
    cat("  无特殊属性\n")
  }
} else {
  cat("  无特殊属性\n")
}

cat("\n========== 处理完成 ==========\n")
cat("数据已加载到变量:", file_name, "\n")

# 将数据加载到全局环境
assign(file_name, rds_data, envir = .GlobalEnv)

# 提示后续分析
cat("\n下一步建议分析:\n")
if (is(rds_data, "SummarizedExperiment")) {
  cat("  - 查看样本信息: colData(rds_data)\n")
  cat("  - 查看基因信息: rowData(rds_data)\n")
  cat("  - 提取表达矩阵: expr <- assay(rds_data)\n")
  cat("  - 差异表达分析: 使用DESeq2或limma包\n")
} else if (is.matrix(rds_data)) {
  cat("  - 查看行名: rownames(rds_data)\n")
  cat("  - 查看列名: colnames(rds_data)\n")
  cat("  - 数据标准化处理\n")
}