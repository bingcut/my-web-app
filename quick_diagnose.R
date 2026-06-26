#' GSE273875数据诊断脚本 - 快速版

setwd("C:/Users/wrccrq/OneDrive/桌面/GSE273875")

cat("========== GSE273875数据诊断 ==========\n")

# 文件信息
file_size <- file.size("GSE273875_LTP_NIP_label_240622.rds")
cat(sprintf("文件大小: %.2f GB\n", file_size / 1024^3))

# 读取数据
cat("\n读取数据...\n")
start_time <- Sys.time()
data <- readRDS("GSE273875_LTP_NIP_label_240622.rds")
end_time <- Sys.time()
cat(sprintf("读取耗时: %.2f 秒\n", difftime(end_time, start_time, units = "secs")))

# 数据类型
cat("\n【数据类型】\n")
print(class(data))

# 详细信息
if (inherits(data, "Seurat")) {
  cat("\n【Seurat对象】\n")
  cat(sprintf("细胞数: %d\n", ncol(data)))
  cat(sprintf("基因数: %d\n", nrow(data)))
  
  cat("\n【元数据列】\n")
  print(colnames(data@meta.data))
  
  cat("\n【降维方法】\n")
  print(names(data@reductions))
  
  if ("umap" %in% names(data@reductions)) {
    cat("\n【UMAP坐标】\n")
    umap_dim <- dim(data@reductions$umap@cell.embeddings)
    cat(sprintf("UMAP维度: %d 细胞 × %d 维度\n", umap_dim[1], umap_dim[2]))
  }
  
  # 查找注释列
  cat("\n【查找注释列】\n")
  meta_cols <- colnames(data@meta.data)
  
  # 细胞类型
  cell_patterns <- c("cell.type", "cell_type", "CellType", "celltype", 
                     "Cluster", "cluster", "annotation", "cell_type_final")
  found_cols <- character(0)
  for (pattern in cell_patterns) {
    matches <- grep(pattern, meta_cols, ignore.case = TRUE)
    if (length(matches) > 0) {
      found_cols <- c(found_cols, meta_cols[matches])
    }
  }
  
  if (length(found_cols) > 0) {
    cat("找到的注释列:\n")
    for (col in found_cols) {
      cat(sprintf("  - %s: %d 个唯一值\n", col, length(unique(data@meta.data[[col]]))))
    }
  } else {
    cat("未找到细胞类型注释列\n")
  }
  
} else {
  cat("\n【其他数据类型】\n")
  str(data, max.level = 1)
}

cat("\n========== 诊断完成 ==========\n")