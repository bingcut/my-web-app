#' GSE273875 UMAP可视化脚本 - 修正版

# 设置工作目录
work_dir <- "C:/Users/wrccrq/OneDrive/桌面/GSE273875"
setwd(work_dir)

# 加载必要的包
cat("加载包...\n")
library(ggplot2)
library(Seurat)

# 文件路径
file_path <- file.path(work_dir, "GSE273875_LTP_NIP_label_240622.rds")

# 读取GZIP压缩的RDS文件
cat("读取数据...\n")
gz_con <- gzfile(file_path, "rb")
seurat_obj <- readRDS(gz_con)
close(gz_con)

cat("数据读取成功！\n")
cat("数据类型:", class(seurat_obj), "\n")

if (inherits(seurat_obj, "Seurat")) {
  cat("Seurat对象检测成功\n")
  cat("细胞数:", ncol(seurat_obj), "\n")
  cat("基因数:", nrow(seurat_obj), "\n")
  cat("降维方法:", names(seurat_obj@reductions), "\n")
  
  # 检查是否有UMAP
  if ("umap" %in% names(seurat_obj@reductions)) {
    cat("UMAP已存在\n")
    
    # 绘制样本UMAP
    cat("绘制样本UMAP图...\n")
    p1 <- DimPlot(seurat_obj, reduction = "umap", group.by = "orig.ident", label = TRUE) +
      ggtitle("样本UMAP图") +
      theme(plot.title = element_text(hjust = 0.5))
    
    # 使用完整路径保存
    sample_umap_png <- file.path(work_dir, "样本UMAP图.png")
    ggsave(sample_umap_png, p1, width = 10, height = 8, dpi = 300)
    cat("✓ 样本UMAP图已保存到:", sample_umap_png, "\n")
    
    # 查找细胞类型列
    meta_cols <- colnames(seurat_obj@meta.data)
    cell_type_cols <- grep("cell.type|cell_type|CellType|celltype|Cluster|annotation|celltype_final", 
                          meta_cols, ignore.case = TRUE)
    
    if (length(cell_type_cols) > 0) {
      cell_type_col <- meta_cols[cell_type_cols[1]]
      cat("找到细胞类型列:", cell_type_col, "\n")
      
      # 绘制细胞类型UMAP
      cat("绘制细胞类型UMAP图...\n")
      p2 <- DimPlot(seurat_obj, reduction = "umap", group.by = cell_type_col, label = TRUE) +
        ggtitle("细胞类型UMAP图") +
        theme(plot.title = element_text(hjust = 0.5)) +
        guides(color = guide_legend(override.aes = list(size = 3)))
      
      celltype_umap_png <- file.path(work_dir, "细胞类型UMAP图.png")
      ggsave(celltype_umap_png, p2, width = 12, height = 10, dpi = 300)
      cat("✓ 细胞类型UMAP图已保存到:", celltype_umap_png, "\n")
      
      # 输出细胞类型分布
      cat("\n细胞类型分布:\n")
      print(table(seurat_obj@meta.data[[cell_type_col]]))
      
    } else {
      cat("未找到细胞类型注释列\n")
      cat("可用的元数据列:", meta_cols, "\n")
    }
    
  } else {
    cat("UMAP不存在\n")
  }
  
  cat("\n========== 完成 ==========\n")
  
} else {
  cat("数据不是Seurat对象\n")
}