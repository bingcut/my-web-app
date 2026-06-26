#' 基础R数据检查脚本

work_dir <- "C:/Users/wrccrq/OneDrive/桌面/GSE273875"
setwd(work_dir)

cat("========== 数据检查 ==========\n")

# 文件信息
file_path <- file.path(work_dir, "GSE273875_LTP_NIP_label_240622.rds")
cat(sprintf("文件: %s\n", file_path))
cat(sprintf("大小: %.2f GB\n", file.size(file_path) / 1024^3))

# 读取数据（使用基础R）
cat("\n读取数据...\n")
start_time <- Sys.time()
gz_con <- gzfile(file_path, "rb")
data <- readRDS(gz_con)
close(gz_con)
end_time <- Sys.time()
cat(sprintf("读取耗时: %.2f 秒\n", difftime(end_time, start_time, units = "secs")))

# 数据类型
cat("\n【数据类型】\n")
print(class(data))

# 如果是Seurat对象，检查结构
if ("Seurat" %in% class(data)) {
  cat("\n【Seurat对象信息】\n")
  cat(sprintf("细胞数: %d\n", ncol(data)))
  cat(sprintf("基因数: %d\n", nrow(data)))
  
  # 检查降维方法
  reductions <- names(data@reductions)
  cat(sprintf("降维方法: %s\n", paste(reductions, collapse = ", ")))
  
  # 检查元数据
  meta_cols <- colnames(data@meta.data)
  cat(sprintf("元数据列数: %d\n", length(meta_cols)))
  cat(sprintf("元数据列: %s\n", paste(meta_cols, collapse = ", ")))
  
  # 查找细胞类型列
  cat("\n【查找细胞类型注释】\n")
  cell_patterns <- c("cell.type", "cell_type", "CellType", "celltype", 
                     "Cluster", "cluster", "annotation", "celltype_final")
  found_cols <- character(0)
  for (pattern in cell_patterns) {
    matches <- grep(pattern, meta_cols, ignore.case = TRUE)
    if (length(matches) > 0) {
      found_cols <- c(found_cols, meta_cols[matches])
    }
  }
  
  if (length(found_cols) > 0) {
    cat(sprintf("找到注释列: %s\n", paste(found_cols, collapse = ", ")))
    
    # 显示第一个注释列的分布
    first_col <- found_cols[1]
    cat(sprintf("\n【%s 分布】\n", first_col))
    table_result <- table(data@meta.data[[first_col]])
    print(table_result)
  } else {
    cat("未找到细胞类型注释列\n")
  }
  
  # 检查UMAP是否存在
  if ("umap" %in% reductions) {
    cat("\n【UMAP信息】\n")
    umap_embeddings <- data@reductions$umap@cell.embeddings
    cat(sprintf("UMAP维度: %d × %d\n", nrow(umap_embeddings), ncol(umap_embeddings)))
  }
  
} else {
  cat("\n【其他数据类型】\n")
  str(data, max.level = 1)
}

cat("\n========== 完成 ==========\n")