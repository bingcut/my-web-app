#' GSE273875数据快速诊断脚本

setwd("C:/Users/wrccrq/OneDrive/桌面/GSE273875")

cat("========== 数据诊断 ==========\n")

# 读取数据
cat("读取数据...")
data <- readRDS("GSE273875_LTP_NIP_label_240622.rds")
cat("完成！\n")

# 检查类型
cat("\n1. 数据类型:\n")
print(class(data))

# 如果是Seurat对象
if (inherits(data, "Seurat")) {
  cat("\n2. Seurat对象信息:\n")
  cat("  细胞数:", ncol(data), "\n")
  cat("  基因数:", nrow(data), "\n")
  
  cat("\n3. 元数据列:\n")
  print(colnames(data@meta.data))
  
  cat("\n4. 降维方法:\n")
  print(names(data@reductions))
  
  # 检查是否有UMAP
  if ("umap" %in% names(data@reductions)) {
    cat("\n5. UMAP坐标存在\n")
    print(head(data@reductions$umap@cell.embeddings))
  }
  
  # 查找细胞类型列
  cat("\n6. 查找细胞类型注释:\n")
  cell_cols <- grep("cell.type|cell_type|CellType|celltype|Cluster|annotation", 
                   colnames(data@meta.data), ignore.case = TRUE)
  if (length(cell_cols) > 0) {
    cat("  找到:", colnames(data@meta.data)[cell_cols], "\n")
    for (col in colnames(data@meta.data)[cell_cols]) {
      cat("  ", col, "分布:\n")
      print(table(data@meta.data[[col]]))
    }
  } else {
    cat("  未找到细胞类型注释列\n")
  }
  
} else if (is.list(data)) {
  cat("\n2. 列表结构:\n")
  print(names(data))
  
} else if (is.matrix(data)) {
  cat("\n2. 矩阵结构:\n")
  cat("  维度:", dim(data), "\n")
  
}

cat("\n========== 诊断完成 ==========\n")