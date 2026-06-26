#' 简化版数据检查脚本

work_dir <- "C:/Users/wrccrq/OneDrive/桌面/GSE273875"
setwd(work_dir)

cat("1. 加载包...\n")
library(Seurat)

cat("2. 读取数据...\n")
file_path <- file.path(work_dir, "GSE273875_LTP_NIP_label_240622.rds")
gz_con <- gzfile(file_path, "rb")
seurat_obj <- readRDS(gz_con)
close(gz_con)

cat("3. 数据读取成功!\n")
cat("   类型:", class(seurat_obj), "\n")
cat("   细胞数:", ncol(seurat_obj), "\n")
cat("   基因数:", nrow(seurat_obj), "\n")

cat("4. 降维方法:", names(seurat_obj@reductions), "\n")

cat("5. 元数据列:", colnames(seurat_obj@meta.data), "\n")

cat("6. 查找细胞类型列...\n")
meta_cols <- colnames(seurat_obj@meta.data)
cell_cols <- grep("cell.type|cell_type|CellType|celltype|Cluster|annotation|celltype_final", 
                 meta_cols, ignore.case = TRUE)
if (length(cell_cols) > 0) {
  cat("   找到:", meta_cols[cell_cols], "\n")
} else {
  cat("   未找到\n")
}

cat("\n完成!\n")